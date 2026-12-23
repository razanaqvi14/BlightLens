"""Translate the trained Keras CNN into an ONNX graph with a built-in Grad-CAM output.

Two plain stacks are supported: conv/pool x N followed by either flatten, dense ReLU and dense
softmax (the original model), or global average pooling and dense softmax (the current one).
Batch normalisation is folded into the preceding convolution, all other weights are copied.

Grad-CAM needs the gradient of the winning class score with respect to the last
convolutional feature map A. With average pooling it is the class weight of each channel. For the
original stack it has a closed form too:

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
    for position, layer in enumerate(layers):
        kind = type(layer).__name__
        if kind in ("Rescaling", "BatchNormalization"):
            continue
        if kind == "Conv2D":
            following = layers[position + 1]
            folds = type(following).__name__ == "BatchNormalization"
            if layer.padding != "valid" or layer.activation.__name__ != (
                "linear" if folds else "relu"
            ):
                raise ValueError(f"unsupported Conv2D configuration in {layer.name}")
            kernel = np.asarray(layer.get_weights()[0])
            bias = (
                np.asarray(layer.get_weights()[1])
                if layer.use_bias
                else np.zeros(kernel.shape[-1], dtype=np.float32)
            )
            if folds:
                gamma, beta, mean, variance = (np.asarray(w) for w in following.get_weights())
                factor = gamma / np.sqrt(variance + following.epsilon)
                kernel = kernel * factor
                bias = (bias - mean) * factor + beta
            kernel = kernel.astype(np.float32).transpose(3, 2, 0, 1).copy()
            x = node(
                "Conv",
                [
                    x,
                    tensor(f"{layer.name}/kernel", kernel),
                    tensor(f"{layer.name}/bias", bias.astype(np.float32)),
                ],
                f"{layer.name}/conv",
                strides=list(layer.strides),
            )
            if not folds:
                x = features = node("Relu", [x], f"{layer.name}/relu")
        elif kind == "ReLU":
            x = features = node("Relu", [x], layer.name)
        elif kind == "GlobalAveragePooling2D":
            x = node("GlobalAveragePool", [x], f"{layer.name}/pool")
            x = node("Flatten", [x], layer.name, axis=1)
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

    pools_globally = any(type(layer).__name__ == "GlobalAveragePooling2D" for layer in layers)
    if len(dense) != (1 if pools_globally else 2) or (
        dense[-1][0].activation.__name__ != "softmax"
    ):
        raise ValueError("unsupported classifier head")
    _, class_kernel, logits = dense[-1]
    node("Softmax", [logits], "probabilities", axis=1)

    # Grad-CAM branch
    filters = int([layer for layer in layers if type(layer).__name__ == "Conv2D"][-1].filters)
    winner = node("ArgMax", [logits], "winner", axis=1, keepdims=0)
    column = node("Gather", [class_kernel, winner], "class_column", axis=1)
    if pools_globally:
        alpha = column
    else:
        hidden, hidden_kernel, hidden_logits = dense[0]
        side = round((int(hidden.get_weights()[0].shape[0]) / filters) ** 0.5)
        zero = tensor("zero", np.array(0, dtype=np.float32))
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
