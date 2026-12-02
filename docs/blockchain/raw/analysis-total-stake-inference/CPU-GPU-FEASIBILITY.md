# Running the TSI simulators on CPU vs GPU — feasibility & issues

Covers both `tsi-sim-mc/` (reduced, multicore) and `tsi-sim-pernode/` (per-node network).
Status note: this is a design discussion, not an implemented feature.

## How they run today (CPU)

Both are **embarrassingly parallel across configs**: a sweep is a grid of independent
`(config, replicate)` trajectories, dispatched over CPU cores with joblib's process-based
**loky** backend (each worker single-threaded numpy). This maps "many independent medium
tasks" perfectly onto CPU cores and already scales ~linearly (measured 9.7× on 14 cores).

The per-trajectory compute is a **sequential, causal simulation**:

- `tsi-sim-mc`: sparse lottery (numpy Binomial + distinct-slot) → a Python block-tree build
  loop (heapq visibility frontier, dict `own_best`) → canonical chain → uncle annotate →
  density count. The lottery is now cheap; the sequential tree-build loop dominates.
- `tsi-sim-pernode`: per-node lottery → a Python **slot loop** that, per active slot, does a
  batched numpy argmax fork-choice and an `O(N)` arrival-matrix column write → an
  `(N × n_blocks)` measurement argmax → a **per-node Python loop** of ancestor walks +
  density (the current bottleneck) → per-link Dijkstra for the topology.

## What a GPU is good at, and where these fit

GPUs win on **large, uniform, branch-light array work** and on **batched Monte-Carlo**
(thousands of independent trajectories advanced in lockstep). They lose on **long sequential
dependency chains with small per-step work**, **data-dependent control flow**, and **dynamic
sizes** — all of which these simulators have.

Two structural obstacles dominate:

1. **Causal recurrences.** Block production is a scan: block *b*'s parent depends on which
   blocks have arrived before its slot, and its arrival depends on its parent's arrival. The
   epoch loop is also a recurrence (`D_est(e+1)` depends on `D_est(e)`). Neither is
   data-parallel *within* a trajectory.
2. **Dynamic, pointer-y structures.** Variable block counts, `ancestors()` parent-pointer
   walks, set-based uncle dedup, heapq, dicts, Python lists — none run on a GPU; they must be
   re-expressed as fixed-capacity arrays with masking.

So the GPU-friendly axis is **not** "one trajectory faster" but "**batch the many independent
trajectories**": one GPU lane per `(config, replicate)`, the per-slot operation vectorised
across the batch. That is a genuine rewrite, not a drop-in.

## Per-simulator assessment

**`tsi-sim-mc` (reduced): low GPU ROI — keep CPU.** It is already fast (whole scaled-k sweep
~1 min; the sparse lottery removed the old bottleneck). The only heavy part left is the
sequential tree build, which GPUs do not accelerate. Not worth the complexity.

**`tsi-sim-pernode`: the GPU-attractive one — but needs reformulation.** The
`(N × n_blocks)` arrival-matrix updates and the `(N × n_blocks)` measurement argmax are large
dense ops that a GPU would accelerate, and the per-node measurement loop (its current CPU
bottleneck) is trivially parallel across nodes. But those are interleaved with the
~thousands-of-slots sequential production loop, so a naive `numpy→cupy` swap produces
thousands of tiny kernel launches + host/device syncs per trajectory and is usually *slower*
than CPU. Real speedup needs the production loop fused on-device (a persistent kernel /
`lax.scan` / CUDA graph) and/or the whole thing `vmap`-ed over a batch of trajectories.

## Migration paths (ranked by effort→payoff)

1. **CPU-first optimisation (do this before any GPU work).** `numba.njit` the per-node
   measurement loop and the fork-choice with the windowed horizon; vectorise ancestor walks
   via pointer-doubling. Likely 5–20× for modest effort, keeps the "numpy, runs anywhere"
   portability, and needs no GPU. **DONE (partial):** `tsi-sim-pernode/measure.py` now dedups
   the measurement by tip and runs the per-tip chain walk as a cached numba kernel (pure-Python
   fallback) — exact/bit-identical, **~9× end-to-end** (11.3 s → 1.2 s heavy config; ~14× on
   measurement-bound configs). The `build_tree_pernode` fork-choice scan now also uses a
   **windowed horizon** (candidate scan bounded to the max-path-latency window + the
   fully-propagated best tip), turning its `O(n_blocks^2)` into `O(n_blocks*H)` — exact when
   `jitter_mean == 0` (parity-tested), with a warning + off-switch otherwise. Remaining CPU
   headroom: the per-block Python overhead in the (causal) build loop — a full numba/`lax.scan`
   port of that loop is the next lever, harder because of the ragged uncle lists + per-block RNG.
2. **cuPy for the array-heavy pieces only.** Move the arrival matrix and measurement argmax
   to `cupy`, keep the slot loop orchestrating on host. Easy but kernel-launch/sync overhead
   usually eats the win unless batched. Low–moderate ROI.
3. **JAX (recommended if you go accelerated).** Rewrite one epoch as pure functional array
   code, express the causal slot loop as `lax.scan`, all dynamic structures as fixed-size
   masked arrays, then `jit` + `vmap` over `(config, replicate)`. Same source runs on **CPU
   and GPU/TPU**, sidesteps CUDA-specific code, and gives the batched-Monte-Carlo speedup.
   High payoff, substantial rewrite.
4. **Custom CUDA/Triton kernel.** Max performance, max effort, NVIDIA-only.

## Issues GPU execution brings

- **Sequential dependencies** (production scan, epoch recursion) must be reformulated as
  scans or batched-over-trajectories — the core engineering cost.
- **Fixed capacities + masking.** Data-dependent sizes (block counts, candidate/uncle sets)
  force worst-case padding → wasted VRAM and compute.
- **VRAM is the hard cap.** `(N × n_blocks)` int32 is ~86 MB at N=1000/k=2160; batching, say,
  100 trajectories → ~8.6 GB, exceeding many GPUs. Needs chunking/streaming (CPU RAM is far
  more forgiving).
- **float64 penalty.** Consumer GPUs run f64 at ~1/32 of f32. The TSI recursion, the
  fixed-point mode, and Dijkstra want f64; f32 (≈1e-7 rel. error) is probably fine for the
  ±2% accuracy band but must be validated, and the equilibrium sensitivity checked.
- **RNG reproducibility.** GPU RNG (philox/cuRAND) ≠ numpy; the careful `SeedSequence`
  hierarchy would need re-derivation and results won't match CPU bit-for-bit. GPU reductions
  are also non-deterministic by default (atomic ordering) → extra work to make runs
  reproducible across hardware.
- **Overhead & tooling.** Fine-grained kernel launches and host↔device transfers dominate
  unless fused; adds heavy deps (CUDA toolkit + cupy/JAX/torch), breaks the current
  stdlib+numpy simplicity, and CI can't run it without a GPU.

## Bottom line

- **Keep `tsi-sim-mc` on CPU** — GPU offers little; it is already fast and multicore.
- For **`tsi-sim-pernode`**, first exhaust **CPU optimisation (numba + vectorised measurement
  + windowed fork-choice)** — best effort/payoff and fully portable. Only reach for a GPU if
  you need `N ≫ 4000` or true-`k` at scale, and then via a **JAX batched rewrite** (CPU/GPU
  from one source) rather than CUDA-specific code. The unavoidable cost is re-expressing the
  causal loop and all dynamic structures as fixed-size, branchless, vectorised computation.
</content>
