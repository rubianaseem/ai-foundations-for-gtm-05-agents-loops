# Details

## API cost assumptions

The default run makes no API calls and costs nothing. Only `--claude` calls a paid API.

I have no access to anyone's billing account, so these are assumptions, not measurements:

- **Measured from this repo:** the system prompt is 727 characters and the seven tool definitions 2,132 characters. An agent loop re-sends the whole conversation every turn, so the prompt grows with each step. Replaying the simulated planner's 57 turns over the 13 leads through `ClaudePlanner.messages_for()`, prompts average 3,719 characters (largest 4,946). At an assumed 4 characters per token that is about 930 tokens, plus the 496-token tool-use system prompt Anthropic adds for Claude Haiku 4.5 (listed on the pricing page): about 1,430 input tokens per turn.
- **Claude price:** Anthropic's pricing page ([platform.claude.com/docs/en/about-claude/pricing](https://platform.claude.com/docs/en/about-claude/pricing), checked 12 Dec 2026) lists Claude Haiku 4.5 at $1 per million input tokens and $5 per million output tokens. It also lists Claude Haiku 5.5 at $0.10 input and $0.50 output for prompts up to 100,000 tokens.
- **One run of 13 leads, Haiku 4.5:** if Claude takes the same 57 turns, about 57 x 1,430 = 81,500 input tokens ($0.08) and, at about 80 output tokens per turn, 4,600 output tokens ($0.02). About 10 US cents.
- **Worst case:** every lead uses all 8 steps (104 turns) with the largest prompt and every reply hits `max_tokens=400`: about 180,000 input ($0.18) and 41,600 output ($0.21), about 39 cents. The step budget is what makes this worst case a number you can write down.
- Prices, tool-use overhead and tokenizers change. Check the page before relying on this.

Notice the shape: cost grows with steps times prompt size, and prompt size grows with steps. Loop detection and the step budget are cost controls as much as safety controls.

## Stack-swap table

| This lesson uses | Swap for | What changes |
|---|---|---|
| `SimulatedPlanner` (rule program) | Claude via `--claude`, or any model wrapped as `next_action(lead, history) -> Action` | Real planning; less predictable, so keep every control and the validator |
| Hand-written loop in `run_lead()` | Claude Agent SDK, OpenAI Agents SDK (`max_turns`), LangGraph, n8n AI Agent node | Less code; check where the step limit, retries and stop reasons live, and that you can still read the trace |
| CSV mock tools | Read-only HubSpot or Salesforce API calls, LeanData or Chili Piper lookups | Real latency and outages; retries and timeouts matter more |
| JSONL trace file | Langfuse, LangSmith, OpenTelemetry, your warehouse | Search and dashboards; mask personal data before it leaves |
| `pending_approval` rows in a CSV | A Slack approval, a HubSpot task, a Salesforce queue | A person approves in the tool they already use; the write happens only after approval |
| Simulated clock for backoff | `time.sleep` with jitter, or your platform's retry policy | Real waiting; add jitter so many retries do not hit the API at once |

## Customise for your stack

- **Your routing policy:** edit `SimulatedPlanner.next_action()` and, more importantly, `validate_decision()`. The validator is your policy written as checks.
- **Your territories and reps:** `data/territories.csv`, `data/reps.csv`, `US_WEST`, `COUNTRY_ALIASES`.
- **Your limits:** `MAX_STEPS` (longest normal path plus a little room), `MAX_ATTEMPTS`, `BACKOFF_SECONDS`, `STALE_AFTER_DAYS`.
- **Your personal domains and placeholders:** `PERSONAL_DOMAINS`, `EMPTY`.
- **Your review queue:** today it is rows in `lesson5_proposals.csv`. Give it a named owner, as the @salesoptecs post in the README says.

## How this runs today (and what production would add)

**Today:** 13 synthetic leads, five read-only tools over CSV files, a deterministic simulated planner with two deliberate bad habits, a loop with a step budget, loop detection, capped retries with a simulated backoff clock, a validator, a JSONL trace and proposals that nobody acts on. It runs in well under a second. The comparison uses 13 labels I wrote, together with the policy and the planner, so it shows the method, not performance.

**What production would add:**

- **Rules first, the loop for exceptions.** Practitioners on X keep saying routing should be inspectable rules. In this lesson the loop spent 22 of its 49 tool calls on the six leads the one-shot rule already got right. A real design would run one combined lookup and a plain rule for every lead, and send only the unclear ones through an agent loop.
- **A real planner, measured.** Run Claude (or any model) on a labelled set your team wrote, not mine, and compare it with the rule and the simulated planner. I have not run Claude live for this lesson.
- **Real retries.** Real sleeps with jitter, a retry only on errors that can succeed later (timeouts, rate limits), never on "not allowed", and a circuit breaker when a tool is down for everyone.
- **Approval and the write step.** A person approves each proposal; a separate, small, tested write step makes the change once (idempotent), with an audit log. The agent never holds write credentials.
- **Fresh data.** `AS_OF` is fixed here so output never changes. In production, staleness is checked against the real sync time of each record.
- **Trace hygiene.** The trace here holds emails. A real trace masks personal data, keeps a retention period and is searchable by lead id.
- **Monitoring.** Count stop reasons per day. A rise in `step_budget` or `loop_detected` usually means a data or tool change, not a smarter or dumber model.
