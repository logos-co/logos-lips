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
An observer who also counts packets on the node's incoming link can still learn how many of its messages go unanswered.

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
and specifically with [Mix RLN DoS Protection](./mix-dos-protection-rln.md).
It removes that weakness for the packets a node originates.
A node emits one packet on every tick of a clock whose gaps are exponentially distributed and independent of its traffic,
emitting a message of its own when one is queued and a loop packet when none is,
so its originations have the same rate and distribution whatever the node is doing ([Section 8.1](#81-emission-unobservability)).
The SURB replies it sends as an exit do not wait for a tick
and are treated like forwarded packets ([Section 5.4](#54-surb-replies)).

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
  namely a locally originated message or a cover packet.
  Forwarded packets and the SURB replies a node sends as an exit are not originations.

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
  The node's first-in, first-out queue of built locally originated messages waiting for a tick.

- **Origination Share** and **Forwarding Share**
  The two parts into which an epoch's `R_node` slots are divided ([Section 3](#3-rate-limit-budget-model)).
  Ticks claim the origination share, while forwarded packets and SURB replies claim the forwarding share.

- **Silent-Epoch Tolerance `ε_silent`**
  An upper bound, chosen by the deployment,
  on the probability that a node's per-epoch tick count exceeds its origination share,
  leaving the ticks beyond the share silent.

## 3. Rate Limit Budget Model

Each mix node receives a budget of `R_node` slots per epoch from the DoS protection mechanism
(_e.g.,_ its registered rate limit in [Mix RLN DoS Protection](./mix-dos-protection-rln.md)),
from which originations, forwarded packets, and SURB replies all draw.
Each originated packet traverses a path of `L` mix nodes ([Mix Protocol Section 8.5.1](./mix.md#851-inputs)).
If every node originates `C` packets per epoch,
each node forwards `C × (L − 1)` on average,
since the exit verifies the proof it receives without generating a new one
([Mix DoS Protection Section 4.2.1](./mix-dos-protection.md#421-details) Step 5):

```text
C + C × (L − 1) ≤ R_node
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
A node can exhaust its forwarding share for two reasons.
First, the path selector does not guarantee an even load in every epoch,
so a node can receive more packets to forward than its share allows.
Second, the average forwarding load `C × (L − 1) = (P / μ_tick) × (L − 1)` counts only packets sent on ticks.
Messages from initiating-only nodes ([Section 6](#6-initiating-only-node-considerations))
and SURB replies ([Section 5.4](#54-surb-replies)) also draw on the forwarding share.
A deployment SHOULD therefore choose `R_base` and `μ_tick`
so that the average forwarding load stays well below the forwarding share.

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
A cover packet on the wire is indistinguishable from a non-cover packet,
ensuring that intermediary nodes and external observers cannot classify packets as cover or non-cover.

A node builds loop packets ahead of their ticks
and keeps its loop supply stocked ([Section 9.1](#91-tick-delays)),
so that a tick normally builds nothing.
When a tick takes a loop packet, the node transmits it on that tick
in place of the pre-send delay of [Mix Protocol Section 8.5.2](./mix.md#852-construction-steps) Step 3.f,
since the clock already randomizes when the packet leaves.

### 4.2 Slot Claims

**Procedure:** `ClaimSlot(kind) -> success`, where `kind ∈ { TICK, FORWARD }`

A `TICK` claim is made for each tick,
and a `FORWARD` claim for each forwarded packet and each SURB reply the node sends as an exit.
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
In [Stake-Weighted Mix RLN DoS Protection Section 4.3](./mix-dos-protection-rln-stake-weighted.md#43-packet-sending-and-verification), for example,
the mechanism itself selects an unused message index for each proof in an epoch.
If the mechanism generates no proof,
the claim ends with a silent tick or a dropped packet.
However, the count of the claim's kind is not decremented,
since the mechanism might have consumed the slot before failing.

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
>    - a. Take the first locally originated message in the origination queue that is not skipped
>      ([Section 5.2](#52-locally-originated-messages)).
>    - b. If there is none, take a held loop packet.
>      If the loop supply holds none, build one on demand ([Section 4.1](#41-cover-packet-construction)).
>      If the build fails, the tick is silent and the clock returns to step 1.
> 4. Generate the proof for the tick's packet ([Section 4.2](#42-slot-claims)) and attach it.
>    If no proof is generated, the tick is silent and the clock returns to step 1.
>    A loop packet the tick took is discarded,
>    and a message it took fails,
>    since the Mix Protocol provides no retry ([Mix Protocol Section 9.4.2](./mix.md#942-no-built-in-retry-or-acknowledgment)).
> 5. Transmit the packet to its first hop.

The node generates each tick's proof at the tick (step 4),
so that every tick does the same proving work whatever it carries.
A proof generated when its packet is built can go stale while the packet waits.
Refreshing it after an epoch change spends a second slot.
Other changes to mechanism state are not visible to the Mix Protocol ([Mix DoS Protection Section 8.2.1](./mix-dos-protection.md#821-proof-generation)),
so the node cannot refresh the proof,
and the first hop silently discards the packet.
Either case would make what a tick spends or delivers depend on how long packets wait,
and so on the node's real traffic.
Rebuilding a packet at the tick would likewise make the tick's work depend on how long it waited,
so step 3 skips such a packet and the node rebuilds it outside the tick.

A node spending its whole budget proves `R_node` times in an epoch.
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

### 5.2 Locally Originated Messages

**[During Sphinx packet construction](./mix.md#85-packet-construction):**
A node builds a locally originated message when it is produced
and places the built packet in its origination queue,
so that no tick builds one.
The node rejects a message that fails to build.
Ticks then take, prove, and transmit the queued packets in order ([Section 5.1](#51-origination-clock) steps 3 to 5).
A packet rebuilt while it waits keeps its place in the queue.

**Pre-send delay:**
Since the clock is memoryless,
a packet enqueued into an empty queue waits an exponentially distributed time with mean `μ_tick` for its tick,
and behind a backlog also waits for the ticks its predecessors take.
This wait takes the place of the delay of [Mix Protocol Section 8.5.2](./mix.md#852-construction-steps) Step 3.f.
The end-to-end delay estimate of [Mix Protocol Section 9.4.2](./mix.md#942-no-built-in-retry-or-acknowledgment) therefore uses this wait
for the pre-send delay of the request.

**Message rate:**
If locally originated messages arrive faster than ticks fire,
the queue and latency grow.
A node that cannot queue a message rejects it.
Applications SHOULD keep their sustained message rate below `1 / μ_tick` packets per second.

### 5.3 Packet Forwarding

**[During Sphinx packet handling](./mix.md#86-sphinx-packet-handling):**
When the Mix Protocol instance acts as an intermediary and receives a Sphinx packet to forward,
it MUST call `ClaimSlot(FORWARD)` ([Section 4.2](#42-slot-claims)).
On a successful claim, it proceeds with [intermediary processing](./mix.md#863-intermediary-processing),
generating the forwarding proof and applying the mixing delay independently of the origination clock.

### 5.4 SURB Replies

**[When using a SURB](./mix.md#873-using-a-surb):**
When a node has a SURB reply to send as an exit,
it MUST call `ClaimSlot(FORWARD)` ([Section 4.2](#42-slot-claims)) before building the reply.
On a successful claim, it builds the reply, generates its proof,
and applies the pre-send delay of [Mix Protocol Section 8.7.3](./mix.md#873-using-a-surb) Step 3,
independently of the origination clock.
Otherwise, the reply is dropped.
A request can carry up to two SURBs ([Mix Protocol Section 8.5.1](./mix.md#851-inputs)),
and each reply claims its own slot.
Since replies use the forwarding share and do not wait for ticks,
a node with a larger `R_node` can send more of them.

## 6. Initiating-Only Node Considerations

Initiating-only nodes SHOULD NOT generate cover traffic,
as a briefly connected node has little sustained emission pattern to protect,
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
independent of each node's `R_node` ([Section 8.6](#86-identification-by-origination-rate)).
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
The remaining 25 slots cover peaks in this load, SURB replies, and the messages of initiating-only nodes.
Without those replies and messages, such a node generates `(P / μ_tick) × L = 21 × 3 = 63` proofs in a typical epoch,
for its ticks and its forwards together.
In any epoch, it generates at most `R_node = 100` proofs,
so the bounds of [Section 5.1](#51-origination-clock) hold if every node's mean proving time is below `P / R_node = 10 / 100` seconds, or 100 ms.
A deployment with a different `P`, `R_base`, or `L` recomputes `μ_tick` from the same bound.

## 8. Security and Privacy Considerations

### 8.1 Emission Unobservability

Since every gap is independent of the node's traffic
and a tick takes a loop packet when nothing real is waiting,
the node's originations follow its ticks, a Poisson process of rate `1 / μ_tick`,
whether the node is idle, at capacity, or in between,
even against an observer who tells originations from forwarded packets and SURB replies perfectly.
A tick silenced by a failed claim or proof ([Section 5.1](#51-origination-clock) steps 2 and 4)
sends no packet, but this reveals nothing about the node's traffic,
since neither depends on what the tick carries.

Once a tick fires, the delay to its emission does not depend on what it carries,
since every tick generates one proof and normally carries a packet built in advance.
This holds only while a tick neither builds a packet nor has its proof held up by another build.
A tick builds a loop on demand when the origination queue has no packet for it and the loop supply is empty,
which happens mostly when the node is idle.
The build delays the tick, and a failed build silences it.
A tick's proof is held up when the node is building a burst of locally originated messages or SURB replies,
which happens only when the node is busy.
The rules of [Section 9.1](#91-tick-delays) make on-demand builds rare and keep a held-up proof's wait short.

### 8.2 Separate Forwarding Share

Without a separate forwarding share ([Section 4.2](#42-slot-claims)),
an adversary routing enough traffic through a node could consume its whole budget
and silence its real and cover traffic together.
With it, such a flood leaves the node's origination share intact,
though the packets the node drops beyond its forwarding share include its own SURB replies and the packets of honest senders.

### 8.3 Inbound Observability

Where each message is answered by exactly one reply,
every origination of a node is matched by a packet that ends at the node.
A loop is matched by its return, and a message by its reply.
Every forwarded packet also enters and leaves the node once,
and every message the node receives as an exit is matched by the reply it sends.
An observer that compares the number of packets entering and leaving a node over several epochs,
on the node's link or as a set of colluding mix nodes,
therefore learns only the number of packets left unmatched,
such as messages sent with no reply or second replies to the same message.
For a node whose traffic is one-directional,
this reveals its message rate in full.

### 8.4 Reply Volume

SURB replies do not wait for ticks ([Section 5.4](#54-surb-replies)),
so they add to the packets a node emits instead of taking the place of loops.
Where the path selector spreads the forwarding load evenly across nodes over many epochs,
the other packets a node emits average the same at every node,
since every clock has the same rate ([Section 8.6](#86-identification-by-origination-rate)).
An observer that compares the packets nodes emit over that time
can therefore estimate which of them send more replies, and roughly how many more.
This comparison does not show which packets are replies,
since a reply has the same format as a forwarded packet,
and it reveals nothing about a node's own messages, which leave only on ticks.

### 8.5 Undetectable Excess Originations

Nothing verifies that a node follows its origination clock.
The DoS protection mechanism limits only a node's whole budget `R_node`,
so a node that ignores the clock can originate up to `R_node` packets in an epoch.
No other node detects this,
since a next hop cannot tell a packet the node originated from one it forwards.
The excess raises the forwarding load of the nodes on its paths,
which then drop more packets beyond their forwarding shares,
and these drops look the same as those of an ordinary peak in load ([Section 3](#3-rate-limit-budget-model)).
The clock therefore protects the anonymity of the nodes that follow it,
but does not limit the load a node that ignores it puts on the network.

### 8.6 Identification by Origination Rate

Every node uses the same tick mean and the same origination share, whatever its budget `R_node`,
since a larger budget only enlarges the forwarding share.
Every node that follows its clock therefore originates at the same rate.
A node whose origination rate differs is identifiable by that rate alone,
and its anonymity set shrinks to the nodes sharing its rate.
A node running a faster or slower clock, or forwarding without emitting cover, is identifiable in this way.

## 9. Operational Considerations

### 9.1 Tick Delays

Building packets can delay a tick in two ways,
each correlated with the node's traffic ([Section 8.1](#81-emission-unobservability)).
A tick builds a loop on demand when the loop supply is empty ([Section 5.1](#51-origination-clock) step 3.b).
A node SHOULD therefore keep its loop supply
between the mean tick count `P / μ_tick` and the origination share `floor(R_base / L)` packets,
since an epoch's ticks often exceed the mean but never claim more than the share.
A tick's proof also waits while the node builds other packets.
A node SHOULD therefore let a tick's proving run
between successive builds of loop packets, locally originated messages, and replies.

### 9.2 Monitoring

A node MUST NOT export, through metrics, logs, or any other monitoring interface,
any value from which the number of its locally originated messages or SURB replies can be derived,
such as its loop returns, its origination queue depth, the requests it receives as an exit,
or the packets it forwards or receives to forward.
Forwarded packets and replies claim the same share,
so subtracting the forwarded packets from the forwarding slots claimed gives the number of replies.
A node MAY export its available slots, its ticks silenced by a failed claim or proof ([Section 8.1](#81-emission-unobservability)),
and the forwarded packets it drops beyond its forwarding share,
since none of them reveals how many messages the node originates or how many replies it sends.

## 10. Future Work

- **Inbound cover**:
  The unmatched traffic that stays visible ([Section 8.3](#83-inbound-observability)) could be hidden in two ways.
  Every message could carry a SURB that the exit always answers, with a dummy reply when the destination sends none,
  so that every message is matched by one reply, at the cost of one reply per message.
  Alternatively, a node could also send drop cover packets, which are discarded at their final hop,
  as in [Loopix](https://www.usenix.org/conference/usenixsecurity17/technical-sessions/presentation/piotrowska).
- **Path health monitoring**:
  Passing loop returns to a node's path selector would let the node detect failed paths.
- **Cover for initiating-only nodes**:
  An initiating-only node could run the origination clock with the deployment `μ_tick` while it is online,
  hiding when it sends messages and how many,
  though not when it is online or for how long.
  Its loops would add to the forwarding load of the mix nodes that carry them ([Section 3](#3-rate-limit-budget-model)).

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

## References

### Normative

- [libp2p Mix Protocol](./mix.md)
- [Mix DoS Protection](./mix-dos-protection.md)
- [Mix RLN DoS Protection](./mix-dos-protection-rln.md)
- [Mix Key Rotation](./mix-key-rotation.md)
- [RFC 2119](https://datatracker.ietf.org/doc/html/rfc2119)

### Informative

- [Stake-Weighted Mix RLN DoS Protection](./mix-dos-protection-rln-stake-weighted.md)
- [Mix Path Selection (in progress)](https://github.com/logos-co/logos-lips/pull/445)
- [The Loopix Anonymity System](https://www.usenix.org/conference/usenixsecurity17/technical-sessions/presentation/piotrowska)
