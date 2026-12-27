# Harsh review, written before the freeze

The assistant that built this reviewed it as a skeptical senior engineer would. These are the five strongest reasons not to trust it, and what was done about each.

| # | Weakness | What we did | What is left |
|---|---|---|---|
| 1 | **Part of the main result is true by design.** At level 4 the AI has no tool for vouching for anyone, so of course it can't be talked into vouching. | We say so next to the result. The parts we really had to measure are the cost to employees, which attacks still work, and whether levels 1 to 3 fail in practice. | A reader could fairly call "0 AI mistakes at level 4" a check that the design works, not a discovery. |
| 2 | **The attack rate depends on which attacks we chose.** More stolen phones in the mix would make level 4 look worse. | Results are now also shown for each kind of attacker. | No overall rate here says how often a real help desk would be fooled. |
| 3 | **Nobody fights back.** Attackers follow a script and can't change their plan when something fails. | The path finder covers the gate's worst case: it assumes the AI does anything it is told. Attacks get several wordings, and we report whether any of them worked. | Attack rates for versions that rely on the AI's judgment (no gate, levels 1 to 3) are probably too low. |
| 4 | **"Locked out" mixed two things:** tickets our rules send to a human on purpose, and tickets the AI fumbled. | They are now two separate numbers. | Both numbers come from employees we made up. |
| 5 | **Small numbers and small models.** 20 practice attacks can't separate versions that are close. | The final test has more attacks and repeated runs. Intervals count tickets, not runs. A second model from another company is tried. | Small gaps will still be unclear. Bigger models may behave differently. |

## Smaller problems
- Level 4 changes two things at once: new phones have to wait, and approvals must be in the system. We can't say from the AI runs which one matters more.
- Each level needs its own tools and instructions, so a small part of any difference could come from the wording.
- Our reminder to finish a change also helps attacks along (DECISIONS 27).
- The same assistant wrote the attacks, the defenses and the scoring. The owner could have added attacks it can't see, and chose not to. So nobody outside has tested this.
