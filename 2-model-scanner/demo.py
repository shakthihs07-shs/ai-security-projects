"""Build a poisoned model, scan it, then load it to prove the scan was right. The payload only creates a folder."""
import pathlib
import pickle
import tempfile

import scanner
from test_scanner import Payload, torch_zip

with tempfile.TemporaryDirectory() as folder:
    marker, model = pathlib.Path(folder, "code_ran"), pathlib.Path(folder, "model")
    model.mkdir()
    data = pickle.dumps({"layer.weight": [0.1, 0.2], "x": Payload(str(marker))})
    (model / "pytorch_model.bin").write_bytes(torch_zip(data))
    (model / "config.json").write_text('{"model_type": "bert"}')
    result = scanner.scan(str(model))
    result.update(target="a poisoned sample model", version="built by demo.py")
    text = scanner.report(result)
    text += f"\nPayload ran during the scan: {'yes' if marker.exists() else 'no'}  \n"
    pickle.loads(data)
    text += f"Payload ran when the file was loaded: {'yes' if marker.exists() else 'no'}\n"
print(text)
pathlib.Path(__file__).with_name("reports").joinpath("poisoned-sample.md").write_text(text, encoding="utf-8")
