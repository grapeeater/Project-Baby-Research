# Stage XIV development log

Written before the freeze. Protocol committed first (`e2087ff`), then `g1`-`g8` were written by four
separate agents. The implementation session has not read or run them. Requirements unchanged.

- **Code brought into line with the protocol.** The protocol says she stops challenging after one
  failed attempt in an episode; the first code counted only failed challenges. Fixed before freezing.
- The four audited failures stay fixed (40 of 40 each, no wrong beliefs).
- **Cost, measured on used worlds (alternate, seeds 71001-71008).** Against the Stage XIII learner,
  failed affected episodes after switches rose (for example alpha 10 to 17, s2 18 to 33,
  oldsealed 40 to 57). Returning-world success moved little: lowest 83.0% against 89.4%. A challenge
  spends a spare action that a stale choice may then need. Not tuned further.
- On worlds outside the language (`f2`, `f5`) success is lower than before; see the protocol.
