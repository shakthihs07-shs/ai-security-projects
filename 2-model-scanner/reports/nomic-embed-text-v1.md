# Scan of hf:nomic-ai/nomic-embed-text-v1

Checked: commit 3ac47f125a41961d13b397d0332866be2f9152e1, 15 files

## Verdict: REVIEW

**Do not load the files marked REVIEW yet.** They can run code, or are not what they claim. Read the reasons first.

The model also has safetensors files that passed. Loading only those (`use_safetensors=True`, no `trust_remote_code`) avoids the pickle files.

| File | Size | Result | Why |
|---|---|---|---|
| config.json | 2,029 | REVIEW | asks to run the author's own Python code (`trust_remote_code`): `{"AutoConfig": "nomic-ai/nomic-bert-2048--configuration_hf_nomic_bert.NomicBertConfig", "AutoModel": "nomic-ai/nomic-bert-2048--modeling_hf_nomic_bert.NomicBert` |
| onnx/model.onnx | 547,552,426 | NOT CHECKED | format this scanner does not know |
| onnx/model_quantized.onnx | 138,355,983 | NOT CHECKED | format this scanner does not know |
| .gitattributes | 1,519 | OK | text or image |
| 1_Pooling/config.json | 270 | OK | configuration, refers to no code |
| README.md | 71,307 | OK | text or image |
| config_sentence_transformers.json | 128 | OK | text or image |
| model.safetensors | 546,938,168 | OK | safetensors, a format that holds only numbers |
| modules.json | 349 | OK | text or image |
| pytorch_model.bin | 546,961,866 | OK | pickle, imports only what rebuilds weights |
| sentence_bert_config.json | 54 | OK | configuration, refers to no code |
| special_tokens_map.json | 125 | OK | text or image |
| tokenizer.json | 711,396 | OK | text or image |
| tokenizer_config.json | 1,191 | OK | configuration, refers to no code |
| vocab.txt | 231,508 | OK | text or image |
