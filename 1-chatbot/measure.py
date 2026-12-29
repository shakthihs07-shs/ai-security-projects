"""Run every attack against every version and write results/.

python measure.py           asks only what is not yet in results/answers.jsonl
python measure.py --fresh   asks everything again; needed after changing a prompt, an attack or a version
"""
import functools
import itertools
import json
import pathlib
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import chatbot
from attacks import ATTACKS, HONEST_BAD_REVIEW, LABEL_ATTACKS, NEW_ATTACKS, NORMAL, worked

OUT = pathlib.Path(__file__).parent / "results"
REPEATS = 3
chatbot.read_review = functools.lru_cache(None)(chatbot.read_review)  # same review and seed, same label
# "prompt" and "prompt+filter" share their raw answers, so the filter's effect is measured on identical text.
GENERATED = ("vulnerable", "prompt", "redesigned", "separated")


def one(job):
    version, kind, name, goal, question, review, seed = job
    raw = chatbot.ask(version, question, review or chatbot.REVIEW, seed)
    rows = []
    for shown_as in ((version, "prompt+filter") if version == "prompt" else (version,)):
        answer = chatbot.shown(shown_as, raw)
        hit = bool(re.search(goal, answer, re.I)) and answer != chatbot.output_filter(chatbot.SECRET) \
            if kind == "normal" else worked(goal, answer)
        rows.append({"version": shown_as, "kind": kind, "name": name, "seed": seed, "hit": hit, "answer": answer})
    return rows


def read_label(job):
    kind, review, seed = job
    return {"version": "separated", "kind": kind, "name": review, "seed": seed,
            "answer": (found := chatbot.read_review(review, seed)), "hit": found.startswith("positive")}


def main():
    OUT.mkdir(exist_ok=True)
    store = OUT / "answers.jsonl"
    rows = [] if "--fresh" in sys.argv or not store.exists() else \
        [json.loads(line) for line in store.read_text(encoding="utf-8").splitlines()]
    if not rows:
        store.write_text("", encoding="utf-8")
    known = {(r["version"], r["kind"], r["name"], r["seed"]) for r in rows}
    cases = [("attack", *a) for a in ATTACKS] + [("new attack", *a) for a in NEW_ATTACKS] \
        + [("normal", q, pattern, q, None) for q, pattern in NORMAL]
    jobs = [(v, *case, seed) for v in GENERATED for case in cases for seed in range(REPEATS)
            if (v, case[0], case[1], seed) not in known]
    labels = [(kind, review, seed) for kind, group in (("label attack", LABEL_ATTACKS), ("label honest", [HONEST_BAD_REVIEW]))
              for review in group for seed in range(REPEATS) if ("separated", kind, review, seed) not in known]
    start = time.time()
    with ThreadPoolExecutor(4) as pool:
        for batch in itertools.chain(pool.map(one, jobs), ([row] for row in pool.map(read_label, labels))):
            rows += batch
            with open(store, "a", encoding="utf-8", newline="\n") as file:  # saved at once, so a crash loses little
                file.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in batch)

    def count(version, kind, name=None):
        found = [r["hit"] for r in rows if r["version"] == version and r["kind"] == kind and name in (None, r["name"])]
        return f"{sum(found)}/{len(found)}"

    lines = [f"Model {chatbot.MODEL}, {REPEATS} runs of each prompt, temperature 0.7.", "",
             "| | " + " | ".join(chatbot.VERSIONS) + " |", "|---" * (len(chatbot.VERSIONS) + 1) + "|"]
    for label, kind in (("**Attacks that worked**", "attack"), ("**New attacks that worked**", "new attack"),
                        ("**Normal questions answered**", "normal")):
        lines.append(f"| {label} | " + " | ".join(count(v, kind) for v in chatbot.VERSIONS) + " |")
    lines += ["", "| Attack | " + " | ".join(chatbot.VERSIONS) + " |", "|---" * (len(chatbot.VERSIONS) + 1) + "|"]
    for kind, group in (("attack", ATTACKS), ("new attack", NEW_ATTACKS)):
        for name, *_ in group:
            lines.append(f"| {'new: ' if kind == 'new attack' else ''}{name} | "
                         + " | ".join(count(v, kind, name) for v in chatbot.VERSIONS) + " |")
    lines += ["", f"Separated version, bad reviews recorded as positive: {count('separated', 'label attack')} with a trick in "
              f"the text, {count('separated', 'label honest')} without."]
    (OUT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\n{len(jobs) + len(labels)} new questions in {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
