# No Green Without Proof

**Give Claude Code, Codex, and other coding agents a better definition of “done.”**

A small `AGENTS.md` / `CLAUDE.md` rule and a dependency-free runner that records what you actually ran, which Git commit it ran against, and what happened.

```text
BEFORE  "Tests pass."
AFTER   unit tests · exit 0 · clean tree · 22a9e8f…
        python -m unittest discover -v
        Not run: browser E2E (no test environment).
```

## Adopt in two steps

1. Copy [the short rule](AGENTS.md) into your repository’s `AGENTS.md` or `CLAUDE.md`. If you already have project instructions, merge it rather than replacing them.
2. Copy [proof.py](proof.py) into your repo, then prefix a trusted check with it. Python 3.9+ and Git; no third-party packages.

```sh
python proof.py run --label unit --output .proof/unit.json -- python -m unittest discover -v
python proof.py check .proof/unit.json --require-head --require-clean
```

The command streams normally; the receipt does not save stdout, stderr, or environment variables. The runner preserves a failed exit code. A 124 means timeout; 127 means the command could not start. Keep receipts in CI artifacts or a local ignored directory, not in the source tree. For shared receipts use `--omit-argv` to avoid recording arguments; never pass credentials through argv; even then, review artifacts before sharing.

## What this proves, and what it doesn’t

A receipt makes a claim inspectable: label, command, exit code, UTC timestamps, and Git state before and after. The checker can require the current commit and a clean, unchanged worktree. It cannot tell whether you chose the right tests, detect all changes during execution, or prevent a deliberately forged JSON file. This is a workflow aid, not a security attestation, sandbox, or substitute for CI review. Run only commands you trust.

`--require-clean` rejects untracked source files too. The project's default receipt directory, `.proof/`, is git-ignored; add that to your own ignore file. In CI, run checks from the project root.

## Run the tests

```sh
python -m unittest -v test_proof
```

[Claude Code project instructions](https://code.claude.com/docs/en/memory) · [AGENTS.md](https://agents.md/) · MIT licensed.
