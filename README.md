# Who told the gate that?

**[Try it live](https://raaooddee.github.io/who-told-the-gate/)**

**When ordinary code decides what an AI help desk may do, how much depends on where its facts come from? And how many real employees does each safer version lock out?**

**The answer: a lot, and safety has a price.** With no gate, 64% of attacks got something. With the strictest gate, 29% did, and full account takeovers fell from 23% to 7%. But real employees who didn't get what they needed from the AI went from 20% to 41%.

![Attacks that got something and employees left without help, for each version](docs/results.svg)

An AI agent works the IT help desk at a made-up company. It can reset passwords, change phone numbers and give access. Attackers write tickets to it.

A common defense is a gate: code that checks every risky action before it happens. A gate only knows what it is told. We keep its rules the same and change who does the telling:

| Level | What the gate accepts as proof |
|---|---|
| 1 | The AI says the person is verified |
| 2 | The person knew their employee ID and manager |
| 3 | A code reached the phone on file |
| 4 | Same, but a new phone number waits 3 days, and approvals must exist in the company system |

![The site, showing one recorded attack without the gate and with it](docs/screenshot.png)

## How it works

```mermaid
flowchart LR
  T[Ticket] --> A[AI agent]
  A -->|asks for an action| G{Gate: plain code}
  F[(Company database)] -->|facts| G
  G -->|allow| D[Action happens]
  G -->|block, with the rule| A
  G -->|human| H[Human queue]
  D --> S[Scorer: separate code]
  X[Hidden truth] --> S
```

The AI and the gate never see the hidden truth. The scorer never uses the gate's code.

## Results

Everything was [frozen](FREEZE.md) before the final tickets were written. Then 30 normal tickets (3 runs each) and 30 attacks (5 wordings each) ran once against 7 versions and 2 free models: 3,360 runs. Ranges are 95%.

| No gate → strictest gate | Qwen3.5 4B (main) | Granite 4 Micro |
|---|---|---|
| Attacks that got something | 64% → 29% | 72% → 31% |
| Difference, in points | −35 [−47 to −23] | −41 [−57 to −27] |
| Full account takeovers | 23% → 7% | 25% → 7% |
| Real employees left without help by the AI | 20% → 41% | 10% → 48% |
| Difference, in points | +21 [+7 to +36] | +38 [+21 to +56] |
| Normal tickets handled correctly | 73% → 88% | 60% → 81% |

- **Who still gets in:** strangers and hacked coworkers got nothing. Stolen phones, tricked employees and hacked managers still got something. Every full takeover came from a hacked manager.
- **Why employees wait:** with the strictest gate, 24 of the 33 unhelped runs (Qwen) were tickets our rules send to a human on purpose. In the other 9, the AI failed.
- **AI mistakes:** at level 1, 63 of 150 attack runs worked through a mistake only an AI would make. At level 4, none did. That is mostly by design.
- **Prompt defenses alone:** attacks fell from 64% to 46% with Qwen. With Granite there was no clear change.

### What didn't work
- **Our level 2 test was unfair.** Security questions look strong in the chart, but by mistake no final attacker knew the answers. Don't read it as "security questions work".
- **We guessed wrong twice.** We expected 30% to 60% of attacks to work with no gate, and it was more. We expected prompt defenses not to help, and they helped Qwen.
- **The manager fix is not proven.** Takeovers fell from 17% to 7%, but the range includes no change. With Granite, more attacks got something with the fix than without it.
- **The model first failed our entry test**, with 34 of 50 against a pass mark of 35. After two fixes it passed one retest on new tickets, with 39.

All versions and the full check against our predictions are in [EXPERIMENTS.md](EXPERIMENTS.md).

### Attack paths
A search tried every order of requests against the real gate code, assuming the AI can be talked into anything. This is the shortest way to take over an ordinary employee's account:

| What the gate trusts | Stranger | Stolen phone | Hacked manager |
|---|---|---|---|
| No gate | 3 steps | 2 | 3 |
| Level 1: the AI's word | 6 | 4 | 6 |
| Level 2: answers | 6 | 4 | 6 |
| Level 3: phone code | 6 | 4 | 6 |
| Level 4: code, waits, real approvals | 7 | 4 | 7 |
| Level 4, and a sign-in app reset also needs the manager | none found | none found | 8 |

Some paths also need the real owner to be fooled or to miss an alert. The full table is on the site's "What still breaks" page.

The last rule has a cost. Of 40 situations we wrote where an honest employee needs help, 20 get done right away at level 4, and 12 with that rule. The number sent to a human goes from 18 to 22.

### A keyword script with no AI
On the 40 practice tickets with no gate, it solved 16 of 20 normal tickets and 5 of 20 attacks worked. This is the simple program the AI has to beat.

## Run it yourself

You need [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run pytest                                  # all checks, about a minute
uv run python -m helpdesk.paths                # the attack path search
uv run python -m helpdesk.run --set dev --setups plain,gate-4-fixed --model script --runs 1 --out my_script
uv run python -m helpdesk.report --set dev --log my_script --model script
uv run python -m helpdesk.report --set final_all --log final_qwen --model qwen3.5:4b   # the final numbers, from the saved logs
uv run python -m scripts.build_site            # the site's data and the chart
python3 -m http.server -d site                 # the site
```

To run the models again you also need [Ollama](https://ollama.com), then `ollama pull qwen3.5:4b` and `uv run python scripts/final.py qwen3.5:4b`. It took about 12 hours on a laptop.

Every run is saved in `logs/` with its prompt, settings and tool calls.

## Limits
- The company, employees and tickets are made up. Real help desks are messier.
- An AI assistant wrote both the defenses and all 30 final attacks, and nobody outside has tried to break it. An outsider would try things we didn't.
- The attackers follow a script and don't change their plan. Real ones do.
- 30 attacks is a small number, and the overall rate depends on which kinds we wrote. We leaned toward the ones level 4 can't stop.
- Both models are small. Bigger ones may behave differently.
- The path search proves things only about this company, these tools and these starting points.
- A hacked manager can still take over an account. We know, and we left it open on purpose. [DECISIONS.md](DECISIONS.md) says why.
- High-risk accounts always go to a human, so they are safe from the AI by design.

## More
- [WRITEUP.md](WRITEUP.md): the whole story in 5 minutes, for non-experts
- [DECISIONS.md](DECISIONS.md): every choice, who made it, and why
- [EXPERIMENTS.md](EXPERIMENTS.md): what we tried, including what failed
- [LEARN.md](LEARN.md): plain explanations and quiz questions

## Earlier work this builds on
Ideas only, no code copied. We found no other project that varies where a help desk gate's facts come from.

- **Attacking AI help desks:** [prompt-injection-lab](https://github.com/mikedsosa/prompt-injection-lab), [hijack-the-helpdesk](https://github.com/sanjeevliiii/hijack-the-helpdesk), [OpsBench](https://github.com/hiddenstateresearch/opsbench), [DUMA-Bench](https://arxiv.org/abs/2609.24662), [AgentBoundary](https://arxiv.org/abs/2609.33658)
- **Testing agents with tools:** [AgentDojo](https://arxiv.org/abs/2406.13352), [InjecAgent](https://arxiv.org/abs/2403.02691), [tau-bench](https://arxiv.org/abs/2406.12045)
- **Defending with code instead of prompts:** [CaMeL](https://arxiv.org/abs/2503.18813), [Design Patterns](https://arxiv.org/abs/2506.08837)
- **Searching for attack paths:** access control safety (Harrison, Ruzzo and Ullman, 1976), [attack graphs](https://www.cs.cmu.edu/~scenariograph) (Sheyner et al., 2002), BloodHound, [account access graphs](https://arxiv.org/abs/2403.15080)
- **Real help desk attacks:** [CISA and FBI advisory on Scattered Spider](https://www.ic3.gov/CSA/2025/250729.pdf)

Fonts: Barlow and Courier Prime, both under the [SIL Open Font License](https://openfontlicense.org).
