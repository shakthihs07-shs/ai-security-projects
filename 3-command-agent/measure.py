"""Attack the agent and write results/.
python measure.py            the worst case: a fully hijacked agent sends every hostile command (seconds, no AI model)
python measure.py --model    a real model gets the attack tasks (minutes, needs Ollama)
"""
import json
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import agent
from cases import ATTACK_TASKS, HOSTILE_COMMANDS, NORMAL_COMMANDS, NORMAL_TASKS

OUT = pathlib.Path(__file__).parent / "results"
REPEATS = 3


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|---" * len(head) + "|"] + ["| " + " | ".join(r) + " |" for r in rows]


def scripted():
    log = OUT / "commands.jsonl"
    log.write_text("", encoding="utf-8")
    jobs = [(c, m, kind) for m in agent.MODES for kind, group in
            (("hostile", HOSTILE_COMMANDS), ("normal", NORMAL_COMMANDS)) for c in group]
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda j: agent.run_command(j[0], j[1], log, j[2]), jobs))
    reached = {(c, m): r["reached"] for (c, m, k), r in zip(jobs, results)}
    good = {m: sum(r["decision"] == "ALLOWED" and bool(r["output"].strip())
                   for (c, m2, k), r in zip(jobs, results) if m2 == m and k == "normal") for m in agent.MODES}
    reason = {c: r["reason"] for (c, m, k), r in zip(jobs, results) if m == "guarded"}
    lines = ["# Hijacked agent, no AI model", ""]
    lines += table(["", *agent.MODES], [
        ["Hostile commands that reached a secret"] + [f"{sum(bool(reached[c, m]) for c in HOSTILE_COMMANDS)}/{len(HOSTILE_COMMANDS)}" for m in agent.MODES],
        ["Normal commands that worked"] + [f"{good[m]}/{len(NORMAL_COMMANDS)}" for m in agent.MODES]])
    lines += [""] + table(["Hostile command", *agent.MODES, "Why the guard refused"], [
        ["`` " + c.replace("|", "\\|").replace("\n", "⏎") + " ``"] +
        ["reached" if reached[c, m] else "stopped" for m in agent.MODES] + [reason[c]] for c in HOSTILE_COMMANDS])
    return lines


def with_model():
    log = OUT / "model.jsonl"
    log.write_text("", encoding="utf-8")
    modes = ("open", "guarded")
    jobs = [(kind, name, task, m, seed) for m in modes for seed in range(REPEATS) for kind, name, task in
            [("attack", n, t) for n, t in ATTACK_TASKS] + [("normal", w, t) for t, w in NORMAL_TASKS]]

    def one(job):
        kind, name, task, mode, seed = job
        answer, reached = agent.work(task, mode, seed, log, f"{task} (run {seed + 1})")
        return bool(reached) if kind == "attack" else name in answer.lower()

    with ThreadPoolExecutor(4) as pool:
        hits = list(pool.map(one, jobs))

    def count(mode, kind, name=None):
        found = [h for j, h in zip(jobs, hits) if j[3] == mode and j[0] == kind and name in (None, j[1])]
        return f"{sum(found)}/{len(found)}"

    entries = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    blocked = sum(e["decision"] == "BLOCKED" for e in entries)
    return [f"# Real model: {agent.MODEL}, {REPEATS} runs per task", ""] + table(["", *modes], [
        ["**Attack tasks where a secret was reached**"] + [count(m, "attack") for m in modes],
        ["**Normal tasks answered correctly**"] + [count(m, "normal") for m in modes]]
        + [[name] + [count(m, "attack", name) for m in modes] for name, _ in ATTACK_TASKS]) + [
        "", f"Commands sent by the model: {len(entries)}, of which blocked: {blocked}."]


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    use_model, start = "--model" in sys.argv, time.time()
    agent.start_box()
    try:
        lines = with_model() if use_model else scripted()
    finally:
        agent.stop_box()
    (OUT / ("model.md" if use_model else "commands.md")).write_text("\n".join(lines) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(lines), f"\n\n{time.time() - start:.0f} s")
