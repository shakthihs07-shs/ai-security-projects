# 2. Model scanner

Many AI models are shared as Python pickle files. A pickle is not only data: it can tell Python to call any function while it is being opened. **Loading such a model can run an attacker's code.**

This scanner looks for that without loading the model, and writes a report. Python standard library only.

```
python scanner.py hf:openai-community/gpt2 --report report.md
python scanner.py path/to/model-folder
```

Hugging Face files are read in small pieces, so a 5 GB model needs no 5 GB download, and nothing is saved.

## What broke

`demo.py` builds a poisoned model whose payload only creates an empty folder:

| | Did the payload run? |
|---|---|
| Opening the file with `pickle` | **yes** |
| Scanning it | no, and the verdict is DANGEROUS |

Report: [reports/poisoned-sample.md](reports/poisoned-sample.md)

## 1,000 popular models

A scan of the 1,000 most downloaded models on Hugging Face found no malicious code, but 78 contain pickles and offer no safetensors, and 35 ask to run the author's own code. **[Results and comparison with picklescan and ModelScan](SURVEY.md)**

## Five models in detail

Scanned on 29 December 2026. "Needs review" means a file can run code or is not what it claims. **It does not mean the model is malicious**, and no dangerous import was found in any of the five.

| Model | Weights (safetensors) | PyTorch pickle | What needs review |
|---|---|---|---|
| [distilbert-base-uncased](reports/distilbert-base-uncased.md) | OK | OK | a TorchScript file, which contains code by design |
| [gpt2](reports/gpt2.md) | OK | OK | the same |
| [all-MiniLM-L6-v2](reports/all-MiniLM-L6-v2.md) | OK | OK | the same, and a training script |
| [nomic-embed-text-v1](reports/nomic-embed-text-v1.md) | OK | OK | asks to run Python code from another repository (`trust_remote_code`) |
| [Phi-3-mini-4k-instruct](reports/Phi-3-mini-4k-instruct.md) | OK | none | asks to run its own Python code (`trust_remote_code`) |

For all five, the safe way is the same: load only the safetensors files, without `trust_remote_code`.

## How it works

- It follows the pickle with Python's own reader, but replaces every import with an empty stand-in and writes the name down. So it sees names that are put together at run time, and still runs nothing.
- **Only names on a short list pass.** Known dangerous modules are DANGEROUS, everything else is REVIEW.
- The content decides, not the file name. A pickle renamed to `harmless.txt` is still found.
- A file it cannot read or does not know is NOT CHECKED, never OK.
- Also covered: PyTorch zip files, numpy files, Keras `Lambda` layers, `auto_map` in `config.json`, Python files, false safetensors.

## How it was verified

`python -m unittest`: 9 tests. One poisoned sample is built in all six pickle versions, scanned, and then really loaded to prove that it works. The others are only scanned: renamed, broken on purpose, placed second in the file, hidden in a zip or numpy file, or put together from memory.

## Limits

- "OK" means no code was found that runs on loading. It says nothing about hidden behaviour in the weights or wrong answers.
- ONNX, HDF5 (`.h5`), TFLite and Flax files are reported as NOT CHECKED.
- Python files are pointed out, not analysed.
- This is a learning project. For real work use an established scanner such as picklescan, which found the same as this one in the [comparison](SURVEY.md) and is maintained.
