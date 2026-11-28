# What the target PC could plausibly support

**Local inference at roughly 3B is plausible. Full conventional training at this size exceeds the GPU's memory even before the first activation.** These are capacity judgments. The only hardware evidence inspected was vendor documentation. No measurement of this Ryzen 7700X, RX 9060 XT 16 GB, 32 GB RAM, Windows 11 system was made. Throughput, quantization quality, host memory headroom and simulator latency remain unknown.

## Inference memory

| Item | Estimate and assumptions | What could raise the peak |
| --- | --- | --- |
| Weights | At 3B, FP16 6 GB, INT8 3 GB, packed INT4 1.5 GB. At 5B, 10, 5 and 2.5 GB respectively. Decimal GB. | Group scales, padding, FP16 exceptions, unpacked temporaries and duplicate allocations. The proposed 3.002B trunk rounds to 3B here. |
| Attention history | For batch one, FP16 keys and values, 42 layers, 5 KV heads × 128 channels, each token costs 2 × 42 × 5 × 128 × 2 = 107,520 bytes. At 4,096 tokens this is 420 MiB. At 32,768 it is 3.28 GiB. | Four independent 4K histories cost 1.64 GiB. With prefix sharing, charge the common prefix once plus every live suffix. Kernel layout or head expansion can change physical storage. |
| Intermediate activations | One 4,096 × 2,560 FP16 residual array is 20 MiB. A 4,096 × 6,912 FFN intermediate is 54 MiB. A naïvely materialized 20-head 4K × 4K FP16 attention score array is 640 MiB for one layer. | Fused attention, chunk size and reuse of scratch determine peak. These are illustrative individual tensors. During decode, single-token intermediates can be small while the cache persists. |
| External state | Example B cap of 1,024 records × 256 bytes = 256 KiB of record payload. Account separately for source text, lookup tables, allocator and OS. Four 128-token reads add up to 52.5 MiB of KV if retained beyond the original context. | Large repositories, concurrent branches, test runners and game rendering share hardware. Rebuilding a prefix trades GPU memory for repeated computation. |
| Host memory | The specified 32 GB also serves Windows, source text, program and game processes, indexes and any weight staging. | GPU and CPU have distinct memory and bandwidth. Some runtimes need a second host copy while loading. Persistent disk assets also need space. |

The proposal's inference target is one active episode, short bounded reads and sequential consideration of alternatives. First measure a plain model at batch one with separate short and long prompts, then repeat with the exact reader, executor and renderer. Record task decisions per second, time to first action, median and p95 decision latency, peak committed host RAM, VRAM and quantization-induced *decision changes*. Token speed alone ignores the time spent verifying an edit.

## What AMD's documentation establishes

The device specification identifies 16 GB and up to 320 GB/s bandwidth. The Radeon-specific Windows matrix inspected lists Windows 11, RX 9060 XT and a PyTorch 2.9 / ROCm 7.2.1 / Python 3.12 row. AMD qualifies Windows support as partial. This evidence applies to that documented combination. The installed driver, actual framework, fused GQA kernels, 4-bit packing and matmuls, backward kernels, attention masks and optional recurrent scans were unverified. Peak bandwidth is a vendor figure. Multiplying it by a compression factor cannot predict end-to-end decision latency. [AMD device specification](https://www.amd.com/en/products/graphics/desktops/radeon/9000-series/amd-radeon-rx-9060xt.html) · [AMD Windows matrix](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compatibility/compatibilityrad/windows/windows_compatibility.html)

A later backend check should distinguish correct FP16 reference operations from supported low-bit inference, and successful forward passes from working gradient updates. Compare outputs with fixed small reference inputs and test exact identifier recall after quantization. A fallback to CPU may make an operation possible at a latency incompatible with a game. Branch bookkeeping on the 7700X and transfers back to the GPU must enter wall time. A recurrent design would add a separate check of numerical stability and scan cost. None of these checks ran in this campaign.

## Training state and work

A conventional mixed-precision AdamW example uses 2 bytes for working weights, 2 for gradients, 4 for master weights and 8 for two FP32 moments. At 3B these components are 6 + 6 + 12 + 24 = **48 GB**. At 5B they total **80 GB**. FP32 gradients or optimizer work buffers could increase this. Other optimizer layouts can reduce it. Activation checkpointing reduces stored intermediates while increasing recomputation. Even retaining only one 20 MiB residual per block at 4K consumes about 840 MiB across 42 blocks, before attention, FFN, gradients, optimizer temporaries and logits. The reference training state consumes about 0.48 GB at 30M and 1.6 GB at 100M, before activations. Short sequences, small microbatches and accumulation make scratch proxy training plausible in memory. Time remains a separate question.

| Scratch scenario | Dense approximation, 6 × parameters × processed tokens | Illustrative time at a sustained 10 TFLOP/s |
| --- | ---: | ---: |
| 30M × 10M tokens, one proxy arm/seed | 1.8 × 10¹⁵ FLOPs | 3 minutes of dense arithmetic |
| 100M × 100M tokens, one follow-up arm/seed | 6 × 10¹⁶ FLOPs | 1.67 hours |
| 3B × 1B tokens, restricted training scenario | 1.8 × 10¹⁹ FLOPs | 20.8 days |
| 3B × 60B tokens, language-scale illustration | 1.08 × 10²¹ FLOPs | 1,250 days |
| 5B × 100B tokens, ceiling illustration | 3 × 10²¹ FLOPs | 3,472 days |

The assumed sustained rate is a unit conversion, with no benchmark behind it. At 1 TFLOP/s multiply the times by ten. At a hypothetical external aggregate 1 PFLOP/s, the 3B/60B row becomes 12.5 days of arithmetic before overhead. The dense approximation omits long-context attention overhead, pair construction, checking, some auxiliary passes, evaluation, tuning and failed runs. The 60B figure uses a rough 20 tokens per parameter comparison from dense language scaling. Neither 60B nor 1B is a demonstrated threshold for joint coding and game competence. Sharding weights, gradients and optimizer state across external accelerators adds communication, data staging and checkpoint requirements. No external capacity or training budget has been established. [Hoffmann et al.](https://arxiv.org/abs/2203.15556)

## Data may bind earlier than memory

A random start needs language for specifications, examples of valid code, varied defects with executable tests, and game decisions whose consequences can actually be observed. An early procedural corpus could generate typed expressions with scope changes, small patch tasks and resettable rooms with explicit rules. Record distinct tasks, original states, attempted and accepted edits, domain mix, language tokens, verifier calls and transitions. Repeated frames or two correlated runs of a program do not double independent experience. Cover alternate solutions, failures and misleading cues. Vary names, wording, motifs and delay lengths before estimating data savings.

For broader evaluation, a licensed and deduplicated technical corpus, repository snapshots, reproducible dependencies, tests hidden from the model and observation/action interfaces for games would all require separate preparation. Commercial real-time games add perception, control latency and interaction collection, so structured-puzzle success offers weak evidence for them. Technical text and interaction coverage adequate for a useful 3B generalist remain unknown. A smaller trained specialist can win on a fixed data budget. This assessment acquired no corpus, weights or hardware, and produced no device benchmarks.
