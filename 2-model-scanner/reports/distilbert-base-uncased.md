# Scan of hf:distilbert/distilbert-base-uncased

Checked: commit 12040accade4e8a0f71eabdb258fecc2e7e948be, 12 files

## Verdict: REVIEW

**Do not load the files marked REVIEW yet.** They can run code, or are not what they claim. Read the reasons first.

The model also has safetensors files that passed. Loading only those (`use_safetensors=True`, no `trust_remote_code`) avoids the pickle files.

| File | Size | Result | Why |
|---|---|---|---|
| rust_model.ot | 361,732,396 | REVIEW | loading imports `__torch__.Module`; archive contains code: `model/code/__torch__.py`; archive contains code: `model/code/__torch__.py.debug_pkl` |
| flax_model.msgpack | 267,945,836 | NOT CHECKED | format this scanner does not know |
| tf_model.h5 | 363,423,424 | NOT CHECKED | format this scanner does not know |
| .gitattributes | 445 | OK | text or image |
| LICENSE | 11,356 | OK | text or image |
| README.md | 8,577 | OK | text or image |
| config.json | 483 | OK | configuration, refers to no code |
| model.safetensors | 267,954,768 | OK | safetensors, a format that holds only numbers |
| pytorch_model.bin | 267,967,963 | OK | pickle, imports only what rebuilds weights |
| tokenizer.json | 466,062 | OK | text or image |
| tokenizer_config.json | 48 | OK | configuration, refers to no code |
| vocab.txt | 231,508 | OK | text or image |
