# No green without proof

When finishing code work:

1. Name the acceptance check before claiming completion.
2. Run the smallest check that exercises the changed behavior, then the relevant suite if available. Do not weaken tests or hide failures.
3. Report the exact command and result. Say explicitly what you did not run and why. Builds, linters, and unit tests are not substitutes for a requested end-to-end check.
4. If this repository includes `proof.py`, record repeatable checks with `python proof.py run --label LABEL --output .proof/LABEL.json -- COMMAND [ARGS...]`. Never put credentials in command arguments or receipts.
5. A failed, stale, or missing receipt is not a pass. Publicly share only reviewed evidence.
