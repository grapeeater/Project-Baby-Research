# Stage XI development log

State on 2026-11-28. **No final lifetime has been run, and the sealed family has not been read or
executed by the implementation session.** Protocol: `3ce124b`.

## Changes during development (alpha and beta only)

1. A failure with a known choice was treated as proof of a prerequisite. With stale knowledge that is
   false. Prerequisites are now inferred only when the same choice later succeeds in the episode, and
   a failure counts against a choice only when no surviving hypothesis allows anything open to be
   required.
2. A disputed prerequisite is tested during learning by trying the target first.
3. Each further changed rule spawned another context. A rule only inherited from another context is
   now corrected in place; a context switch needs a memory that positively predicted the outcome.

## Development result, lifetimes 30001-30012

`compose`, `trap` and `unaffected` probes 100% in both families; every switch recovered within three
episodes; 0 false stored rules; `blank` valid; peak memory about 1.4 MB.

**C5 fails.** Failed episodes in `alternate` 120-179: `baby` 1.42, `ablated` 1.46 (needs ablated at
least 10% higher with a positive lower bound; measured 3% and 0.0). In these deterministic worlds one
contradiction already identifies the world, so weighing memories by a change-detection belief adds
almost nothing to switching between them. Keeping several memories does matter: `conventional` failed
9.9 and 6.4 episodes against `baby`'s 1.8 and 1.1.

## Not yet done

`verify.py` and `test_stage11.py` (required by the protocol before a final run).
