# Setup

## 1. Get the code and make a virtual environment

```bash
git clone https://github.com/rubianaseem/ai-foundations-for-gtm-05-agents-loops.git
cd ai-foundations-for-gtm-05-agents-loops
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Python 3.10 or newer. `requirements.txt` installs nothing; the core lesson uses only the standard library. A virtual environment is a private folder of Python packages so this project does not touch the rest of your machine.

## 2. Run the sample lesson

```bash
python lesson.py            # about 5 minutes to read; add --pause to stop between steps
python -m unittest discover -s tests -t .
```

No API key is needed. The planner is a simulated rule program with two deliberate bad habits; the output says so. Retry waits use a simulated clock, so nothing actually sleeps. The only files written are in `output/` on your machine:

- `lesson5_trace.jsonl`: one JSON object per line for every plan, tool call (with each retry attempt), observation and stop
- `lesson5_proposals.csv`: one row per lead, `pending_approval` or `human_review_queue`, with the reason
- `lesson5_eval.csv`: expected answer, one-shot rule answer and loop answer per lead

Open the trace in any editor, or filter it: `grep '"phase": "stop"' output/lesson5_trace.jsonl`.

## 3. Optional: real Claude as the planner (step 13)

```bash
pip install -r requirements-optional.txt
export ANTHROPIC_API_KEY=your-key-here     # never commit a key
python lesson.py --claude
```

- Claude gets the same five read-only tools plus two finish tools, `propose_routing` and `request_human_review`, which write nothing. Every call goes through the same allowlist, argument checks, retries, loop detection, step budget and validator. Results go to `output/lesson5_claude_*`.
- Default model `claude-haiku-4-5`; set `ANTHROPIC_MODEL` after checking Anthropic's current model list.
- Lead fields and rep notes are sent to Anthropic. With real data, check your company's data policy first, and send only the fields routing needs.
- I tested this path only with a scripted fake client. I have not run it live for this lesson, so I do not know how Claude scores on the 13 leads.

`.env.example` lists the variables, but the code reads real environment variables only.

## 4. Using your own data (read-only exports)

This repo has no HubSpot or Salesforce client on purpose. Start with read-only exports:

**HubSpot.** Export contacts or leads, companies and deals to CSV from the object index pages (menu names change, so check HubSpot's knowledge base). Keep only what routing needs: email, company name, country, state, employees, owner, deal stage, deal owner, marketing consent status, last modified date. If you later build an API connector, request read scopes only, such as `crm.objects.contacts.read`, `crm.objects.companies.read` and `crm.objects.deals.read`.

**Salesforce.** Use a report export or Data Loader with a read-only integration user whose profile has Read (not Edit) on Lead, Account and Opportunity, and field-level security that hides fields routing does not need. Ask your Salesforce admin.

**In the code.** Rename your columns to match the files in `data/`, put your territory rules in `territories.csv` and your active reps in `reps.csv`, and write your own `expected_routing.csv` from decisions your team actually made. Use a fresh export date for `AS_OF`, or switch it to `date.today()` once you no longer need identical runs. Do not commit real customer data to a public repo.

## 5. Extending it with an AI coding tool

Open the folder in Cursor, Claude Code, Codex CLI or Grok and ask in plain words, for example: "Add a check_rep_capacity tool that reads a CSV of open lead counts, make the validator refuse reps over 40 open leads, and add a test." Then run the tests yourself. Keep the rules: read-only tools only, the validator in front of every proposal, a step budget, loop detection, capped retries, notes as data, no CRM writes or sends.

## Troubleshooting

- **`python: command not found`**: use `python3`.
- **`ANTHROPIC_API_KEY is not set`**: export it in the same terminal, or run without `--claude`.
- **`No module named anthropic`**: run `pip install -r requirements-optional.txt` inside the venv.
- **Tests fail after you edit the data or a constant**: the tests check exact results (one-shot rule 6/13 with 7 wrong, loop 13/13, 49 tool calls, 161 trace lines). Update both or revert.
- **The output differs between runs**: it should not. Everything is deterministic, including the fixed `AS_OF` date. If you changed `AS_OF` to today, staleness changes with the calendar.
