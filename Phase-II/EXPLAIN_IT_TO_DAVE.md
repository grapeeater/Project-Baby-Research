# Dave, imagine an AI that can learn when to look

Picture a courier carrying a sealed parcel. Green parcels go left. Amber parcels go right. There's a color reader beside the entrance to a one-way corridor. On some days a second reader works at the far end. It's quicker to use that one. If the courier walks past the first reader on a day the second is closed, the parcel is still there, the chutes still work, and the courier has lost the one thing needed to choose correctly.

A machine could learn something quite specific from that mistake: **before walking through, check whether you'll still be able to answer the question at the other end**. It could reuse that knowledge the next time it carries something different through the same corridor. That is the first “artificial brain” we would test. The second would learn a different skill: how to keep track of what you meant to do when somebody changes the order of operations. Neither exists as a working model from this campaign. The case for each rests on an experiment small enough to tell us we were wrong.

## What a conventional language model brings to the table

A typical language model breaks its input into tokens, looks up a numerical representation of each, and passes those numbers through a sequence of learned transformations. Attention lets a position draw on other positions in its available context. During training, a wrong prediction supplies a signal that is propagated backward to adjust many numerical weights. In a typical generative language model, repeated next-token predictions produce text or code. Giving it tools can connect those predictions to a game or a compiler. The original transformer paper studied sequence transduction, including translation. [Vaswani and colleagues](https://arxiv.org/abs/1706.03762)

That system has a genuine advantage. A single training example can adjust many parts of a shared representation. Similar-looking problems can benefit from one another before anyone writes down precisely what they share. Our alternatives give up that convenience. Someone has to specify what the machine can observe and do, and the machine may need to try several expensive actions to learn what one example meant.

The thought experiment was to remove those conventional assumptions and ask what computation the task itself demands. A courier needs to remember alternatives, predict consequences and choose a move. It doesn't need to spell the word “green” to send a green parcel left.

## What the three Sol investigations found

| Researcher | One idea you can picture | A second idea | Where the approach breaks |
| --- | --- | --- | --- |
| Sol 01 | Two parts of a program each ask for scratch space. After repeated clashes, the machine learns to route both requests to one place that checks whether they fit together. | Two game components repeatedly signal each other. A failed prediction suggests learning a new state or grouping the components behind one better interface. | Coordinating everything through one busy owner can slow the whole system. Regrouping an internal model cannot change how the outside game runs. |
| Sol 02 | Restore a checkpoint, make a different choice, and see how the score changes. Remember which later rules were in force at the time. | Merge two memories that predict similar futures, but keep the clue that could separate them again. | Replaying one checkpoint many times teaches little about a situation never encountered. Throwing away too much evidence can make a lost distinction unrecoverable. |
| Sol 03 | A wood crate and a stone crate can both hold a plate down. In a flooded room the wood crate may float. Keep track of *where* substitution worked. | A plan can temporarily move a weight off a plate, provided it can put the bridge back in service before someone crosses. Keep the obligation attached to the right plate and time. | Two items that do the same job can still have different identities. Two plausible repairs can compete for the same object. |

These are six plausible design ideas, with existing algorithms close to all six. Their examples surfaced a tension: sometimes it pays to forget a distinction for a while, and sometimes you must save one tiny clue before it disappears. The two Astra designs pursue those situations separately. [Sol 01](SOL_01_FUNDAMENTAL_ARCHITECTURE.md) · [Sol 02](SOL_02_FUNDAMENTAL_LEARNING.md) · [Sol 03](SOL_03_FUNDAMENTAL_INTELLIGENCE.md)

## Brain one · Where is my last chance to look?

Its working memory is a list of possibilities. “The parcel could be green or amber” stays in memory until the machine has a reason to remove an option. Its long-term memory is a set of small procedures. A procedure records what move several situations can share, where a future test can happen, what happens if the test fails and which changes would make the procedure stale.

```text
At the entrance, color is unknown.
              |
      Is the exit reader available?
         /                      \
       yes                       no
        |                         |
      walk                 use entrance reader
        |                         |
    read color              keep color in memory
        |                         |
     choose chute            walk, then choose chute
```

**How information moves.** The goal “use the right chute” asks the planner for a route. The planner looks up the relevant reader, deadline and corridor. A parcel destined only for the reception desk can take the same walk without either reading. If a reader goes out of service, the procedures that depended on it have a reason to be checked. Other learned routes need attention only if their own assumptions have changed.

**How it learns.** Begin with actions such as walking, scanning and dispatching, and a signal indicating correct delivery. The machine tries short routes and records what each reader reveals under different conditions. In a resettable game it can compare two routes from the same start. A blind walk ending in an ambiguous choice tells it where a plan went wrong. It can try an earlier scan or learn that the corridor lamp indicates the second reader is working. A useful memory contains a route and the circumstances in which waiting is affordable. If the lamp never predicts anything observable, a bigger memory cannot turn it into a reliable clue.

**How it reasons about code.** Imagine processing a stream containing the date “03/04” and a later header saying whether the month or day comes first. A parser that immediately converts and discards the text may never recover the intended date. It can retain the original string until the header arrives or obtain the format earlier. Holding many strings costs memory. A learned procedure would remember which streams supply the header in time and when the current decision can safely wait. A hand-written parser is a formidable competitor here.

**What might be original.** Robot researchers have long worked out which measurements a plan needs. Other researchers already let an agent decide whether it is worth paying to look. Our narrower idea is to let a learner package the remaining chance to observe as part of a reusable procedure. The test is whether it keeps useful knowledge when the goal changes and whether doing so saves more effort than the extra bookkeeping. A normal planner that saves conditional routes may do just as well. [Action-based sensors](https://cse-robotics.engr.tamu.edu/dshell/papers/wafr2020actionsensors.pdf) · [Act-Then-Measure](https://tdsimao.github.io/assets/pdf/Krale2023act.pdf)

## Brain two · How do I carry an intention through a change?

Imagine a game with four identical-looking pieces on a rotating ring. You intend to mark the piece originally at position 2 and turn the ring one click. If you mark first, the mark moves with the piece. If you turn clockwise first, you must now mark position 3. Counterclockwise, you must mark position 1. Calling the old position “2” more confidently won't help.

```text
                    turn clockwise
piece at 2  ------------------------------> piece now at 3
     |                                              |
 mark position 2                             mark position 3
     |                                              |
     v                turn clockwise                v
marked piece at 2 ------------------------> marked piece at 3
```

The revised instruction on the right is called a *residual action*. It carries out the remaining intention in the changed situation. A rule might need one bit of history to choose it. Suppose an earlier chime indicated which way the motor would turn, and the pieces themselves offer no visual clue. The machine has to capture the chime before placing the pending command in its queue.

**How it learns.** In a small training world a referee can tell whether the intended piece ended up marked and whether the turn happened. The machine tries the two orders and several short follow-up commands. On one set of histories only a move to the right preserves both instructions. On another only a move to the left works. If it can account for the difference using the earlier chime, it proposes carrying that bit with the queued command. The next test changes the task: can the same bit help **pick up** the originally indicated piece after a turn? That would be transfer beyond memorizing where to place marks.

There is a subtle danger in that argument. Finding one successful command in each situation doesn't establish that they require different commands. There might be a third one, “select by permanent piece ID,” that works everywhere. A small controlled world lets us count all allowed alternatives. In a large world the learner must be able to say it hasn't finished looking. It must also accept “these requests conflict” when two instructions require different final colors on the *same* piece.

**How it reasons about code.** Select the top row of a table, ask to mark it and then sort by score. If sorting jumps ahead, marking the new top row may mark somebody else's record. A stable row ID solves this immediately if the interface supplies one. If only positions and a tie-breaking rule are visible, keeping an old rank might help. Any proposed repair must still produce the right order, mark the original row and preserve the other rows. Passing a test that checks merely that there is one mark is much too easy.

**What might be original.** Version-control systems already change an edit's representation to preserve its meaning after another edit. Researchers have synthesized automatically checked ways to reconcile changes. Our bet is smaller: failures to reconcile can teach a machine *what to remember before making the next change*, and that small memory might help with a different command later. An ordinary program synthesizer given the same clues might discover it equally quickly. [Darcs](https://darcs.net/Internals/Witnesses) · [Katara](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2023/EECS-2023-2.pdf)

## What would convince us?

Give both designs games and code tasks where the hidden answer is withheld from every learner. Give a strong conventional planner, a recurrent model and a small transformer the same observations, resets, tools, feedback and deadlines. Count the cost of obtaining clues and the time spent checking failed ideas. Change a rule after the machine has learned it. Then ask how quickly it recovers and whether its new rule works on genuinely different tasks.

For the courier, the deciding comparison is a planner that already remembers conditional routes. For the turntable, it is a program synthesizer that is already allowed to save a history bit. Neither proposed brain earns much by defeating a competitor that was forbidden to use the obvious trick.

Your Ryzen 7 7700X and 32 GB of RAM are a plausible home for small controlled versions. Tables, queues and small programs can live on the CPU. The RX 9060 XT's supplied 16 GB might help if many similar checks can be batched. Three billion 16-bit weights alone occupy about 6 GB; a machine that learns a few thousand rules might still spend much more time searching than a dense model spends predicting. Nobody measured the speed or built a Windows version in this campaign. [Hardware assessment](FEASIBILITY_ASSESSMENT.md)

**My call:** test the courier first. Its failure is visible at a single doorway, and an ordinary planner can tell us exactly when a scan was needed. Keep the rotating-ring idea alive because it asks a deeper question about how memory gets invented. A field that transfers to a different operation would make a better research result than a bigger table of remembered moves. For now, both are questions worth asking at small scale. [Verdict](ASTRA_FINAL_VERDICT.md) · [Future comparisons](FUTURE_EXPERIMENTS.md) · [Full report](MASTER_RESEARCH_REPORT.md)
