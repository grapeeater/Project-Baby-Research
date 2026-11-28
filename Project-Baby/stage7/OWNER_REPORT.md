# Project Baby — Newborn advancement, Stage VII

**Baby remains a newborn.** The new method did not achieve the required savings and lost accuracy, so the verified Stage V implementation remains Baby’s working baseline.

The experiment chose tests by estimating how much they would reduce disagreement about future outcomes. On the fresh three-state boards, Baby averaged 48.40 actions per board. The conventional learner averaged 48.96. The paired estimated saving was 0.67%, with a 95% interval from −3.88% to 5.60%. Promotion requires the lower bound to reach 10% in both board families.

Baby got 2,279 of 2,304 three-state predictions correct, solved 340 of 384 joint goals, and distinguished 45 of 48 hidden-position pairs. The conventional learner got all predictions and goals right. All retained rules agreed with the observations Baby had paid for. On two-state boards Baby was perfect and used 50.58 actions per board against the conventional learner’s 62.73.

The errors came from four boards. Three stopped under the inherited confidence threshold while competing explanations remained. The fourth stopped because the method’s fixed sample of future probes failed to reveal a relevant disagreement. This method does not preserve the reliability demonstrated in Stage V.

An optimistic information bound helps explain the difficulty. Identifying every eligible three-state rule with zero errors requires at least 43.40 actions on average, even if Baby is given favorable knowledge about which rules can occur and every test delivers a full bit. Ten percent below the comparator’s observed mean would be about 44.06 actions. That leaves little room for an exact-identification strategy, but this bound does not establish that the promotion criteria are mathematically impossible. A decision-focused learner could in principle succeed without fully identifying every rule.

A practical research path is to seek a method that certifies agreement on the actual class of decisions before stopping and is tested against conventional learners given the same information. The present experiments do not establish that such a method reaches the promotion threshold.

All 48 fresh three-state rules differed from prior development and formal rules. Two-state rules could recur because that small rule family has been exhausted. The independent audit replayed all 128 runs. Stage V’s evidence and earlier procedural-learning results remain preserved. The conservative memory bound for the tested method was 6,225,066 bytes under the 16 MB ceiling, 1,362 bytes above the Stage V bound.
