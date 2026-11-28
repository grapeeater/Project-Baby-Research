# Replay two decisions and a correction

Open the viewer from the Project-Baby directory with `python viewer.py`. **Formal results** shows the official comparison. For the examples below, choose **Open trace…** and select `1907-baby-transfer.jsonl.gz` in `results/official/traces`. Playback starts immediately. All examples use Baby and world seed 1907.

## When to keep a field

Select **Fast** to load the trace. Once its status reads **Complete**, use **Previous page** to reach page 1. Select a numbered action to see its observation, fee, outcome and decision evidence.

| Parser episode | Actions in the official trace | What happened |
| --- | --- | --- |
| 8 · `stream/carry` · goal A · actions 26–29 | `go1 → go0 → read → out1` | The opening `m` field cost 4 to read there. Baby used `go1` to retain the raw field in the stream’s single slot. Its observed mark stayed `?` during both moves. At the closing site it paid 1 to decode the retained field, observed `1`, and chose the accepted output. |
| 10 · `stream/trailer` · goal A · actions 34–37 | `go0 → go0 → read → out0` | Baby advanced twice without retaining a field. The trailer itself offered `m`. Reading it cost 1, revealed `0`, and led to the accepted output. |

## What changed after a reader started working

In the **source** trace for the same seed, action **40** shows a paid read at badge `k` returning silence. The discovery record marks this as the second observation supporting the belief that `k` was silent. The following rows are in the **transfer** trace.

| Page and actions | Recorded decision or correction |
| --- | --- |
| 5 · 378–380 | Before relearning, `drift/cheaper` episode 11, goal A. Baby paid **3** at the opening `m` reader, saw `0`, moved and succeeded with `out0`. |
| 6 · 431 and 447 | During randomized exploration in `drift/new-late`, episode 1 paid **1** at `k` and obtained `1`. This contradicted the old rule and triggered rechecking. A second paid read returned `1` in episode 6, giving the evidence required to classify `k` as live. |
| 10 · 743–745 | After relearning, `drift/cheaper` episode 8, goal A. With the same route, costs and observed payload as episode 11, Baby moved first, paid **1** at `k`, saw `0`, and again succeeded with `out0`. |

For slower playback, **Reset** rewinds the selected trace. Choose **1 action/s**, then **Start**. Use **Pause** to hold the current record and **Start** to resume. The **Learning** tab shows the accumulated rule changes and measured memory through the current playback position.
