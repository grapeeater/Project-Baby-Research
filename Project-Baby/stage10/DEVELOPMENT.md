# Stage X development log

Written before the final run. Gates in `PROTOCOL.md` were committed earlier (`a69e3e6`) and are
unchanged.

1. **World generator.** When one marking decides both the choice and the prerequisite, "unaffected"
   tasks could not be built. The changed values are now restricted to the later chain positions in
   that case, so the first two links of a chain are never changed in those worlds.
2. **Planner.** With lifetimes 10001-10003, `yard` failed (for example 0.27 on `combo`). Baby completed
   every possible prerequisite before trying a target, so wrong candidates were never ruled out. She
   now tries a target once any one candidate is satisfied. After this change, lifetimes 10001-10012
   passed every gate.
3. **Reporting added** (no behaviour change): recovery after changes, wrong-context errors, probe
   decisions, latency, CPU time, checkpoints, and `verify.py`.

Definitions fixed here:

- *Recovered*: first run of five successful episodes in a row after a change.
- *Wrong-context error*: a failed action that would have been right under the other law.
- Peak learned memory is the learner's resident size plus the preserved Stage IX checkpoint file.
- Uncertainty is counted over choices (more than one choice with over 0.1 of the weight), not over
  prerequisites. The learner has no separate query action: in learning, acting is how it asks.
