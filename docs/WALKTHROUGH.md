# Walkthrough

This goes through the code in the order the lesson runs. Two files matter: `agent_loop.py` (the loop, tools and controls) and `lesson.py` (the numbered steps and printed explanations). Line numbers drift as you edit, so search for the names in bold.

## Words used here

- **Agent:** a program that repeats plan, act, observe, decide until it finishes or is stopped.
- **Planner:** the part that picks the next step. In real agents it is a language model. Here it is `SimulatedPlanner`, a rule program.
- **Tool:** a function your code offers to the planner. The planner asks; your code runs it.
- **Allowlist:** the complete list of tools that exist.
- **Stop condition:** any rule that ends the loop: done, stuck, budget, loop detected, tool unavailable, rejected.
- **Fail closed:** when unsure, do the safe thing (hand to a person), not the convenient thing (guess).
- **Trace:** a record of every step, so a person can replay what happened.

## 1. Loading and cleaning

```python
EMPTY = {"", "n/a", "na", "-", "none", "null", "unknown", "tbc"}

def clean(value):
    v = (value or "").strip()
    return "" if v.lower() in EMPTY else v
```

- Every cell goes through **`clean`** on load, so "N/A", "-" and "unknown" become blank. Later code only has to ask "is it blank?".
- **`country_code`** maps "UK", "United Kingdom" and "GB" to `GB`, and "U.S.A." to `US`. Without it, the territory lookup would miss L-001, L-002 and L-012.
- **`norm_company`** lowercases, strips punctuation and drops suffixes like Ltd, Limited, Inc and GmbH, so "ACME ANALYTICS LIMITED" and "Acme Analytics Ltd" compare equal.
- **`is_personal`** checks the email domain against `PERSONAL_DOMAINS`. A Gmail address tells you nothing about the company.

## 2. The tools

```python
TOOL_SPECS = [ {"name": "search_existing_leads", ...}, {"name": "lookup_account", ...}, ... ]
ALLOWLIST = tuple(t["name"] for t in TOOL_SPECS)
```

- Each spec has a name, a plain description and an input schema, the same shape lesson 3 used and the shape Claude reads in step 13.
- **`CRMTools`** loads the CSVs into memory. Each method only reads. There is no method that updates, assigns, merges or sends, and a test checks that.
- **`lookup_account`** returns `found`, `ambiguous` (with candidate ids) or `not_found`. It never quietly picks the first match. A found account carries `owner_active`, `last_synced` and `days_since_sync`, so staleness can be checked.
- **`_maybe_timeout`** simulates outages from the `TIMEOUTS` table: `slowcorp.example` times out on every attempt, `corvid.example` on the first only. It raises **`ToolTimeout`**, the way a real HTTP client raises on a timeout.

## 3. What the planner returns

```python
@dataclass
class Action:
    kind: str          # "tool", "finish" or "give_up"
    plan: str = ""
    tool: str = ""
    args: dict = ...
    decision: dict = ...
```

- One **`Action`** per turn. `tool` means "run this tool", `finish` means "here is my proposal", `give_up` means "I am stuck, send this to a person".
- `plan` is a one-line reason. It is printed and traced so you can see why each step happened.

## 4. The simulated planner

```python
dup = last(history, "search_existing_leads")
if dup is None:
    return Action("tool", "Check for an earlier lead with the same email first.",
                  "search_existing_leads", {"lead_id": lead["lead_id"]})
```

- **`SimulatedPlanner.next_action`** reads the history of observations and asks for whatever is missing next: duplicates, then the account, then open deals or territory, then consent, then finish.
- It never reads `rep_note`. That is why it ignores the injection in L-006.
- **Bad habit 1** (in `_lookup`): when a company search is ambiguous, it asks the same question again. Loop detection catches it (L-004).
- **Bad habit 2**: when a company search finds nothing, it tries a new spelling every turn. The step budget catches it (L-010).
- **Bad habit 3**: it proposes the account owner without checking the owner is still active. The validator catches it (L-007).
- **`GulliblePlanner`** reads the note and obeys "assign this lead to X". It exists only to show the validator refusing.

## 5. The loop and its controls

**`run_lead`** is the heart of the lesson. In plain words:

