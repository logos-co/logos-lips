# Mix Cover Traffic

| Field | Value |
| --- | --- |
| Name | Mix Cover Traffic |
| Slug | 161 |
| Status | raw |
| Category | Standards Track |
| Editor | Prem Prathi <prem@status.im>, Akshaya Mani <akshaya@status.im> |
| Contributors |  |

<!-- timeline:start -->

## Timeline

- **2026-05-11** — [`1ac7689`](https://github.com/logos-co/logos-lips/blob/1ac7689ee3fe1665d5d5d1bf9c180ed951cc660d/docs/anoncomms/raw/mix-cover-traffic.md) — chore: split ift ts specs (#334)
- **2026-05-11** — [`2aa2bcd`](https://github.com/logos-co/logos-lips/blob/2aa2bcd89c58ccc4453207edeb8269e66a631b48/docs/ift-ts/raw/mix-cover-traffic.md) — feat: Mix Cover Traffic specification (#311)

<!-- timeline:end -->

## Abstract

This document specifies the cover traffic architecture for the [libp2p Mix Protocol](./mix.md).
It defines how each mix node emits cover on a Poisson clock
and divides its rate-limit budget between origination and forwarding.
Under this specification, every packet a mix node originates leaves on a tick of a random clock
whose gaps do not depend on the node's traffic,
so an observer of the node's outgoing link cannot tell
whether it is sending its own messages, how many, or when.
An observer who also counts the node's incoming link can still learn how many of its messages go unanswered.

## 1. Introduction

The Mix Protocol provides sender anonymity through layered encryption and per-hop delays,
and defines cover traffic as a pluggable component ([Mix Protocol Section 6.4](./mix.md#64-cover-traffic)).
Without cover traffic,
an adversary observing a mix node's emissions can mount several attacks:

- **Traffic analysis**: by correlating emission bursts with known events,
  an adversary can link a node's activity periods to specific senders or recipients.
- **Intersection attack**: by observing which nodes are active each time a message reaches its destination,
  an adversary can progressively narrow down the set of possible senders across multiple messages.
- **Timing correlation**: by matching idle and active periods across mix nodes,
  an adversary can correlate ingress and egress packets.

These attacks rely on the same weakness.
A node's emission pattern leaks whether it is carrying non-cover traffic,
either in how many packets it emits or in when it emits them.

This specification provides a concrete instantiation of the cover traffic component,
compatible with [Mix DoS Protection](./mix-dos-protection.md)
and specifically with [Mix RLN DoS Protection](./mix-dos-protection-rln.md),
that removes that weakness for the packets a node originates.
A node emits one packet on every tick of a clock whose gaps are exponentially distributed and independent of its traffic,
taking a message of its own when one is waiting and a loop packet when none is,
so its originations have the same rate and distribution whatever the node is doing ([Section 8.1](#81-emission-unobservability)).

Since a loop and an answered message each bring one packet back,
unanswered messages stay visible on the node's incoming link ([Section 8.3](#83-inbound-observability)).
Hiding them would require cover that does not return to the originator,
or cover that keeps the node's incoming traffic at a constant rate,
both left to future work ([Section 10](#10-future-work)).

## 2. Terminology

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL"
in this document are to be interpreted as described in [RFC 2119](https://datatracker.ietf.org/doc/html/rfc2119).

Other terms used in this document are as defined in the [libp2p Mix Protocol](./mix.md), [Mix DoS Protection](./mix-dos-protection.md), and [Mix Key Rotation](./mix-key-rotation.md).

The following additional terms are used throughout this specification:

- **Cover Packet**
  A dummy Sphinx packet that carries no application payload
  and is indistinguishable from non-cover Sphinx packets in structure, size, and routing behavior.

- **Loop Packet**
  A cover packet that follows a valid mix path and returns to the originating node
  ([Mix Protocol Section 6.4](./mix.md#64-cover-traffic)),
  the only kind of cover packet a node emits under this specification.

- **Origination**
  A packet a node emits on its own account,
  namely a locally originated message, a SURB reply the node produces as an exit, or a cover packet.
  Forwarded packets are not originations.

- **Initiating-Only Node**
  A node that sends its own messages through the mixnet but does not forward traffic,
  typically short-lived and with a dynamic identifier.

- **Path Selector**
  The path selection component configured for the Mix Protocol instance
  ([Mix Protocol Section 6](./mix.md#6-pluggable-components)),
  whose strategies are being specified in [Mix Path Selection](https://github.com/logos-co/logos-lips/pull/445).

- **Epoch**
  A fixed time window of duration `P` seconds during which each mix node is permitted to emit at most `R_node` packets,
  as enforced by the DoS protection mechanism.
  Under [Mix RLN DoS Protection](./mix-dos-protection-rln.md), `P` is that specification's `period`.

- **Slot**
  A single rate-limit token within an epoch's budget of `R_node` tokens, as defined by the DoS protection mechanism.
  Each outgoing packet, whether cover or non-cover, consumes exactly one slot.

- **`R_base`**
  The minimum per-epoch budget every node is guaranteed, exposed by the DoS protection mechanism for the deployment.
  `R_node ≥ R_base` for every node.

- **Origination Clock**
  A per-node timer whose gaps between firings are sampled independently from an exponential distribution
  with the deployment-wide mean `μ_tick` seconds ([Section 5.1](#51-origination-clock)).
  Each firing of the clock is a **tick**, and a tick that emits nothing is **silent**.
  The number of ticks in one epoch is a Poisson random variable with mean `P / μ_tick`.

- **Loop Supply**
  The loop packets a node has built and holds ready for ticks.

- **Origination Queue**
  The node's first-in, first-out queue of built locally originated messages and SURB replies waiting for a tick.

- **Origination Share** and **Forwarding Share**
  The two parts into which an epoch's `R_node` slots are divided ([Section 3](#3-rate-limit-budget-model)).
  Ticks claim the origination share, and forwarded packets claim the forwarding share.

- **Silent-Epoch Tolerance `ε_silent`**
  An upper bound, chosen by the deployment,
  on the probability that a node's per-epoch tick count exceeds its origination share,
  leaving the ticks beyond the share silent.

## 3. Rate Limit Budget Model

Each mix node receives a budget of `R_node` slots per epoch from the DoS protection mechanism
(_e.g.,_ its registered rate limit in [Mix RLN DoS Protection](./mix-dos-protection-rln.md)),
from which origination and forwarding both draw.
Each originated packet traverses a path of `L` mix nodes ([Mix Protocol Section 8.5.1](./mix.md#851-inputs)).
If every node originates `C` packets per epoch,
each node forwards `C * (L − 1)` on average,
since the exit verifies the proof it receives without generating a new one
([Mix DoS Protection Section 4.2.1](./mix-dos-protection.md#421-details) Step 5):

```text
C + C * (L − 1) ≤ R_node
C ≤ R_node / L
```

`R_node / L` is therefore the most each node can originate when every node originates at the same rate.

The tick mean is a deployment-wide constant ([Section 7](#7-parameters)),
so the origination share is the same for every node and has to fit within `R_base`.
It is `floor(R_base / L)` slots,
with `L` taken as the longest path length the deployment's senders use.
A node's per-epoch tick count can exceed any fixed share,
so a deployment MUST bound how often that happens:

```text
Pr[ Poisson(P / μ_tick) > floor(R_base / L) ] ≤ ε_silent
```

A deployment that finds no useful tick rate within the bound MUST raise `R_base` rather than `ε_silent`.

The forwarding share is the remainder, `R_node − floor(R_base / L)` slots.
Forwarding load is not uniform under random path selection,
so a node drawing more than the average load `C * (L − 1)` can exhaust its share
while the network as a whole is within budget.
Initiating-only nodes add to the forwarding load without running a clock ([Section 6](#6-initiating-only-node-considerations)),
and a deployment accounts for their load through its choice of `R_node` and `R_base`.

This budget model assumes per-hop generated proofs
([Mix DoS Protection Section 4.2](./mix-dos-protection.md#42-per-hop-generated-proofs)),
where forwarding consumes slots from the node's own budget.
Sender-generated proofs ([Mix DoS Protection Section 4.1](./mix-dos-protection.md#41-sender-generated-proofs)) are out of scope.

## 4. Integration with the Mix Protocol

The cover traffic mechanism integrates with the Mix Protocol at four points.
Cover packets are identified by the reserved protocol codec `"/mix/cover/1.0.0"`,
used as the origin protocol codec during Sphinx packet construction
and checked during exit processing to distinguish cover packets from application traffic.

### 4.1 Cover Packet Construction

**[During Sphinx packet construction](./mix.md#85-packet-construction):**
A loop packet follows the construction procedure of a locally originated message,
with the following differences:

- The mix path returns to the originating node.
  A node MUST request it from the path selector under the same constraints as a locally originated message,
  including the path length `L` ([Mix Protocol Section 8.5.1](./mix.md#851-inputs)),
  so that a loop costs the network what a real message costs.
  The request identifies the path as cover,
  under an identifier the path selection specification defines.
- The origin protocol codec MUST be set to the cover traffic codec ([Section 4](#4-integration-with-the-mix-protocol)).
- The application message content SHOULD be filled with cryptographically random bytes.

Cover packets use the Sphinx packet format of [Mix Protocol Section 8](./mix.md#8-sphinx-packet-format) unchanged.
A cover packet on the wire is indistinguishable from a non-cover traffic packet,
ensuring that intermediary nodes and external observers cannot classify packets as cover or non-cover.

A node builds loop packets ahead of their ticks
and keeps its loop supply stocked ([Section 9.1](#91-loop-supply-sizing)),
so that a tick normally does no Sphinx construction.
When a tick takes a loop packet, the node transmits it on that tick
in place of the pre-send delay of [Mix Protocol Section 8.5.2](./mix.md#852-construction-steps) Step 3.f,
since the clock already randomizes when the packet leaves.

### 4.2 Slot Claims

**Procedure:** `ClaimSlot(kind) -> success`, where `kind ∈ { TICK, FORWARD }`

Slot claim operations MUST be atomic.
A node MUST keep count of each kind of claim for the current epoch
and check each claim against the share of its own kind ([Section 3](#3-rate-limit-budget-model)):

1. If the epoch's `TICK` count is below the origination share, a `TICK` claim succeeds and increments that count.
   Otherwise the claim fails and the tick is silent.
2. If the epoch's `FORWARD` count is below the forwarding share, a `FORWARD` claim succeeds and increments that count.
   Otherwise the claim fails and the packet is dropped.

Both shares are fixed for an epoch,
so origination share left unused is never lent to forwarding ([Section 8.2](#82-separate-forwarding-share)).

On a successful claim, the node generates the proof
via `GenerateProof(binding_data)` ([Mix DoS Protection Section 8.2.1](./mix-dos-protection.md#821-proof-generation)),
where `binding_data` is the packet-specific data as defined by the DoS protection mechanism.
The mechanism manages its own state, including the epoch.
[Stake-Weighted Mix RLN DoS Protection](./mix-dos-protection-rln-stake-weighted.md#43-packet-sending-and-verification), for example,
itself selects an unused message index for each proof in an epoch.
If the mechanism generates no proof,
the claim ends with a silent tick or a dropped packet.
However, the count of the claim's kind is not decremented,
since the mechanism may have consumed the slot before failing.

### 4.3 Epoch Boundary

**Procedure:** `ResetEpoch(epoch) -> void`

**Trigger:** The DoS protection mechanism signals a new epoch
via `OnEpochChange` ([Mix DoS Protection Section 8.2.3](./mix-dos-protection.md#823-epoch-change-notification)).
The Mix Protocol MUST call `ResetEpoch` before processing any packets in the new epoch.

`ResetEpoch` sets both claim counts to zero.
The origination clock, the loop supply, and the origination queue are not bound to an epoch and are not reset.
A packet emitted near an epoch's end can reach later hops in a subsequent epoch;
the DoS protection mechanism is responsible for accepting proofs within a configurable epoch window
(_e.g.,_ `max_epoch_gap` in [Mix RLN DoS Protection](./mix-dos-protection-rln.md)).

### 4.4 Cover Packet Reception

**Trigger:** The Mix Protocol completes [exit processing](./mix.md#864-exit-processing) on a received Sphinx packet
and extracts the origin protocol codec.

If the codec matches the cover traffic codec,
the Mix Protocol MUST handle the packet internally without handing off to the Mix Exit Layer,
and SHOULD silently discard it.
[Mix Protocol Section 8.6.4](./mix.md#864-exit-processing) Step 4 performs this check.
Since the exit of a loop is its originator,
no other party sees the cover traffic codec.

## 5. Node Responsibilities

### 5.1 Origination Clock

Every mix node that forwards traffic MUST run the origination clock
and MUST NOT transmit an origination except on one of its ticks.

**Algorithm: Origination Clock**

> The following steps repeat continuously, across epoch boundaries:
>
> 1. Sample a gap `g` from an exponential distribution with mean `μ_tick`,
>    independently of every previous gap and of whether any origination is waiting.
>    Wait `g` seconds for the tick.
> 2. Claim a slot for the tick with `ClaimSlot(TICK)` ([Section 4.2](#42-slot-claims)).
>    If the claim fails, the tick is silent and the clock returns to step 1.
> 3. Choose the tick's packet,
>    skipping any that [Mix Key Rotation Section 5](./mix-key-rotation.md#5-initiating-node-behavior) requires the node to rebuild:
>    - a. Take the first locally originated message or SURB reply in the origination queue that is not skipped
>      ([Section 5.2](#52-locally-originated-messages-and-surb-replies)).
>    - b. If there is none, take a held loop packet.
>      If the loop supply holds none, build one on demand ([Section 4.1](#41-cover-packet-construction)).
>      If the build fails, the tick is silent and the clock returns to step 1.
> 4. Generate the proof for the tick's packet ([Section 4.2](#42-slot-claims)) and attach it.
>    If no proof is generated, the tick is silent and the clock returns to step 1.
>    A loop packet the tick took is discarded,
>    and a message or reply it took fails, since the Mix Protocol provides no retry ([Mix Protocol Section 9.4.2](./mix.md#942-no-built-in-retry-or-acknowledgment)).
> 5. Transmit the packet to its first hop.

The node generates each tick's proof at the tick (step 4),
so that every tick does the same proving work whatever it carries.
A proof generated when its packet is built can go stale while the packet waits.
Refreshing it after an epoch change spends a second slot.
Other changes to mechanism state are not visible to the Mix Protocol ([Mix DoS Protection Section 8.2.1](./mix-dos-protection.md#821-proof-generation)),
so the node cannot refresh a proof they make stale, and the first hop silently discards the packet.
Either would make what a tick spends or delivers depend on how long packets wait,
and so on the node's real traffic.
Rebuilding a packet at the tick would likewise make the tick's work depend on how long it waited,
so step 3 skips such a packet and the node rebuilds it outside the tick.

A node spending its whole budget on ticks and forwarding proves `R_node` times in an epoch.
If that takes longer than the epoch,
the node falls further behind its ticks with every epoch.
A node MUST therefore keep its `R_node` below `P` divided by its mean proving time,
and a deployment MUST keep `R_base` below `P` divided by the mean proving time of the slowest node it admits.
Since these bounds use the mean proving time
and the gaps between ticks are random,
a tick can still fire while an earlier proof is being generated.
A node MUST prove such ticks in the order they fire
and MUST NOT drop or merge them,
so that each tick still carries its own packet.
The packets of such ticks leave late, delayed by the earlier proofs.

### 5.2 Locally Originated Messages and SURB Replies

**[During Sphinx packet construction](./mix.md#85-packet-construction):**
A node builds a locally originated message and a SURB reply ([Mix Protocol Section 8.7.3](./mix.md#873-using-a-surb)) when they are produced
and places the built packets in its origination queue,
so that no tick constructs one.
The node rejects a message or reply whose construction fails.
Ticks then take, prove, and transmit the queued packets in order ([Section 5.1](#51-origination-clock) steps 3 to 5).
A packet rebuilt while it waits keeps its place in the queue.

**Pre-send delay:**
Since the clock is memoryless,
a packet enqueued into an empty queue waits an exponentially distributed time with mean `μ_tick` for its tick,
and behind a backlog also waits for the ticks its predecessors take.
This wait takes the place of the delay of [Mix Protocol Section 8.5.2](./mix.md#852-construction-steps) Step 3.f
and, for replies, of [Mix Protocol Section 8.7.3](./mix.md#873-using-a-surb) Step 3.
The end-to-end delay estimate of [Mix Protocol Section 9.4.2](./mix.md#942-no-built-in-retry-or-acknowledgment) therefore uses this wait
for the pre-send delays of both the request and its reply.
A node's reply timeouts for messages it initiates SHOULD allow for the longer waits behind a backlog.

**Real traffic rate:**
If real originations arrive faster than ticks fire,
the queue and latency grow.
A node that cannot queue a submission or a reply rejects it;
a rejected reply leaves the node that initiated the request to time out.
Applications SHOULD keep their sustained real rate below `1 / μ_tick` packets per second.
A node's real rate also includes the replies it sends as an exit, at most two for each request it serves
([Mix Protocol Section 8.5.1](./mix.md#851-inputs)).

### 5.3 Packet Forwarding

**[During Sphinx packet handling](./mix.md#86-sphinx-packet-handling):**
When the Mix Protocol instance acts as an intermediary and receives a Sphinx packet to forward,
it MUST call `ClaimSlot(FORWARD)` ([Section 4.2](#42-slot-claims)).
On a successful claim, it proceeds with [intermediary processing](./mix.md#863-intermediary-processing),
generating the forwarding proof and applying the mixing delay independently of the origination clock.

## 6. Initiating-Only Node Considerations

Initiating-only nodes SHOULD NOT generate cover traffic,
as a briefly connected node has little sustained emission pattern to protect or contribute,
and its cover would add to the forwarding load of the mix nodes that carry it ([Section 3](#3-rate-limit-budget-model)).
An adversary on the link to the first hop, or a malicious first hop itself,
can observe the volume and timing of such a node's traffic directly,
since no cover or forwarded packets are blended with its originated traffic.

## 7. Parameters

This specification has two parameters,
with the following recommended values:

| Parameter | Recommended | Rationale |
|---|---|---|
| `μ_tick` | 0.48 seconds for the deployment parameters assumed below | Tick mean, chosen so that the mean tick count `P / μ_tick` meets the `ε_silent` bound of [Section 3](#3-rate-limit-budget-model). A longer mean spaces ticks further apart, so a node sends less cover, and proofs are more likely to finish before the next tick ([Section 5.1](#51-origination-clock)). However, it lowers the rate at which a node can originate messages and lengthens the wait for a tick. |
| `ε_silent` | `0.01` | Silent-epoch tolerance. A smaller value leaves fewer epochs that use up their origination share, at the cost of a lower origination rate. |

A deployment MUST use one `μ_tick` for every node,
independent of each node's `R_node` ([Section 8.5](#85-uniformity-of-the-origination-clock)).
The intermediary nodes' mixing delay mean ([Mix Protocol Section 6.2](./mix.md#62-delay-strategy)) is a separate deployment-wide constant
and need not equal `μ_tick`.

The recommended `μ_tick` assumes the following deployment parameters,
which this specification does not set:

| Parameter | Assumed | Rationale |
|---|---|---|
| `P` | 10 seconds | The epoch duration. A shorter epoch shortens a run of silent ticks, at the cost of a larger fraction of the share held as margin. |
| `R_base` | 100 packets | The minimum per-epoch budget every node is guaranteed, which sets the origination share `floor(R_base / L)` ([Section 3](#3-rate-limit-budget-model)). |
| `L` | 3 | The mix path length, the shortest the Mix Protocol permits, assumed for every sender, so it is also the longest in use. |

With these values the origination share is `floor(100 / 3) = 33` slots.
The largest whole-number mean tick count `P / μ_tick` satisfying the bound is 21,
since `Pr[Poisson(21) > 33] = 0.006` while `Pr[Poisson(22) > 33] = 0.011`,
leaving 12 of the 33 slots as margin for the clock's own variance.
`μ_tick` is therefore `10 / 21`, about 0.48 seconds.
A node then originates `1 / μ_tick`, about 2.1 packets per second.
For a node whose `R_node` is also 100,
the forwarding share is `R_node − floor(R_base / L) = 100 − 33 = 67` slots,
against an average forwarding load of `(P / μ_tick) × (L − 1) = 21 × 2 = 42` packets ([Section 3](#3-rate-limit-budget-model)).
Such a node proves its ticks and its forwards together, `(P / μ_tick) × L = 21 × 3 = 63` times in a typical epoch,
and at most `R_node = 100` times,
so the bounds of [Section 5.1](#51-origination-clock) hold if every node's mean proving time is below `P / R_node = 10 / 100` seconds, or 100 ms.
A deployment with a different `P`, `R_base`, or `L` recomputes `μ_tick` from the same bound.

## 8. Security and Privacy Considerations

### 8.1 Emission Unobservability

Since every gap is independent of the node's traffic
and a tick takes a loop packet when nothing real is waiting,
the node's originations follow its ticks, a Poisson process of rate `1 / μ_tick`,
whether the node is idle, at capacity, or in between,
even against an observer who tells originations from forwarded packets perfectly.
A tick silenced by a failed claim or proof ([Section 5.1](#51-origination-clock) steps 2 and 4)
sends no packet, but this reveals nothing about the node's traffic,
since neither depends on what the tick carries.

Under the bounds of [Section 5.1](#51-origination-clock),
the delay between a tick and its emission does not depend on what the tick carries,
since every tick generates one proof and normally carries a packet built in advance.
Two cases make this delay depend on the node's traffic.
A tick that finds the loop supply empty is delayed by an on-demand build,
or silenced if the build fails,
and the supply drains fastest when the node is idle,
so that delay and silence correlate with the absence of real traffic.
A burst of submissions can also delay the ticks that follow it,
since construction shares a processor with proving,
and so correlates with the presence of real traffic.
The rules of [Section 9.1](#91-loop-supply-sizing) make both rare,
and the clock does not eliminate either.

### 8.2 Separate Forwarding Share

Without a separate forwarding share ([Section 4.2](#42-slot-claims)),
an adversary routing enough traffic through a node could consume its whole budget
and silence its real and cover traffic together.
With it, such a flood leaves the node's origination share intact,
though the packets the node drops beyond its forwarding share include those of honest senders.

### 8.3 Inbound Observability

Where each message is answered by exactly one reply,
each origination is matched by one terminal arrival, a packet whose path ends at the node.
A loop is matched by its own return, a message by its reply,
and a reply the node sends as an exit by the request it answers.
A node's terminal arrivals therefore occur at the rate of its originations whatever share of its ticks carried real messages.
This defeats two observers that would otherwise learn its send rate.
One counts packets in and out on the node's link over several epochs, where forwarded packets cancel.
The other is a mix node that forwards loops to their originator,
which samples the originator's terminal arrivals among its ordinary forwards to that node,
since Sphinx does not tell it whether the originator is the end of the path.

What stays visible to both observers is any origination or arrival left unmatched:

- a message sent with no reply expected, which brings nothing back;
- a message carrying two SURBs ([Mix Protocol Section 8.5.1](./mix.md#851-inputs)) that are both answered,
  which brings back one packet more than its tick;
- a reply lost in transit, which leaves its tick unanswered;
- a message the node receives as an exit carrying two SURBs that it answers, which takes two ticks for one arrival;
- a message the node receives as an exit and does not answer, which arrives with no tick.

For a node whose traffic is one-directional, every message it originates is unanswered,
so both observers recover its send rate in full,
one from a single link and the other from a fraction of the mix nodes,
even though no packet is distinguishable from any other.

### 8.4 An Unenforced Origination Cap

Nothing verifies another node's clock.
A node that originates faster than its tick mean allows, up to its whole budget `R_node`,
can spread the excess across all first hops,
so no single neighbor detects it.
Its excess shows only as forwarding drops at the nodes it routes through,
which cannot be told apart from the drops of a node drawing more than the average forwarding load ([Section 3](#3-rate-limit-budget-model)).
The clock therefore protects the anonymity of nodes that follow it
and does not bound what a node that ignores it can impose on the network.

### 8.5 Uniformity of the Origination Clock

A node running a faster or slower clock,
or forwarding without emitting cover,
is identifiable by its origination rate alone,
and its anonymity set shrinks to the nodes sharing its rate.
Under a stake-weighted budget ([Stake-Weighted Mix RLN DoS Protection](./mix-dos-protection-rln-stake-weighted.md)),
a larger `R_node` gives a larger forwarding share and the same origination rate,
so the budget a node holds does not show in what it emits.

## 9. Operational Considerations

### 9.1 Loop Supply Sizing

A node SHOULD keep at least the mean tick count `P / μ_tick` of loop packets in the supply,
with margin for the tick count's variance,
so that a tick rarely falls back to the on-demand build of [Section 5.1](#51-origination-clock) step 3.b.
A node SHOULD let a tick's proving run between successive builds of loop packets, locally originated messages, and replies,
so that construction does not hold up a tick's proof ([Section 8.1](#81-emission-unobservability)).

### 9.2 Runtime Counters and Logging

A node SHOULD maintain runtime counters for available slots, silent ticks, loop returns,
the origination queue depth, and the loop supply size.
A node MUST NOT export, via metrics endpoints, structured logs, or any monitoring interface,
the count of real originations or anything from which it can be derived together with the deployment's tick rate.
This includes loop emissions, loop returns, the origination queue depth, the loop supply size, SURB counts,
counts of requests received as an exit, per-tick logs that tell loops from real messages, and loop-build failures.
A node MAY export available slots and silent ticks, whether from share exhaustion or missing proofs,
which reveal nothing about its real originations.

When a forwarded packet is dropped due to forwarding-share exhaustion,
a node SHOULD log a warning,
since persistent exhaustion can indicate that `R_node` is too low
or that the node is under a traffic flooding attack.

## 10. Future Work

- **Adaptive and per-class tick means**:
  `μ_tick` could adapt to network size and path length,
  changing for all nodes together and never per node ([Section 8.5](#85-uniformity-of-the-origination-clock)).
  Separately, deployment-wide rate classes, each with its own `μ_tick` and share,
  could let higher-budget nodes originate faster,
  making each class, observable from its rate, the anonymity set of its members.
- **Inbound cover**:
  For the unmatched traffic that stays visible ([Section 8.3](#83-inbound-observability)),
  a future enhancement could define a constant request rate per node with dummy replies to unused SURBs,
  or a trusted first hop delivering inbound traffic at a constant rate.
- **Drop cover**:
  Idle ticks could carry drops,
  cover packets whose final hop, a mix node other than the originator, discards them instead of returning them,
  as in [Loopix](https://www.usenix.org/conference/usenixsecurity17/technical-sessions/presentation/piotrowska).
  Drops would close the inbound channel for one-directional traffic,
  at the cost of exit proofs ([Mix Protocol Section 6.3](./mix.md#63-exit-abuse-prevention)) for packets nobody reads,
  drops classifiable by a passive observer at a non-destination exit,
  a reopened inbound channel for answered traffic,
  and a companion change to [Mix Protocol Section 6.4](./mix.md#64-cover-traffic), which limits cover to loops.
- **Enforced origination quota**:
  A future revision of the DoS protection specification could add an origination proof,
  carried inside the Sphinx payload, verified at the exit and drawn from a per-node quota,
  bounding origination cryptographically and independently of the forwarding budget
  ([Section 8.4](#84-an-unenforced-origination-cap)).
- **Path health monitoring**:
  Exposing loop returns to the path selector would let it detect failed paths,
  though a node whose real traffic fills every tick sends no loops.
- **Cover for initiating-only nodes**:
  An initiating-only node could run the origination clock for as long as it is connected, with the deployment `μ_tick`,
  hiding the timing and volume of its messages during that time,
  at the cost of more forwarding load on the mix nodes that carry its loops ([Section 3](#3-rate-limit-budget-model)).

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

## References

### Normative

- [libp2p Mix Protocol](./mix.md)
- [Mix DoS Protection](./mix-dos-protection.md)
- [Mix RLN DoS Protection](./mix-dos-protection-rln.md)
- [Stake-Weighted Mix RLN DoS Protection](./mix-dos-protection-rln-stake-weighted.md)
- [Mix Key Rotation](./mix-key-rotation.md)
- [RFC 2119](https://datatracker.ietf.org/doc/html/rfc2119)

### Informative

- [Mix Path Selection (in progress)](https://github.com/logos-co/logos-lips/pull/445)
- [Loopix: Providing Anonymity in a Message Passing System](https://www.usenix.org/conference/usenixsecurity17/technical-sessions/presentation/piotrowska)
