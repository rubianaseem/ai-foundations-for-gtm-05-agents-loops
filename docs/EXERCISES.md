# Try it yourself

Answers are in [ANSWERS.md](ANSWERS.md). Try each one before you look. Undo each change before the next.

1. **Tighten the budget.** Set `MAX_STEPS = 3` in `agent_loop.py` and run `python lesson.py`. Which leads stop on the budget? Is the result unsafe, or just unhelpful?
2. **Switch off loop detection.** Run L-004 with loop detection off. How does it stop now, and how many tool calls did it spend?

   ```bash
   python -c "import agent_loop as A; o = A.run_batch(A.SimulatedPlanner(), A.Controls(loop_detection=False), lead_ids=['L-004'])[0]; print(o.stop_reason, o.steps, o.tool_calls)"
   ```
3. **Shorten the outage.** Change `TIMEOUTS["slowcorp.example"]` from 99 to 2. What happens to L-008? What does the step 12 table say now, and is the table or the label wrong?
4. **Remove the validator.** Run the gullible planner on L-006 with the validator off. Who gets the lead? Would `outreach_allowed` be right?

   ```bash
   python -c "import agent_loop as A; o = A.run_batch(A.GulliblePlanner(), A.Controls(validate=False), lead_ids=['L-006'])[0]; print(o.status, o.owner, o.outreach_allowed)"
   ```
5. **Move the calendar.** Set `AS_OF = date(2027, 3, 15)`. Which leads go to review, and why is that the correct behaviour?
6. **Count the cost of being careful.** In `output/lesson5_eval.csv`, add up `loop_tool_calls` for the leads where the one-shot rule was already right. What does that tell you about where an agent earns its keep?
7. **Stretch: add a tool.** Add a read-only `check_rep_capacity` tool that reads a new CSV of open lead counts, make the validator refuse reps over a limit, and add a test. Keep it read-only.
