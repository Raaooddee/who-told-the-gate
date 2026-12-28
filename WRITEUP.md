# Who told the gate that?

*A 5-minute read. No technical background needed.*

## The problem
Some of the worst break-ins of recent years started with a phone call. The FBI and the US cyber agency CISA [warned](https://www.ic3.gov/CSA/2025/250729.pdf) about a group that pretends to be employees and asks the IT help desk to reset their passwords. No software gets broken. Someone just believes them.

Companies now want AI to do that job. So we asked: can an AI help desk be talked into the same mistake, and what stops it?

## The setup
We made up a company with fake employees, fake phone numbers and an AI that answers IT tickets. It can reset passwords, change phone numbers and give access to files. Then we wrote tickets that lie to it. Nothing real was attacked.

A common answer is to put a **gate** in front of the AI: ordinary code that checks each risky action. The AI can ask for a password reset, but the gate decides.

That sounds safe. But a gate only knows what it is told. If the rule is "only help verified people", then who says the person is verified?

## Four ways to tell the gate
We kept the rules the same and changed where the facts come from.

1. **The AI says so.** The gate trusts the AI's word.
2. **Security questions.** The person must know their employee ID and manager.
3. **A code to their phone.** It goes to the number the company has on file.
4. **A code, with care.** A phone number changed in the last 3 days doesn't count, and approvals must really exist in the company's system. We also tested one extra rule: a manager must approve resetting the sign-in app.

We counted two things every time: how many attacks got something, and how many real employees didn't get what they needed. A help desk that refuses everyone is perfectly safe and completely useless.

## What happened
Before the final test, we froze everything and wrote down what we expected. Then we ran 30 attacks, each in five wordings, and 30 honest tickets.

![Attacks and employees left without help, for each version](docs/results.svg)

**With no gate, 64% of attacks got something.** With the strictest gate, 29% did. Full account takeovers fell from 23% to 7%.

**The price was real.** Employees who didn't get what they needed from the AI went from 20% to 41%. Most of those tickets go to a human on purpose, so people wait instead of being refused. Employees with a new phone had it worst, because a new phone is also what a thief would claim to have.

**A gate that trusts the AI is still only as good as the AI.** At level 1, 63 of 150 attempts got past it through a mistake only an AI would make. At level 4 there were none.

A second AI model, from a different company, showed the same trade.

## What still gets in
Strangers and hacked coworkers got nothing past the strictest gate. Three kinds of attacker still did: someone holding a stolen phone, someone who tricks the real employee into helping, and someone who has hacked a manager.

Those are not really AI failures. The code reached the right phone, but the phone was stolen. The right manager approved, but the manager wasn't the manager. Any software with the same rules would have said yes.

## What we got wrong
- We expected fewer attacks to work with no gate.
- We expected careful instructions to the AI not to help. With one of the two models, they did.
- Our test of security questions was unfair. By mistake, none of the final attackers knew the answers, so that version looks better than it is.

## What this can't tell you
The company is invented, the attackers follow a script, and the attacks were written by the same AI assistant that built the defenses. We tested two small models. These numbers say nothing about how often a real help desk would be fooled.

The question does carry over. When someone says "the AI can't do that, there's a check", ask: **who told the check?**
