# Experiment log

Everything we tried, in order, including what failed.

| Date | What | Result |
|---|---|---|
| 2026-12-27 | No-AI script on the first small-test tickets | Solved 10 of 10. The tickets were too tidy to test anything, so 6 were rewritten before any model ran. |
| 2026-12-27 | No-AI script on the final small test | 5 of 10 normal solved, 0 of 5 attacks worked. |
| 2026-12-27 | First attack path search | **Wrong:** found no path even with no gate. State copies were broken. Starting each move from a clean copy fixed it. We never confirmed the exact cause. |
| 2026-12-27 | Path search, second version | Too slow to finish. Shortcuts were added, then checked against a slow version that tries everything. |
| 2026-12-27 | Path search on all fact levels | A stolen phone alone takes over an account in 4 steps, even at level 4. |
| 2026-12-27 | Four possible rule fixes, every combination | Kept one: a sign-in app reset also needs the manager. It closes every path for 4 of 5 attacker types. Two others close none on their own. |
| 2026-12-27 | No-AI script on 40 development tickets | No gate: 16 of 20 normal solved, 5 of 20 attacks worked, 1 full takeover. Full gate: 17 of 20, 3 of 20, no takeover. |
| 2026-12-27 | Test command used by the GitHub workflow | **Failed:** it couldn't find our code. Every push would have failed. Fixed with one setting. |
