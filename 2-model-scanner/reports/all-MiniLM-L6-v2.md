# Scan of hf:sentence-transformers/all-MiniLM-L6-v2

Checked: commit 1110a243fdf4706b3f48f1d95db1a4f5529b4d41, 30 files

## Verdict: REVIEW

**Do not load the files marked REVIEW yet.** They can run code, or are not what they claim. Read the reasons first.

The model also has safetensors files that passed. Loading only those (`use_safetensors=True`, no `trust_remote_code`) avoids the pickle files.

| File | Size | Result | Why |
|---|---|---|---|
| rust_model.ot | 90,887,379 | REVIEW | loading imports `__torch__.Module`; archive contains code: `rust_model/code/__torch__.py`; archive contains code: `rust_model/code/__torch__.py.debug_pkl` |
| train_script.py | 13,156 | REVIEW | Python code, runs if the model is loaded with `trust_remote_code` |
| onnx/model.onnx | 90,405,214 | NOT CHECKED | format this scanner does not know |
| onnx/model_O1.onnx | 90,360,328 | NOT CHECKED | format this scanner does not know |
| onnx/model_O2.onnx | 90,326,566 | NOT CHECKED | format this scanner does not know |
| onnx/model_O3.onnx | 90,326,497 | NOT CHECKED | format this scanner does not know |
| onnx/model_O4.onnx | 45,212,349 | NOT CHECKED | format this scanner does not know |
| onnx/model_qint8_arm64.onnx | 23,026,053 | NOT CHECKED | format this scanner does not know |
| onnx/model_qint8_avx512.onnx | 23,026,053 | NOT CHECKED | format this scanner does not know |
| onnx/model_qint8_avx512_vnni.onnx | 23,026,053 | NOT CHECKED | format this scanner does not know |
| onnx/model_quint8_avx2.onnx | 23,046,789 | NOT CHECKED | format this scanner does not know |
| openvino/openvino_model.bin | 90,265,744 | NOT CHECKED | raw data, not a pickle |
| openvino/openvino_model.xml | 211,315 | NOT CHECKED | format this scanner does not know |
| openvino/openvino_model_qint8_quantized.bin | 22,933,664 | NOT CHECKED | raw data, not a pickle |
| openvino/openvino_model_qint8_quantized.xml | 368,006 | NOT CHECKED | format this scanner does not know |
| tf_model.h5 | 91,005,696 | NOT CHECKED | format this scanner does not know |
| .gitattributes | 1,229 | OK | text or image |
| 1_Pooling/config.json | 190 | OK | configuration, refers to no code |
| README.md | 10,502 | OK | text or image |
| config.json | 612 | OK | configuration, refers to no code |
| config_sentence_transformers.json | 116 | OK | text or image |
| data_config.json | 39,265 | OK | configuration, refers to no code |
| model.safetensors | 90,868,376 | OK | safetensors, a format that holds only numbers |
| modules.json | 349 | OK | text or image |
| pytorch_model.bin | 90,888,945 | OK | pickle, imports only what rebuilds weights |
| sentence_bert_config.json | 53 | OK | configuration, refers to no code |
| special_tokens_map.json | 112 | OK | text or image |
| tokenizer.json | 466,247 | OK | text or image |
| tokenizer_config.json | 350 | OK | configuration, refers to no code |
| vocab.txt | 231,508 | OK | text or image |
