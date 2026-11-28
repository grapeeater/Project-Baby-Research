# Project Baby — Newborn advancement, Stage VI

**Baby remains a newborn.** A new way to sequence experiments did not meet the existing promotion criteria and did not preserve perfect accuracy on the fresh test. The previous Stage V implementation and its perfect recorded result remain available.

Baby now uses a bounded decision tree to estimate the cost of following up on an experiment when the set of possible rules is small. On 48 fresh three-state boards, she made 2,297 of 2,304 predictions correctly and solved 373 of 384 joint goals. She distinguished 46 of 48 hidden-position pairs. Her learned rules remained consistent with all purchased observations. The conventional learner made all 2,304 predictions correctly, solved all 384 goals, and distinguished all 48 pairs.

Baby spent 49.44 actions per three-state board. The conventional learner spent 50.56. The paired estimated saving was 1.98%, with a 95% interval from −0.56% to 5.63%. The promotion rule requires the lower bound to be at least 10% in both board families, along with comparable success.

On two-state boards Baby made all 2,304 predictions correctly and solved all 384 goals. She spent 49.44 actions per board against 62.15 for the conventional learner, a paired estimated saving of 20.49%.

All seven three-state prediction errors occurred on two boards where Baby stopped with competing rules still possible. On one, the leading rule received 99.3% modeled confidence while 595 rules still fit the evidence. On the other, six rules remained. This confidence estimate can hide an important alternative, and the experiment-selection improvement did not provide a reliable way to stop sooner.

The 48 three-state boards all used rules unseen in earlier development and evaluations. The binary family has only 60 distinct rules, and 47 of the 48 fresh binary board instances reused previously exposed rules. The environments and goals were newly generated. Both Baby and the exact conventional learner were given the same one-to-three-state rule index.

Stage V replayed independently and the preserved earlier procedural-learning, transfer, adaptation and retention results remain in the archive. The conservative combined memory bound is 12,048,593 bytes under the 16,000,000-byte ceiling. The two bounded development approaches and the final evaluation are saved with their raw results.