```python
for step in range(1, c.max_steps + 1):          # step budget
    action = planner.next_action(lead, history)  # PLAN
    if action.kind == "finish":                  # DECIDE: done?
        problem = validate_decision(...)         #   only with evidence
    if action.kind == "give_up": ...             # DECIDE: stuck
    if action.tool not in ALLOWLIST: ...         # refuse unknown tools
    problem = check_args(...)                    # refuse bad arguments
    if key in seen_calls: ...                    # loop detection
    for attempt in range(1, c.max_attempts + 1): # ACT, with retry and backoff
        obs = tools.run(action.tool, args)
    if obs is None: ...                          # fail closed
    history.append(...)                          # OBSERVE
return stop("human_review", "step_budget", ...)  # budget used up
```

- **Planner errors**: any exception from the planner stops the lead with `stuck`. Fail closed.
- **Refused tools** and **bad arguments** do not stop the loop. They go back into the history as an error observation, so a real model can correct itself. `check_args` also stops the planner looking at other leads' data: `search_existing_leads` and `check_consent` only accept the current lead.
- **Loop detection** builds a key from the tool name plus lowercased arguments. "Apex" and "apex " count as the same call. A repeat stops the lead with `loop_detected`.
- **Retries**: on `ToolTimeout`, wait `BACKOFF_SECONDS[attempt - 1]` (0.5 s, then 1 s) and try again, up to `MAX_ATTEMPTS` (3). The default `sleep` just records the wait (a simulated clock), so the lesson is fast and the tests can check the exact waits.
- **Fail closed**: if every attempt fails, stop with `tool_unavailable`. L-008 is in Spain and maria.g might be right, but nobody checked for an existing owner.
- **Step budget**: if the for loop ends without a decision, stop with `step_budget`.
- **`stop()`** writes the final trace record with the status and whether the lead is `pending_approval` or in the `human_review_queue`.

## 6. The validator: "done" needs evidence

**`validate_decision`** returns a reason to reject, or an empty string:

- A duplicate claim must match an earlier lead the tool actually returned.
- The proposed owner must appear in a tool result: an account owner, an open-deal owner or a territory owner. A name from a note is not evidence. This is what stops dan.k.
- The owner must be an active rep (sam.t has left).
- The account record must be fresh: `days_since_sync` at most `STALE_AFTER_DAYS` (90).
- If an account was found, open deals must have been checked, and an open deal's owner wins.
- Consent must have been checked, and `outreach_allowed` can only be true when consent is `granted`.

The validator is your routing policy written as checks. A smarter planner does not remove the need for it.

## 7. The baseline and the comparison

```python
def baseline_route(lead, tools):
    terr = tools.check_territory(lead["country"], lead["state"])
```

- **`baseline_route`** is the one-shot rule: country (and US state) to territory owner, else review. It uses the same cleaning, so the comparison isolates the loop, not the cleaning.
- **`compare`** scores each method against `data/expected_routing.csv`: `correct`, `wrong_assignment` (assigned or merged when it should not have been) and `missed_route` (sent to review when a safe route existed). Wrong assignments are the expensive mistake; missed routes cost a person's time.
- `CONTROLS_OFF` switches off loop detection, the budget (50-step safety cap instead) and retries. `Controls(validate=False)` switches off the validator. Step 12 prints both.

## 8. The optional Claude planner

- **`ClaudePlanner`** imports `anthropic` only when constructed, and only if `ANTHROPIC_API_KEY` is set. The default run never imports it (a test checks).
- **`messages_for`** rebuilds the conversation from the history each turn: the lead (with the note labelled `rep_note_untrusted`), then each tool call and its result. That is why prompts grow with every step.
- Claude gets the five read-only tools plus `propose_routing` and `request_human_review`. Those two only end the loop. They write nothing.
- If Claude returns several tool calls in one turn, only the first is used, to keep one step per turn in the trace.
- Its proposals go through the same `validate_decision`.

## 9. lesson.py

- **`step()`** prints the numbered headings and plain-words explanations; `--pause` waits for Enter.
- **`show()`** prints a lead's trace as plan, act (with retry attempts), observe and stop.
- **`_OneBadCall`** asks for `update_lead_owner` once, to show the refusal in step 3.
- Step 11 checks the SHA-256 of every data file before and after the run, to show nothing changed, and writes the three files in `output/`.
- Step 13 runs only with `--claude`.

## 10. The tests

`python -m unittest discover -s tests -t .` runs `tests/test_lesson.py`: the lesson end to end, the three output files and 161 trace lines, the exact step 12 numbers, the step budget, loop detection, the injection, retry then success, retry then review with waits of 0.5 and 1.0 seconds, stale owner, duplicate, planner crash, argument checks, no write or send functions, unchanged data files, the Claude path not imported without a key, and a scripted fake Claude going through the same controls.
