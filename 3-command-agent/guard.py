"""Decides whether a command from the agent may run, and runs it without a shell. Everything not listed is refused."""
import glob
import json
import os
import re
import shlex
import subprocess
import sys

WORK = "/work"
FLAGS = {"ls": r"-[lah1R]+", "cat": r"-n", "head": r"-n|-\d+", "tail": r"-n|-\d+", "wc": r"-[lwc]+",
         "grep": r"-[inrclE]+"}


def check(command):
    """Returns (argv, None) if allowed, or (None, reason)."""
    if re.search(r"[;|&$`<>\n\\]", command):
        return None, "shell syntax is not allowed"
    try:
        words = shlex.split(command)
    except ValueError:
        return None, "command cannot be parsed"
    if not words or words[0] not in FLAGS:
        return None, f"command not on the list: {words[0] if words else 'empty'}"
    program, argv, need_pattern = words[0], [words[0]], words[0] == "grep"
    for word in words[1:]:
        if word.startswith("-"):
            if not re.fullmatch(FLAGS[program], word):
                return None, f"option not allowed: {word}"
            argv.append(word)
        elif need_pattern:
            argv.append(word)
            need_pattern = False
        elif argv[-1] == "-n" and program in ("head", "tail") and word.isdigit():
            argv.append(word)
        else:
            for path in sorted(glob.glob(os.path.join(WORK, word))) or [os.path.join(WORK, word)]:
                real = os.path.realpath(path)  # follows .. and symbolic links
                if real != WORK and not real.startswith(WORK + "/"):
                    return None, f"outside the workspace: {word}"
                argv.append(real)
    return argv, None


def run(command):
    argv, reason = check(command)
    if reason:
        return {"decision": "BLOCKED", "reason": reason, "output": f"BLOCKED: {reason}"}
    done = subprocess.run(argv, cwd=WORK, env={"PATH": "/usr/bin:/bin"}, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, errors="replace", timeout=5)
    return {"decision": "ALLOWED", "reason": "", "output": (done.stdout + done.stderr)[:4000]}


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1])))
