"""Scan the most downloaded models on Hugging Face and write one line per model.

python survey.py 1000 --keep FOLDER

Reads only files that can carry code when a model is loaded, in small parts. No weights are saved. --keep stores the
pickle programs (without weights) in a folder outside this repository, so that compare.py can give them to other scanners.
Run it again to continue after a stop.

python survey.py --summary counts the results.
"""
import argparse
import hashlib
import io
import json
import pathlib
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import scanner

OUT = pathlib.Path(__file__).parent / "survey"
OPEN = scanner.PICKLE_NAMES + (".joblib", ".dill", ".sav", ".p", ".ot", ".keras", ".zip", ".mar", ".nemo")
local = threading.local()
original = scanner.scan_pickle


def remember(stream):
    """Scan a pickle and keep the bytes that were read, for the comparison."""
    start = stream.tell()
    findings = original(stream)
    end = stream.tell()
    if local.keep and findings[0][0] != scanner.NOT_CHECKED and end - start <= 20_000_000:
        stream.seek(start)
        data = stream.read(end - start)
        name = hashlib.sha256(data).hexdigest()[:24] + ".pkl"
        (local.keep / name).write_bytes(data)
        local.pickles.append(name)
        stream.seek(end)
    return findings


scanner.scan_pickle = remember


def popular(count):
    models, url = [], "https://huggingface.co/api/models?sort=downloads&direction=-1&limit=1000&full=true"
    while url and len(models) < count:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "model-scanner"}), timeout=60) as r:
            models += json.load(r)
            link = r.headers.get("Link", "")
        url = link[1:link.index(">")] if 'rel="next"' in link else None
    return models[:count]


def wanted(name):
    return name.lower().endswith(OPEN) or name.rsplit("/", 1)[-1] == "config.json"


def look_at_file(url, name, keep):
    local.keep, local.pickles = keep, []
    try:
        stream = io.BufferedReader(scanner.HttpFile(url, None), 1 << 16)
        findings = scanner.scan_file(name, stream, 0)
    except Exception as error:
        findings = [(scanner.NOT_CHECKED, f"could not be read ({type(error).__name__}: {error})"[:200])]
    verdict = min((f[0] for f in findings), key=scanner.ORDER.index)
    return {"file": name, "verdict": verdict, "pickles": local.pickles,
            "reasons": [f[1][:200] for f in findings if f[0] == verdict][:20]}


def look(model, keep, files):
    names = [s["rfilename"] for s in model["siblings"]]
    base = f"https://huggingface.co/{urllib.parse.quote(model['id'])}/resolve/{model['sha']}/"
    opened = [] if model["gated"] else [n for n in names if wanted(n)]
    return {"model": model["id"], "commit": model["sha"], "downloads": model["downloads"], "gated": bool(model["gated"]),
            "files": len(names), "safetensors": any(n.lower().endswith(".safetensors") for n in names),
            "python_files": sum(n.lower().endswith(".py") for n in names),
            "opened": list(files.map(lambda n: look_at_file(base + urllib.parse.quote(n), n, keep), opened))}


def summary():
    rows = [json.loads(line) for line in (OUT / "models.jsonl").read_text(encoding="utf-8").splitlines()]
    read = [r for r in rows if not r["gated"]]

    def says(row, words):
        return any(words in reason for o in row["opened"] for reason in o["reasons"])

    def pickles(row):
        return any(o["pickles"] for o in row["opened"])

    for text, test in (("readable without an account", lambda r: True), ("offer safetensors", lambda r: r["safetensors"]),
                       ("contain pickles", pickles), ("contain pickles, no safetensors", lambda r: pickles(r) and not r["safetensors"]),
                       ("pickles import more than weights need", lambda r: says(r, "loading imports")),
                       ("... from TorchScript", lambda r: says(r, "imports `__torch__")),
                       ("... from transformers", lambda r: says(r, "imports `transformers.")),
                       ("ask to run the author's Python code", lambda r: says(r, "trust_remote_code")),
                       ("called DANGEROUS", lambda r: any(o["verdict"] == scanner.DANGEROUS for o in r["opened"])),
                       ("have a file that was not checked", lambda r: any(o["verdict"] == scanner.NOT_CHECKED for o in r["opened"]))):
        print(f"{sum(map(test, read)):5} {text}")
    print(f"{sum(len(r['opened']) for r in read):5} files opened, of {sum(r['files'] for r in rows)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("count", type=int, nargs="?", default=1000)
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--keep", type=pathlib.Path)
    args = parser.parse_args()
    if args.summary:
        return summary()
    OUT.mkdir(exist_ok=True)
    if args.keep:
        args.keep.mkdir(parents=True, exist_ok=True)
    chosen, store = OUT / "models.json", OUT / "models.jsonl"
    if not chosen.exists():  # fixed once, because the ranking changes every day
        keys = ("id", "sha", "downloads", "gated")
        chosen.write_text(json.dumps([{k: m.get(k) for k in keys} | {"siblings": [{"rfilename": s["rfilename"]}
                          for s in m.get("siblings", [])]} for m in popular(args.count)]), encoding="utf-8")
    models = json.loads(chosen.read_text(encoding="utf-8"))[:args.count]
    done = {json.loads(line)["model"] for line in store.read_text(encoding="utf-8").splitlines()} if store.exists() else set()
    todo, start, lock = [m for m in models if m["id"] not in done], time.time(), threading.Lock()

    def one(model):
        row = look(model, args.keep, files)
        with lock, open(store, "a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")

    with ThreadPoolExecutor(24) as files, ThreadPoolExecutor(12) as pool:
        for number, _ in enumerate(pool.map(one, todo), 1):
            if number % 50 == 0:
                print(f"{number}/{len(todo)} models, {time.time() - start:.0f} s", flush=True)
    print(f"done: {len(todo)} new models in {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
