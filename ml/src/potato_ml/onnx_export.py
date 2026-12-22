"""Translate the trained Keras CNN into an ONNX graph with a built-in Grad-CAM output.

The network is a plain stack (conv/pool x N, flatten, dense ReLU, dense softmax), so
each layer maps to one ONNX operator and weights are copied bit for bit.

Grad-CAM needs the gradient of the winning class score with respect to the last
convolutional feature map A. For this stack it has a closed form:

    d score_c / d pooled = W1 @ (relu_mask * W2[:, c])

Max pooling routes each pooled gradient to exactly one position of A, so the channel
weights obtained by averaging over the pooled map equal those obtained by averaging
over A up to a constant, which disappears when the heatmap is normalised. No autograd
framework is needed in production.
"""

from __future__ import annotations

import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper

OPSET = 17


def flat_layers(model) -> list:
    layers = []
    for layer in model.layers:
        layers.extend(flat_layers(layer) if hasattr(layer, "layers") else [layer])
    return layers


def build_onnx(model, input_size: int, metadata: dict[str, str]) -> onnx.ModelProto:
    layers = [
        layer
        for layer in flat_layers(model)
        if type(layer).__name__ not in ("InputLayer", "Dropout", "Resizing")
        and not type(layer).__name__.startswith("Random")
    ]
    nodes, weights = [], []

    def tensor(name: str, value: np.ndarray) -> str:
        weights.append(numpy_helper.from_array(value, name))
        return name

    def node(op: str, inputs: list[str], output: str, **attributes) -> str:
        nodes.append(helper.make_node(op, inputs, [output], name=output, **attributes))
        return output

    if type(layers[0]).__name__ != "Rescaling":
        raise ValueError("expected the network to start with its own Rescaling layer")
    scale = np.array(layers[0].scale, dtype=np.float32)
    x = node("Mul", ["image", tensor("scale", scale)], "scaled")
    x = node("Transpose", [x], "nchw", perm=[0, 3, 1, 2])

    features = None
    dense = []
    for layer in layers[1:]:
        kind = type(layer).__name__
        if kind == "Conv2D":
            if layer.padding != "valid" or layer.activation.__name__ != "relu":
                raise ValueError(f"unsupported Conv2D configuration in {layer.name}")
            kernel, bias = (np.asarray(w) for w in layer.get_weights())
            kernel = tensor(f"{layer.name}/kernel", kernel.transpose(3, 2, 0, 1).copy())
            x = node("Conv", [x, kernel, tensor(f"{layer.name}/bias", bias)], f"{layer.name}/conv")
            x = features = node("Relu", [x], f"{layer.name}/relu")
        elif kind == "MaxPooling2D":
            if layer.padding != "valid":
                raise ValueError(f"unsupported pooling configuration in {layer.name}")
            x = node(
                "MaxPool",
                [x],
                layer.name,
                kernel_shape=list(layer.pool_size),
                strides=list(layer.strides),
            )
        elif kind == "Flatten":
            x = node("Transpose", [x], "pooled_nhwc", perm=[0, 2, 3, 1])
            x = node("Flatten", [x], layer.name, axis=1)
        elif kind == "Dense":
            kernel, bias = (np.asarray(w) for w in layer.get_weights())
            kernel = tensor(f"{layer.name}/kernel", kernel)
            x = node("Gemm", [x, kernel, tensor(f"{layer.name}/bias", bias)], f"{layer.name}/gemm")
            dense.append((layer, kernel, x))
            if layer.activation.__name__ == "relu":
                x = node("Relu", [x], f"{layer.name}/relu")
        else:
            raise ValueError(f"unsupported layer {kind}")

    if len(dense) != 2 or dense[-1][0].activation.__name__ != "softmax":
        raise ValueError("expected a dense ReLU layer followed by a dense softmax layer")
    (hidden, hidden_kernel, hidden_logits), (_, class_kernel, logits) = dense
    node("Softmax", [logits], "probabilities", axis=1)

    # Grad-CAM branch
    channels = int(hidden.get_weights()[0].shape[0])
    last_conv = [layer for layer in layers if type(layer).__name__ == "Conv2D"][-1]
    filters = int(last_conv.filters)
    side = round((channels / filters) ** 0.5)
    zero = tensor("zero", np.array(0, dtype=np.float32))
    winner = node("ArgMax", [logits], "winner", axis=1, keepdims=0)
    column = node("Gather", [class_kernel, winner], "class_column", axis=1)
    column = node("Transpose", [column], "class_row", perm=[1, 0])
    mask = node("Greater", [hidden_logits, zero], "active")
    mask = node("Cast", [mask], "active_float", to=TensorProto.FLOAT)
    signal = node("Mul", [mask, column], "hidden_gradient")
    gradient = node("Gemm", [signal, hidden_kernel], "flat_gradient", transB=1)
    shape = tensor("pooled_shape", np.array([1, side * side, filters], dtype=np.int64))
    gradient = node("Reshape", [gradient, shape], "pooled_gradient")
    alpha = node("ReduceMean", [gradient], "alpha", axes=[1], keepdims=0)
    shape = tensor("alpha_shape", np.array([1, filters, 1, 1], dtype=np.int64))
    alpha = node("Reshape", [alpha, shape], "alpha_nchw")
    weighted = node("Mul", [features, alpha], "weighted_features")
    axes = tensor("channel_axis", np.array([1], dtype=np.int64))
    raw = node("ReduceSum", [weighted, axes], "cam_raw", keepdims=0)
    node("Relu", [raw], "cam")

    graph = helper.make_graph(
        nodes,
        "potato-leaf-classifier",
        [helper.make_tensor_value_info("image", TensorProto.FLOAT, [1, input_size, input_size, 3])],
        [
            helper.make_tensor_value_info("probabilities", TensorProto.FLOAT, [1, 3]),
            helper.make_tensor_value_info("cam", TensorProto.FLOAT, [1, "height", "width"]),
        ],
        weights,
    )
    result = helper.make_model(graph, opset_imports=[helper.make_opsetid("", OPSET)])
    result.ir_version = 9
    helper.set_model_props(result, metadata)
    onnx.checker.check_model(result, full_check=True)
    return result
