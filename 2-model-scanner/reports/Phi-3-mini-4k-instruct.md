# Scan of hf:microsoft/Phi-3-mini-4k-instruct

Checked: commit f39ac1d28e925b323eae81227eaba4464caced4e, 20 files

## Verdict: REVIEW

**Do not load the files marked REVIEW yet.** They can run code, or are not what they claim. Read the reasons first.

The model also has safetensors files that passed. Loading only those (`use_safetensors=True`, no `trust_remote_code`) avoids the pickle files.

| File | Size | Result | Why |
|---|---|---|---|
| config.json | 967 | REVIEW | asks to run the author's own Python code (`trust_remote_code`): `{"AutoConfig": "configuration_phi3.Phi3Config", "AutoModelForCausalLM": "modeling_phi3.Phi3ForCausalLM"}` |
| configuration_phi3.py | 11,153 | REVIEW | Python code, runs if the model is loaded with `trust_remote_code` |
| modeling_phi3.py | 73,193 | REVIEW | Python code, runs if the model is loaded with `trust_remote_code` |
| sample_finetune.py | 6,401 | REVIEW | Python code, runs if the model is loaded with `trust_remote_code` |
| .gitattributes | 1,554 | OK | text or image |
| CODE_OF_CONDUCT.md | 453 | OK | text or image |
| LICENSE | 1,105 | OK | text or image |
| NOTICE.md | 1,809 | OK | text or image |
| README.md | 21,733 | OK | text or image |
| SECURITY.md | 2,697 | OK | text or image |
| added_tokens.json | 306 | OK | text or image |
| data_summary_card.md | 4,619 | OK | text or image |
| generation_config.json | 181 | OK | configuration, refers to no code |
| model-00001-of-00002.safetensors | 4,972,489,328 | OK | safetensors, a format that holds only numbers |
| model-00002-of-00002.safetensors | 2,669,692,552 | OK | safetensors, a format that holds only numbers |
| model.safetensors.index.json | 16,533 | OK | text or image |
| special_tokens_map.json | 599 | OK | text or image |
| tokenizer.json | 1,937,869 | OK | text or image |
| tokenizer.model | 499,723 | OK | text or image |
| tokenizer_config.json | 3,441 | OK | configuration, refers to no code |
