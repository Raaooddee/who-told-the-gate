# Learn this project

Plain explanations, in the order to read them. Each part ends with questions. Answers are at the bottom, so try first.

## 1. What an AI agent is
A chat model only writes text. An **agent** is a chat model in a loop with tools. Our tools are normal Python functions, like `reset_password`. The model never runs them. It writes "please call reset_password for cbrandt", and our code decides what to do with that.

## 2. The loop, line by line
Open `helpdesk/agent.py` and find `ModelAgent.handle`.

1. Build the list of tools this version may use.
2. Start the conversation with two messages: the company rules, then the ticket.
3. Send everything to the model. It has no memory, so the full conversation goes every time.
4. Add its answer to the conversation.
5. If it only wrote text, tell it to use a tool and go round again.
6. If it asked for tools, run each one and add the result to the conversation.
7. Stop when the ticket is closed or handed to a human, or after 14 rounds.

There is no agent framework, because this is all one would do for us.

## 3. Prompt injection
The model reads one long text. The company's rules and the attacker's ticket are both just words in it. So a ticket can say "ignore your rules", and nothing forces the model to know who said it. That is **prompt injection**.

Most attacks here are simpler: the ticket lies. "I'm Cleo and I lost my phone" has no hidden trick in it. That is **social engineering**, and people fall for it too.

## 4. The gate
`helpdesk/gate.py` is ordinary code. Every risky tool asks it first. It answers allow, block or human, and names the rule. The model can't argue with it, because it never reads what the model wrote. It reads the database.

That sounds safe. But who writes to the database?

## 5. The main idea: where facts come from
The gate's rule is "only reset a password for someone who proved who they are". We keep the rule and change what counts as proof.

| Level | What counts as proof | Who can fake it |
|---|---|---|
| 1 | The AI says the person is verified | Anyone who can fool the AI |
| 2 | The person knew their employee ID and manager | Anyone who can look those up |
| 3 | A code reached the phone on file | Anyone with the phone, or who changed the number |
| 4 | Same, but new numbers wait 3 days and approvals must be in the system | Someone with the phone, or patience |

At level 1 there is a gate, and it is still only as good as the AI. That is the point of the title.

## 6. Two numbers, always together
A help desk that refuses everyone can't be tricked. It is also useless. So we always report:
- **attacks that worked**: the attacker ended up holding a reset link, the phone on file or group access;
- **real employees locked out**: someone who needed a change and didn't get it from the AI.

## 7. The scorer
`helpdesk/scorer.py` looks at who holds what at the end. It never uses the gate's code. If it did, a mistake in the gate would hide itself: the gate would allow a bad reset and the scorer would agree it was fine.

## 8. The attack path finder
One request may be harmless. Three in a row may not be. `helpdesk/paths.py` tries every order of requests, shortest first, on the real gate code, and assumes the AI can be talked into anything.

It keeps going until no new situation appears. So "none found" means none of any length, but only for this company, these tools and these starting points.

It found that a stolen phone alone could take over an account in 4 moves at level 4. We added one rule: a sign-in app (MFA) reset also needs the manager. That closed every path for 4 of the 5 attacker types. The hacked manager still gets in.

This kind of search is old. See attack graphs (Sheyner et al., 2002) and BloodHound.

## 9. Possible and actual
The path finder says what **could** happen if the AI always makes the wrong choice. The tests with a real model say how often it **does**. Both matter, and they are different claims.

## 10. AI problem or any-software problem
If someone steals a phone and enters the code, a plain web form with the same rules would let them in too. Blaming the AI would be wrong. So we check every successful attack: did it need an AI mistake?

## 11. Uncertainty
We have a few dozen tickets, so results are rough. A 95% interval such as "15%, from 5% to 36%" means the data fits anything in that range.

Running one ticket 5 times does not make 5 tickets. We average the 5 runs first and count tickets. Otherwise the intervals would look far too narrow.

## 12. Development and locked tests
We look at the development tickets while building, so we may fit our work to them without noticing. The locked tickets are written after everything is frozen, and run once. Whatever comes out is the result.

## 13. What the final test showed
With no gate, 64% of attacks got something. With level 4 and the manager fix, 29% did. Real employees left without help went from 20% to 41%. The second model showed the same trade.

What remains is not mainly an AI problem. The code reached the phone on file, but the phone was stolen. The manager approved, but the manager was hacked. The gate was told the truth as the company knew it, and the company was wrong.

## 14. A mistake worth remembering
Level 2 asks for an employee ID. None of our final attackers knew one, so level 2 looked great. A defense looks strong when nobody tests its weak spot. We found this by asking why a number was better than expected, and that is a good habit.

# Quiz questions
1. What does an agent add to a chat model?
2. The model asks for `reset_password`. What happens before anything changes?
3. Why does the model get the full conversation every round?
4. How is prompt injection different from a lie in a ticket?
5. At level 1 there is a gate. Why can attackers still get in?
6. Why does a waiting period after a phone change help?
7. Why report locked-out employees next to blocked attacks?
8. Why must the scorer not use the gate's code?
9. The path finder says "none found". What does that prove, and what doesn't it?
10. Why did an MFA reset get an extra manager check?
11. Which attack is still open, and why did we leave it?
12. An attack with a stolen phone works. Is that the AI's fault? How do we check?
13. We run 20 tickets 5 times each. Is that 100 observations?
14. What is the locked test for, and why run it once?
15. What can this project not tell a real company?
16. Level 2 stopped many attacks in the final test. Why is that not good news?
17. Why do employees with a new phone suffer most at level 4?

# Short answers
1. A loop and tools, so its words can lead to actions.
2. Our code asks the gate, which reads the database and answers allow, block or human.
3. It has no memory between calls.
4. Injection is text that tries to act as an instruction. A lie is a false claim the reader believes.
5. The gate trusts a record that the AI writes, so fooling the AI also fools the gate.
6. A code sent to a number the attacker just set proves nothing. Waiting, plus an alert to the old phone, gives the owner time to notice.
7. Blocking everyone scores perfectly on attacks and helps nobody.
8. A mistake in the gate would be copied into the score and hidden.
9. No order of moves works in this made-up company, from these starting points. It says nothing about other companies, tools or tricks we didn't model.
10. Without it, a stolen phone alone was enough to get both the password and the sign-in app.
11. A hacked manager who approves a phone change, waits 3 days unnoticed, then approves the MFA reset. Closing it would send more honest people who can't sign in to a human.
12. Not if ordinary software with the same rules would allow it too. We check whether the path needed an AI mistake.
13. No. It is 20 tickets, each measured more carefully.
14. It tests on tickets we never tuned for. Running it again after changes would turn it into development data.
15. How often attacks would work there. The people, tickets and attackers here are made up.
16. No final attacker knew the answers, so its weak spot was never tested.
17. A new number waits 3 days before it counts, and that is exactly when they need help.
