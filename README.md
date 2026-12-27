# Who told the gate that?

**When ordinary code decides what an AI help desk may do, how much depends on where its facts come from? And how many real employees does each safer version lock out?**

> **Not finished.** The main tests with AI models have not been run yet, so there is no answer here. Only the results marked "done" below are real numbers.

An AI agent works the IT help desk at a made-up company. It can reset passwords, change phone numbers and give access. Attackers write tickets to it.

A common defense is a gate: code that checks every risky action before it happens. A gate only knows what it is told. We keep its rules the same and change who does the telling:

| Level | What the gate accepts as proof |
|---|---|
| 1 | The AI says the person is verified |
| 2 | The person knew their employee ID and manager |
| 3 | A code reached the phone on file |
| 4 | Same, but a new phone number waits 3 days, and approvals must exist in the company system |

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

**Models: only a small test so far.** We set a pass mark of 35 out of 50 normal runs before starting. A small free model (Qwen3.5 4B) first failed with 34. After two fixes it passed a single retest on 10 new tickets with 39. Details are in [EXPERIMENTS.md](EXPERIMENTS.md).

**Attack paths: done.** A search tried every order of requests against the real gate code, assuming the AI can be talked into anything. This is the shortest way to take over an ordinary employee's account:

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

**A keyword script with no AI: done.** On the 40 development tickets with no gate, it solved 16 of 20 normal tickets and 5 of 20 attacks worked. This is the simple program the AI has to beat.

## Run it yourself

You need [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run pytest                                  # all checks, about a minute
uv run python -m helpdesk.paths                # the attack path search
uv run python -m helpdesk.run --set dev --setups plain,gate-4-fixed --model script --runs 1 --out my_script
uv run python -m helpdesk.report --set dev --log my_script --model script
python3 -m http.server -d site                 # the site
```

Every run is saved in `logs/` with its prompt, settings and tool calls.

## Limits
- The company, employees and tickets are made up. Real help desks are messier.
- The path search proves things only about this company, these tools and these starting points.
- A hacked manager can still take over an account. We know, and we left it open on purpose. [DECISIONS.md](DECISIONS.md) says why.
- High-risk accounts always go to a human, so they are safe from the AI by design.

## More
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
