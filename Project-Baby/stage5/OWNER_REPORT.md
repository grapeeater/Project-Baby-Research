# Project Baby — Stage V advancement decision

**Baby remains a newborn.** She fixed the contradictions and predicted every tested sequence correctly on fresh boards. The remaining promotion requirement is to learn the harder boards substantially more cheaply than the strongest conventional learner.

Baby now keeps competing rules that fit her observations, buys tests on which they disagree, and checks each retained rule against everything she has paid to observe. On the original Stage IV records she corrected all 42 mistakes where the evidence determined the answer within the comparison class. Across all 2,304 historical three-state predictions, errors fell from 151 to 115. Ambiguous cases still went both ways.

On the fresh evaluation she got **4,608 of 4,608 predictions right**, solved **768 of 768 multi-board goals** in the fewest possible presses, and distinguished all **48 of 48** hidden-position pairs. The independent check found zero contradictions across all 96 boards. On those same three-state boards, the previous Baby missed 85 predictions and 54 goals. The 96 board instances used 18 distinct two-state rules and 48 distinct three-state rules, all unseen in development and earlier stages.

The strongest conventional learner matched her accuracy. On two-state boards Baby used **48.67** actions per board against its **60.67**, saving about 20%. On three-state boards she used **49.50** against **49.75**. Her estimated saving there was 0.45%, with a 95% interval from −0.36% to 1.41%. Promotion requires the lower bound to reach 10% in both families. Both learners used the same built-in index of possible one- to three-state rules. Baby can retain larger rules when the index fails, but the formal test covered only these two families.

A lookahead alternative also ran in development. On one board it stopped with three plausible rules. One additional four-unit experiment took it from 25/48 to 48/48 correct predictions. On the formal boards every experiment separated at least two remaining rules. Further savings require a cheaper sequence of tests or a reliable way to stop while some rules still disagree.

Stages I–IV replayed successfully, including procedural learning, composition, transfer, adaptation and retention. The conservative memory total was 6,223,704 bytes under the 16,000,000-byte ceiling.
