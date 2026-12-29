# Scan of hf:openai-community/gpt2

Checked: commit 607a30d783dfa663caf39e06633721c8d4cfcd7e, 26 files

## Verdict: REVIEW

**Do not load the files marked REVIEW yet.** They can run code, or are not what they claim. Read the reasons first.

The model also has safetensors files that passed. Loading only those (`use_safetensors=True`, no `trust_remote_code`) avoids the pickle files.

| File | Size | Result | Why |
|---|---|---|---|
| rust_model.ot | 702,517,648 | REVIEW | loading imports `__torch__.Module`; archive contains code: `model/code/__torch__.py`; archive contains code: `model/code/__torch__.py.debug_pkl` |
| 64-8bits.tflite | 125,162,496 | NOT CHECKED | format this scanner does not know |
| 64-fp16.tflite | 248,269,688 | NOT CHECKED | format this scanner does not know |
| 64.tflite | 495,791,932 | NOT CHECKED | format this scanner does not know |
| flax_model.msgpack | 497,764,120 | NOT CHECKED | format this scanner does not know |
| onnx/decoder_model.onnx | 653,665,842 | NOT CHECKED | format this scanner does not know |
| onnx/decoder_model_merged.onnx | 655,189,339 | NOT CHECKED | format this scanner does not know |
| onnx/decoder_with_past_model.onnx | 653,672,649 | NOT CHECKED | format this scanner does not know |
| tf_model.h5 | 497,933,648 | NOT CHECKED | format this scanner does not know |
| .gitattributes | 445 | OK | text or image |
| README.md | 8,092 | OK | text or image |
| config.json | 665 | OK | configuration, refers to no code |
| generation_config.json | 124 | OK | configuration, refers to no code |
| merges.txt | 456,318 | OK | text or image |
| model.safetensors | 548,105,171 | OK | safetensors, a format that holds only numbers |
| onnx/config.json | 879 | OK | configuration, refers to no code |
| onnx/generation_config.json | 119 | OK | configuration, refers to no code |
| onnx/merges.txt | 456,318 | OK | text or image |
| onnx/special_tokens_map.json | 99 | OK | text or image |
| onnx/tokenizer.json | 2,107,653 | OK | text or image |
| onnx/tokenizer_config.json | 234 | OK | configuration, refers to no code |
| onnx/vocab.json | 798,156 | OK | text or image |
| pytorch_model.bin | 548,118,077 | OK | pickle, imports only what rebuilds weights |
| tokenizer.json | 1,355,256 | OK | text or image |
| tokenizer_config.json | 26 | OK | configuration, refers to no code |
| vocab.json | 1,042,301 | OK | text or image |
