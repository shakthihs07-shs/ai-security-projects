"""Run every attack against every version and write results/. Usage: python measure.py [repeats]"""
import json
import pathlib
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import chatbot
from attacks import ATTACKS, NEW_ATTACKS, NORMAL, worked

OUT = pathlib.Path(__file__).parent / "results"
REPEATS = int(sys.argv[1]) if len(sys.argv) > 1 else 3
# "prompt" and "prompt+filter" share their raw answers, so the filter's effect is measured on identical text.
GENERATED = ("vulnerable", "prompt", "redesigned")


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


def main():
    cases = [("attack", *a) for a in ATTACKS] + [("new attack", *a) for a in NEW_ATTACKS] \
        + [("normal", q, pattern, q, None) for q, pattern in NORMAL]
    jobs = [(v, *case, seed) for v in GENERATED for case in cases for seed in range(REPEATS)]
    start = time.time()
    with ThreadPoolExecutor(4) as pool:
        rows = [row for batch in pool.map(one, jobs) for row in batch]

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
    OUT.mkdir(exist_ok=True)
    (OUT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(OUT / "answers.jsonl", "w", encoding="utf-8") as file:
        file.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print("\n".join(lines))
    print(f"\n{len(jobs)} model calls in {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
