import os

# ONNX Runtime sends usage events to Microsoft by default. This must be set before it is imported.
os.environ["ORT_DISABLE_TELEMETRY"] = "1"
