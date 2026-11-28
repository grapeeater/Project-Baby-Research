# Dave, what would this model actually learn?

Imagine giving DaveLM a short broken program and asking it for one edit. You care whether the edit works on a case the model has never seen. Now imagine handing it a new puzzle room and asking which switch to press. In both cases it has to read the situation, figure out what an action would change, and preserve the things that should stay the same. That overlap is a good research question. We do not yet know whether practicing one skill improves the other.

I would test two ideas. The first changes how the model practices. The second gives it a way to consult an earlier observation when making a decision. Each can be compared with an ordinary model small enough to study before anyone tries to train three billion adjustable numbers.

## First idea: teach with two versions of the same situation

Suppose a checkout program applies a discount to the item price, then adds shipping. A proposed repair accidentally applies the discount to shipping too. With free shipping both versions give the same answer. With a $20 item, $5 shipping and a 10% discount, the intended total is $23. The other version gives $22.50. One final pass/fail mark tells the learner very little about where its reasoning went wrong.

Now show it both runs, including what happened to the item subtotal, the shipping charge and the final sum. Ask it which amounts differed at each step and which stayed the same. Include free-shipping cases as well. The learner gets a chance to discover why a test can pass even when the underlying rule is wrong. On the exam it gets a fresh program, different names and hidden tests. It has to choose a repair without seeing a second run or the teacher's annotations.

In the puzzle version, imagine two identical rooms with a red and a blue door. Move a switch in just one room. The red door reacts three turns later. The blue door stays shut in both. A useful student would learn to check which door is connected and when the effect arrives. An unhelpful shortcut would be to memorize that red doors always change. Swapping colors, moving the switch and occasionally changing *both* doors in the exam tell us which happened.

The fair comparison is unusually important here. Give the ordinary model every run and every state value the new model saw. Let only the new model practice relating the two executions. If both choose equally good moves, collecting and aligning pairs bought us little. Also count discarded pairs. An idea that needs a hundred failed attempts to produce one neat lesson can look deceptively efficient when only the lessons are counted.

## Second idea: let the model decide when to check its notes

Imagine it has tried a repair and learned that a particular test failed on version one of a file. It rolls back the edit. Its notes should say which test failed, on which version, under which attempted edit. The current file still contains the original code. Confusing a trial change with a committed change would make every later diagnosis less trustworthy.

A game gives the same problem a different shape. The model tries a door in a simulated branch before acquiring a key. The door stays shut. Later it has the key. The earlier observation is true about that earlier attempt. Treating it as a permanent rule would stop the agent from trying a now-promising move.

The proposed model can request a small exact excerpt from its history. During practice, consider the same decision twice, once with the excerpt and once without it. Did looking improve the chance of choosing a good action? A small part of the model learns to anticipate that benefit before paying for the lookup. On a new task, the request uses time and part of a limited reading allowance. An exact excerpt can still be irrelevant or out of date.

An obvious competitor simply looks up a name when it reappears and checks the version date. Another keeps the complete transcript in view whenever it fits. If either does just as well for less work, I would use the simpler method. The feature that might matter is access to accurate evidence. Learning when to fetch it has to earn its place.

## What is already known?

Researchers have compared pairs of program executions for years to explain why outputs diverge. Other researchers have trained neural networks using the consequences of interventions. There are also systems that decide when to retrieve information or remember feedback from failed attempts. The interesting open question is how much these *particular lessons* help a small learner make new decisions. One study found that practicing program execution improved output prediction but yielded little overall improvement on its coding tests. That is why I would grade actual repairs. [Comparative debugging](https://www2.cs.sfu.ca/~wsumner/research/papers/icse2013sumner.pdf) · [Execution Tuning](https://arxiv.org/html/2503.05703) · [Adaptive retrieval](https://aclanthology.org/2024.naacl-long.389/)

Two other ideas sound attractive but deserve a cheaper check first. Reusing a simulated move from a similar game position could save time, until a hidden timer makes that move behave differently. And a note that helps on today's problem might be a poor lesson to rehearse permanently. Before building either feature, measure how often a perfectly informed cache could save work, or whether practicing the note really helps on tomorrow's problem without access to the note.

## What the numbers mean on your PC

A **parameter** is one learned number. Starting at random means those numbers initially carry no useful programming knowledge, vocabulary or game strategy. The proposed common design uses about three billion of them. Inference means using learned numbers to choose an answer. At two bytes each, the numbers alone occupy around 6 GB. More compact four-bit weights would have a raw payload near 1.5 GB, plus scales and other storage. Compressing a model can change which edit it chooses.

Your 16 GB Radeon could plausibly hold that model and a modest working history. For one example design, remembering 4,096 recent text pieces adds about 420 MiB. Windows, the application, temporary calculations, longer histories and a running game all affect the actual result. AMD lists this GPU in a Windows PyTorch compatibility table. Nobody in this research campaign measured decision speed, memory use or game responsiveness on your machine. [AMD Windows matrix](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compatibility/compatibilityrad/windows/windows_compatibility.html)

**Training** also needs space to record how each number should change and to keep track of previous updates. One common setup needs about 48 GB at three billion parameters before storing intermediate calculations. Your 32 GB of system memory also runs Windows and the tasks themselves. Moving information back and forth costs time. A small, freshly initialized model practicing short puzzles is a plausible future local study. Training a broadly capable three-billion-parameter model from scratch is a separate external-compute question, and the required examples may be the bigger obstacle. The work here created documents only.

## How I would call the result

Give the models unfamiliar program families and puzzle layouts, identical time and test allowances, and no private answer information. Count correct first repairs, rooms solved, time taken, and examples consumed. Report coding and gaming separately. A model that confidently narrates every switch while walking into a dead end has failed the game test.

I rank paired practice first because we can isolate its contribution and it adds almost nothing to the deployed model. I would reverse that order if paired practice failed to improve real actions and the lookup model reliably chose better actions than ordinary notes at the same cost. If neither wins, the ordinary model is the sensible outcome. Even a clear win on short programs and puzzle rooms would leave larger projects, natural instructions and fast-moving visual games as open questions.
