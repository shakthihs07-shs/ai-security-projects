# 1,000 popular models, scanned

The 1,000 most downloaded models on Hugging Face on 29 December 2026 (0.4 to 132 million downloads each). Question: **what runs on your computer when you load them?**

## Result

**No malicious code was found.** One model was called DANGEROUS. Its four files were read by hand: a false alarm.

| | Models |
|---|---|
| Readable without an account (21 were locked) | 979 |
| Offer safetensors, a format that holds only numbers | 557 |
| Contain pickle files, which can run code when opened | 249 |
| **Contain pickle files and offer no safetensors** | **78** |
| Pickles that import more than rebuilding weights needs | 53 |
| Ask to run the author's own Python code (`trust_remote_code`) | 35 |

Takeaway: popular models look clean, but for 78 of them a user has no safetensors file to choose instead, and 35 ask for full trust in the author.

## What the extra imports were

- **24 models: TorchScript files**, which contain code by design.
- **17 models: `transformers` training settings**, mostly `training_args.bin`. A leftover from training that nobody needs to use the model.
- **The rest:** mostly parts of the model's own library (for example `ultralytics`), training helpers and, in 3 models, raw data that the scanner took for a pickle.
- **The false alarm:** `Bingsu/adetailer` uses `getattr`, a function attackers also use. Here it only fetches the `forward` method of the model's own detection layer. All three scanners below flagged it. **The model is not malicious.**

## Compared with two established scanners

The 668 different pickles from these models, given to three scanners:

| | This scanner | picklescan 1.0.5 | ModelScan 0.8.8 |
|---|---|---|---|
| Nothing found | 591 | 591 | 660 |
| Needs review | 73 | 73 | 0 |
| Dangerous (the false alarm) | 4 | 4 | 4 |
| Could not be read | 0 | 0 | 4 |

This scanner and picklescan agree on 660 of 668. They differ on 4 harmless weight files that picklescan wants reviewed, and on 4 raw data files that this one wants reviewed.

The comparison also used 23 small poisoned pickles with harmless payloads. This scanner and picklescan flagged all 23, though not always at the highest level. With its default settings, ModelScan flagged 10, could not read 1, and reported nothing for 12. It reports only what is on its list of forbidden modules. The missed ones are not listed here, so that its maintainers can be told first. The samples and one of the scanners come from the same author, so this is not a ranking.

## How it was done

- Only files that can carry code when a model is loaded were opened, going by their name: 4,445 of 56,772 files. They were read in small parts, and no weights were saved.
- Each model is fixed to one commit. Every result is in [survey/models.jsonl](survey/models.jsonl).
- Reading the results exposed three mistakes in this scanner, all fixed: a size limit that skipped ordinary configuration files, a network error reported as a damaged pickle, and an archive with a wrong checksum that was not looked into. After the first two the scan started again from zero; after the third the affected model was scanned again.

## Limits

- "No malicious code" means: not found by this method, in these files, on that day.
- 78 models have at least one file that was not checked, mostly raw weights that are not pickles. 19 files were longer than the reading limit.
- Not opened: ONNX, HDF5, TFLite, GGUF and safetensors files, and Python files (their number is in the data).
- A pickle renamed to something like `.txt` would be missed here, although `scanner.py` finds it in a normal scan.
- Popular models are the best-watched ones. This says nothing about unknown uploads, where an attacker is more likely to be.

## Repeat it

```
python survey.py 1000 --keep FOLDER      about 20 minutes, mostly waiting for the request limit
python survey.py --summary
python compare.py own FOLDER
```
