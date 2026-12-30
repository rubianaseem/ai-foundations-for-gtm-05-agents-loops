This project now lives in [ai-foundations-for-gtm](https://github.com/rubianaseem/ai-foundations-for-gtm/tree/main/05-agents-loops). This repository is archived and kept for history.

# AI Foundations for GTM, Lesson 5: Agents and Loops

**An agent is a loop: plan, call a tool, read the result, decide. Watch one route messy inbound leads and see why the real work is in the stop conditions. About five minutes, no API key.**

Built by Rubia Naseem, GTM Engineer (12+ yrs CRM/RevOps, HubSpot & Salesforce).

Lesson 5 of 8 in my beginner series *AI foundations for GTM, RevOps and Marketing Ops*. Synthetic data. The planner is a simulated rule program, not real AI.

## Why I made this

"Agent" gets sold as magic. Under the hood it is a loop, and Anthropic names the part that matters: agents need "ground truth" from the environment at each step, and it is "common to include stopping conditions (such as a maximum number of iterations) to maintain control" ([Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)). OpenAI's Agents SDK does the same: "If we exceed the `max_turns` passed, we raise a `MaxTurnsExceeded` exception" ([running agents](https://openai.github.io/openai-agents-python/running_agents/)).

Routing people are rightly sceptical. Stephen Stilwell: "When lead routing breaks, a rule you can inspect saves time" ([post](https://x.com/stephenstilwell/status/2127262596198023513)). And from @salesoptecs: "Send incomplete records to an exception queue with a named owner. Otherwise automation just distributes the data problem faster" ([post](https://x.com/salesoptecs/status/2129433672814051537)). So the loop is measured against a plain rule, and every stuck lead goes to a person.

## What you'll learn

- What an **agent loop** is (plan, act, observe, decide) and how it differs from a **one-shot rule**
- **Read-only tools on an allowlist**, and why no write or send tool exists at all
- **Stop conditions**: done (checked by a validator), stuck, a **step budget**, **loop detection**
- **Retry with backoff**, then **fail closed** to a human review queue
- Why a rep note saying "assign this lead to me" is **data, never an order**
- Reading a **JSONL trace** of every step

## Where each step runs

1. **GitHub** stores the code and synthetic leads, accounts, deals, territories and consent.
2. **Your terminal** (Mac Terminal or the Cursor terminal) runs `lesson.py`. No API key needed.
3. **Optional Claude** (step 13) plans through the same loop and validator, only with `--claude` and a key.
4. **Files written** stay in `output/` on your machine: a JSONL trace, proposals and an eval table.
5. **No CRM writes, no sends.** There is no HubSpot, Salesforce or email client in this repo.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # nothing to install for the core lesson
python lesson.py                  # add --pause to stop between steps
python -m unittest discover -s tests -t .
```

## Example output (real run, simulated planner, synthetic data)

```
  [L-008]
   ...
          attempt 1: TIMEOUT, wait 0.5 s then retry (simulated clock)
          attempt 2: TIMEOUT, wait 1.0 s then retry (simulated clock)
          attempt 3: TIMEOUT, no retries left
   STOP: tool_unavailable -> human_review (human_review_queue)

  method                                 correct  wrong  missed  tool calls
  one-shot rule (country only)              6/13      7       0           0
  agent loop, all controls on              13/13      0       0          49
  same planner, validator off              12/13      1       0          49
  same planner, budget/loop/retry off      12/13      0       1         134
```

I wrote the leads, policy, planner and expected answers, so 13/13 shows the method works as designed, not how an agent performs on your data. Three correct reviews come from controls stopping a planner I gave bad habits on purpose. With the budget and loop detection off, two leads ran to the 50-step safety cap.

## Human approval

Nothing here assigns a lead. Every outcome is a proposal marked `pending_approval` or a review-queue item with a plain reason. A person makes the change in the CRM. Lesson 7 goes deeper.

## Try it yourself

1. Set `MAX_STEPS = 3` in `agent_loop.py`. Which leads stop early, and is that safe?
2. Run with loop detection off: `Controls(loop_detection=False)`. What happens to L-004?

Exercises: [docs/EXERCISES.md](docs/EXERCISES.md). Answers: [docs/ANSWERS.md](docs/ANSWERS.md).

## Common beginner mistakes

- **No step budget.** A confused planner never finishes; a real model bills every turn.
- **Trusting "done".** Check the proposal against tool results.
- **Retrying forever.** Back off, cap the attempts, then hand to a person.
- **Write tools "for later".** If it cannot write, it cannot write the wrong thing.
- **Obeying notes.** CRM text is data written by anyone.
- **An agent where a rule works.** Measure both.

More in [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md).

## Where you'll see this for real

- [inbound-lead-router-n8n-to-python](https://github.com/rubianaseem/inbound-lead-router-n8n-to-python): full rule-based inbound routing with dedupe, CRM match, round robin and an error branch.
- [gtm-agent-langfuse-tracing](https://github.com/rubianaseem/gtm-agent-langfuse-tracing): tracing for a lead-routing agent, the grown-up version of the JSONL trace.
- [consent-failclosed-send-guard](https://github.com/rubianaseem/consent-failclosed-send-guard): unknown consent held, not sent: fail closed for outreach.

## Series index

1. [What a language model actually does](https://github.com/rubianaseem/ai-foundations-for-gtm-01-what-an-llm-does)
2. [Prompts and structured output](https://github.com/rubianaseem/ai-foundations-for-gtm-02-prompts-structured-output)
3. [Tools and function calling](https://github.com/rubianaseem/ai-foundations-for-gtm-03-tools-function-calling)
4. [Embeddings and retrieval](https://github.com/rubianaseem/ai-foundations-for-gtm-04-embeddings-retrieval)
5. Agents and loops (this lesson)
6. [Evals for beginners](https://github.com/rubianaseem/ai-foundations-for-gtm-06-evals-for-beginners)
7. [Guardrails and human approval](https://github.com/rubianaseem/ai-foundations-for-gtm-07-guardrails-human-approval)
8. [MCP for GTM](https://github.com/rubianaseem/ai-foundations-for-gtm-08-mcp-for-gtm)

Previous: [lesson 4](https://github.com/rubianaseem/ai-foundations-for-gtm-04-embeddings-retrieval). Next: [lesson 6, Evals for beginners](https://github.com/rubianaseem/ai-foundations-for-gtm-06-evals-for-beginners). Series index: [lesson 1 README](https://github.com/rubianaseem/ai-foundations-for-gtm-01-what-an-llm-does#series-index).

## More

- [SETUP.md](SETUP.md): setup, read-only exports, optional Claude, troubleshooting
- [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md): line by line
- [docs/DETAILS.md](docs/DETAILS.md): costs, stack swaps, production gaps
