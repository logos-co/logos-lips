# [RFC] Cryptarchia: Round the total stake inference divisions toward zero

**Motivation and proposal:** [PR #570](https://github.com/logos-co/logos-lips/pull/570)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | The specification names `beta = 1.0` and `f = 1/30` next to `beta_p = 1000` and `f_p = 33`; Details quotes the new paragraph exactly, link included; the Discussion says the node computes the same values in the same order and casts the truncated coefficient to `i128` | 2026-12-01 |

## Reviewer Orientation

Single-document change: read the [Algorithm](../cryptarchia-total-stake-inference.md#algorithm) of the Total Stake Inference, the reference code and the paragraph under it; focus on the [rounding of the divisions](#1-every-division-rounds-toward-zero-on-i128).

# Discussion

## Every division rounds toward zero

The three divisions of the algorithm are the integer division of Rust on `i128`, which rounds the quotient toward zero. Three reasons settle it:

- The reference code is Rust, and the reference node computes the same values with the same operations, in the same order. `StakeInference::total_stake_inference` (`ledger/src/cryptarchia/stake.rs`) computes every intermediate value as an `i128`, with the `/` operator of Rust: `tse_p * density_diff_p / expected_density_p`, then `beta_p * slot_activation_error_p / PRECISION`, then `(tse_p - correction_p) / PRECISION`, then `max(_, 1)` and a conversion to `u64`.
- Rounding toward zero rounds the magnitude of the slot activation error and of the correction down whatever their sign. An epoch with a measured density above the expected one and an epoch with a density below it by the same amount give corrections of the same size.
- It follows the rounding of measurements in the cryptoeconomics specifications, toward zero ([RFC-503 Rounding](RFC-503-cryptoeconomics-define-the-lepton-as-the-indivisible-token-unit.md#rounding)).

The cost falls on implementations in languages whose integer division rounds toward negative infinity, such as `//` in Python: they compute a negative quotient as the negated quotient of the magnitudes. The specification says so next to the code.

Each division loses less than one unit of its quotient. The first two quotients are scaled by `PRECISION`, so each of them loses less than a thousandth of a LEPTON, and the last division loses less than one LEPTON of `D`.

## `beta_p` and `f_p` are truncated toward zero

`beta_p` and `f_p` are `beta * PRECISION` and `f * PRECISION` truncated toward zero. The node computes them in binary64 floating point: `f64::trunc(learning_rate * PRECISION as f64) as u64`, and the same truncation, cast to `i128`, for the slot activation coefficient, which it holds as a fraction and converts with `numerator as f64 / denominator as f64` (`utils/src/math.rs`). The reference code writes the same expressions. For the values of the specification, `beta = 1.0` and `f = 1/30`, the binary64 products are `1000` and `33.333333333333336`, and the exact products truncate to the same integers, so the specification gives the values: `beta_p = 1000` and `f_p = 33`.

`f_p = 33` puts the expected density at `0.033` occupied slots per slot, 1% below `f = 1/30`. This RFC states the value the node uses and leaves the precision of `f` as it is.

## Widths

`tse_p` is below `2^74`, since the estimate is a `u64` scaled by `1000`. With the Cryptarchia constants (`k = 2160`, `f = 1/30`), `PERIOD` is `388800` slots, so `|density_diff_p|` is at most `PERIOD * PRECISION`, below `2^29`. The largest intermediate value, `tse_p * density_diff_p`, is below `2^103`, inside `i128`. The specification states this bound under the code.

# Details

## 1. Every division rounds toward zero on `i128`

The reference code of the [Algorithm](../cryptarchia-total-stake-inference.md#algorithm) types every operand of a division as `i128`, with explicit casts, and every statement ends with a semicolon:

```diff
-        let slot_activation_error_p: i128 = (tse_p * density_diff_p) / (expected_density_p as i128)
-        let correction_p: i128 = (beta_p * slot_activation_error_p) / PRECISION;
-        let new_total_stake_estimate = (tse_p - correction_p) / PRECISION;
+    let slot_activation_error_p: i128 = (tse_p * density_diff_p) / (expected_density_p as i128);
+    let correction_p: i128 = ((beta_p as i128) * slot_activation_error_p) / (PRECISION as i128);
+    let new_total_stake_estimate: i128 = (tse_p - correction_p) / (PRECISION as i128);
```

A paragraph under the code states the arithmetic:

```diff
+`beta_p` and `f_p` are `beta * PRECISION` and `f * PRECISION` truncated toward zero: `1000` and `33` for `beta = 1.0` and `f = 1/30`. The rest is integer arithmetic on the types shown, in the order shown, so that every node infers the same estimate, which sets the [lottery thresholds](cryptarchia-proof-of-leadership.md#lottery-approximation) of the next epoch. Every division is the integer division of Rust on `i128`, which rounds the quotient toward zero. `slot_activation_error_p` and `correction_p` are negative whenever the measured density exceeds the expected one, and the division rounds their magnitude down whatever their sign, so deviations of equal size above and below the expected density give corrections of equal size. In a language whose integer division rounds toward negative infinity, such as `//` in Python, a negative quotient is the negated quotient of the magnitudes. With the parameters above, every intermediate value fits in `i128`: the largest, `tse_p * density_diff_p`, is below `2^103`.
```

## 2. `beta_p` and `f_p` use `f64::trunc`

The undefined `truncate` gives way to the Rust expression the node uses, and `beta` joins the typed inputs:

```diff
-const PRECISION: u64 = 1e3
+const PRECISION: u64 = 1000;
 fn total_stake_inference(total_stake_estimate: u64, epoch_slot: u64) -> u64 {
+    // beta: f64
     // f: f64
     // ...
-    let beta_p: u64 = truncate(beta * PRECISION)
-    let f_p: u64 = truncate(f * PRECISION)
+    let beta_p: u64 = f64::trunc(beta * PRECISION as f64) as u64;
+    let f_p: u64 = f64::trunc(f * PRECISION as f64) as u64;
```

The Total Stake Inference revision is 1.1.4.

## Chores

- The other statements of the reference code end with a semicolon, and the last four lines of the function body take the indentation of the rest.

# Implementation

- [ ] Add a test to `ledger/src/cryptarchia/stake.rs` with `k = 2160`, `f = 1/30` and a learning rate of `1.0`: an estimate of `1286` LEPTA and a measured density of `13000` occupied slots infer `1302` (rounding down would give `1303`).
- [ ] Verify the implementation matches this specification.

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Total Stake Inference](../cryptarchia-total-stake-inference.md) | Modified | Revision 1.1.4 |
