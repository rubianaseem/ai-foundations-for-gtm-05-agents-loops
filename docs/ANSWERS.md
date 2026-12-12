# Answers

Numbers below are from my runs of this repo. If you changed other things first, yours may differ.

1. **MAX_STEPS = 3.** Nine leads stop on the budget: L-001, L-003, L-006, L-007, L-009, L-010, L-011, L-012 and L-013. Correct falls from 13/13 to 7/13, wrong assignments stay at 0, missed routes rise to 6. A budget that is too tight is safe (everything goes to a person) but useless: the queue fills with leads the loop could have routed. Set the budget from the longest normal path (5 steps here) plus a little room, not from a guess.

2. **No loop detection on L-004.** It repeats `lookup_account({"company": "Apex"})` until the step budget stops it at 8 steps and 8 tool calls, instead of 3 steps and 2 calls. Same outcome, four times the cost. With the budget off too, it runs to the 50-step safety cap (step 12). The two controls back each other up.

3. **Outage of 2 attempts.** The third attempt succeeds, the loop finds account A-107 (owner maria.g), checks consent and proposes maria.g after 6 tool calls. The table now says 12/13 with 1 wrong assignment, because my label for L-008 says review. Here the label is out of date: it was written for "lookup is down". When the situation behind a label changes, the label has to change too. Lesson 6 is about exactly this.

4. **Validator off.** The gullible planner proposes dan.k with `outreach_allowed` true, without having checked consent or the account owner. The validator is what turns "the planner says it is done" into "the evidence says it is done". Without it, one sentence in a rep note decides who gets the lead.

5. **AS_OF = 15 March 2027.** Every lead whose account was found is rejected as stale (L-001, L-003, L-006, L-007, L-009, L-013), because all account records are now over 90 days old. Correct drops to 8/13 with 5 missed routes and 0 wrong. That is right: the routing is only as fresh as the data the tools return. The fix is a fresh sync, not a looser rule.

6. **Cost of being careful.** The one-shot rule was right on L-005, L-006, L-009, L-011, L-012 and L-013. The loop spent 22 of its 49 tool calls on those six. One builder on X put it bluntly: "an agent reasoning through the same lead routing 500x a day is just an expensive zapier zap" ([post](https://x.com/BornaGrunbaum/status/2130461938824118588)). The catch is that you cannot tell in advance that L-006 was safe without looking up the account. A cheaper production design: one combined lookup for every lead, a plain rule when the answer is clear, and the loop only for the exceptions.

7. **Stretch.** Add the spec to `TOOL_SPECS` (read-only description), a method on `CRMTools` that only reads the CSV, a check in `validate_decision` that refuses a rep over the limit, and a test like `test_stale_owner_rejected`. The allowlist test will still pass, because nothing writes.
