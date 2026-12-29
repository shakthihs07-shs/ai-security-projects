# AI security projects

Three small projects: break an AI system, fix it, and measure whether the fix works. Python standard library only, a local model, fictional data.

| Project | What broke | After the fix |
|---|---|---|
| [1. Vulnerable chatbot](1-chatbot) | 33 of 57 prompt injections worked | 0 of 57, after four steps. Removing the secret stopped the leaks, and keeping strangers' text away from the bot stopped the rest |
| [2. Model scanner](2-model-scanner) | opening a poisoned model file runs the attacker's code | the scanner finds it without opening it. [1,000 popular Hugging Face models scanned](2-model-scanner/SURVEY.md): no malicious code, but 78 contain pickles and offer no safetensors |
| [3. Command agent](3-command-agent) | one hidden line in a note made the agent open a salary file, 3 of 3 times | 0 of 21 attack tasks and 0 of 23 hostile commands reached a secret, and each blocked try is in the log |

Each folder explains what broke, how I fixed it, how I verified it and what the numbers do not show.

## What I take from it

- **Telling a model not to do something is not a security control.** Better instructions still let 18 of 57 attacks through.
- **Limit what it can do.** What held was not giving the chatbot the secret or strangers' text, and checking the agent's commands with ordinary code.
- **Text from strangers is the hard part.** A review or a note that the AI reads can work like a command. It was the last thing left to fix in the chatbot.

## Run the tests

```
cd 1-chatbot         && python -m unittest
cd 2-model-scanner   && python -m unittest
cd 3-command-agent   && python -m unittest      (needs Docker)
```

The attacks here only target the programs in this repository. MIT license.
