# Scan of a poisoned sample model

Checked: built by demo.py, 2 files

## Verdict: DANGEROUS

**Do not load this model.** At least one file runs code that has nothing to do with weights.

| File | Size | Result | Why |
|---|---|---|---|
| pytorch_model.bin | 259 | DANGEROUS | loading imports `nt.mkdir` |
| config.json | 22 | OK | configuration, refers to no code |

Payload ran during the scan: no  
Payload ran when the file was loaded: yes
