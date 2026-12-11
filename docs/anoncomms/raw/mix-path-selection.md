# MIX-PATH-SELECTION

| Field | Value |
| --- | --- |
| Name | Mix Path Selection |
| Slug | 246 |
| Status | raw |
| Category | Standards Track |
| Editor | Mohammed Alghazwi <mohalghazwi@logos.co> |
| Contributors | Balázs Kőműves <balazs@logos.co> |

## Abstract

This specification defines a generic/pluggable component for selecting a Mix path and lists two ways for an initiator to select a path through the [Mix protocol](mix.md). The default random selector samples fresh relays for each packet. The session selector draws relays for some positions from candidate sets (possibly trusted) retained across related packets, such as the requests and replies in an anonymous download/upload. Retaining those sets limits how many different peers a session uses at those positions. 

The document is organized as follows. [Section 1](#1-path-selector) defines what a path selector does and the interface Mix uses to request a path. [Section 2](#2-how-mix-uses-the-selector) describes how Mix uses that interface for forward packets, SURBs, and cover traffic. [Section 3](#3-validation) lists the checks applied to every request and every returned path. [Section 4](#4-random-path-selection-random) and [Section 5](#5-session-based-path-selection-session) specify the two selectors, `RANDOM` and `SESSION`: how each is created, how it selects a path, its de-anonymization probability, and implementation suggestions. [Section 6](#6-security-considerations) covers security considerations and [Section 7](#7-future-work) future work.

## Definitions

- **Session.** A group of packets the initiating application treats as related. A download, including retries and replies, can be one session even if it spans several transport connections. The application determines when the session starts and ends.
- **Candidate set.** A set of peer identities assigned to one relay/hop position relative to the initiator. The identities stay fixed for the session. Each packet/path selection request draws a relay from the set. Example:

  ```text
  Hop:            Hop 1       Hop 2       Hop 3
  Candidate set:  (A1,A2,A3)  (B1,B2,B3)  (C1,C2,C3)
  ```

- **Endpoint.** A node that Mix places at the final hop of a path, with its identity and routing information supplied in the path request: the destination when it acts as the exit, or the initiator itself on a SURB or cover path. The selector does not choose it.
- **Global passive adversary (GPA).** An observer that can see network traffic globally.
- **Mix node adversary (MNA).** An adversary that controls a fraction $`\beta`$ of eligible Mix nodes.
- **De-anonymization likelihood metric (DLM).** P-DLM measures the probability that all sampled relays in one path are adversarial. S-DLM measures the probability that this occurs for at least one packet in a session. These metrics model relay compromise and do not quantify correlation by a GPA.

## 1. Path selector

Path selection is an optional pluggable component, with random selection as the default. The Mix protocol requests a path from a `PathSelector` and passes the selected nodes to Sphinx construction. Different selectors can be chosen based on the anonymity and communication requirements and assumptions about the mixnet.

The selector type and selector state are local to the initiating node and are not encoded in Sphinx packets. A selector specifies a path length from three to five Mix hops. The default is three. Each sampled hop uses current routing information from the initiator’s pool.

### 1.1 Interface

The interface can be represented as follows:

```text
PathPurpose = Forward | Surb | Cover

PathRequest {
    purpose: PathPurpose
    endpoint: Option<MixPubInfo>       // fixed final hop, if any
    excluded: Set<NodeId>              // never used as a relay on this path
}

MixPath = seq[MixPubInfo]              // in packet traversal order

selectPath(selector: PathSelector, request: PathRequest) -> Result<MixPath, Error>
```

The above interface gives an overview of the selector interface which Mix uses. Mix builds a `PathRequest` for each packet, from the packet's purpose and endpoint, excluding the nodes in the `excluded` set. The request applies to that packet only and never changes selector state.

The selector owns the path length `L`. If the request has an endpoint, it is the hop at index `L - 1` and the selector fills the other `L - 1` positions. Otherwise the selector fills all `L`. The request cannot fix any other hop: choosing the structure of each hop is done only through the selector's configuration.

An implementation MAY add further exclusions to a request from its own local state, for example to keep a peer it cannot currently reach out of the first hop. A selector MUST honour every exclusion in the request it is given.

Given a request, a selector returns a path in packet traversal order or reports failure. See [Section 3](#3-validation) for the conditions every selector must enforce.

### 1.2 Selectors defined in this document

| Selector | State across requests | Typical use |
| --- | --- | --- |
| `RANDOM` (default) | Samples a fresh path for each request | Unrelated messages |
| `SESSION` | Retains the same candidate sets for one logical session | Related requests and replies in sessions |

Both selectors resolve sampled peers against current local pool records when building a path.

### 1.3 Implementation suggestions

The following examples illustrate the Nim implementation. Other implementations may expose a different API.

The base selector holds a reference to the shared Mix node pool:

```nim
type PathSelector* = ref object of RootObj
    nodePool*: MixNodePool
```

Selectors own their configuration, cryptographic random generator, and any strategy state. They read current metadata from the shared pool when selecting a path; they do not copy or prune the pool.

Each selector implements a read-only `pathLength` getter and a `samplePath` method. The selector owns its length, which is fixed at construction and must be between `MinPathLength = 3` and `MaxPathLength = 5`. `DefaultPathLength` is 3.

The public `selectPath` entry point validates the selector, pool, and request, calls the selector’s `samplePath` method, then validates the returned path.

The request in the Nim implementation carries one implementation-specific exclusion, `excludedFirstHop`: 

```
PathRequest {
    purpose: PathPurpose
    endpoint: Option<MixNodeRecord>    // fixed final hop, if any
    excluded: Set<NodeId>              // never used as a relay on this path
    excludedFirstHop: Set<NodeId>      // not used as the first hop
}
```

This exclusion is for peers the node recently failed to dial as the first hop of forward and cover paths. Only the first hop is filtered, since it is the one relay the initiator dials itself.

## 2. How Mix uses the selector

### 2.1 Path requests

Let `L = selector.pathLength`. Mix fills in the request from the kind of packet it is building:

| Packet | `endpoint` | `excluded` |
| --- | --- | --- |
| Forward, destination is the exit | destination | initiator |
| Forward, destination is not the exit | none | initiator, destination |
| SURB | initiator | forward destination, forward exit |
| Cover | initiator | none |

With an endpoint, the selector fills `L - 1` positions. For a forward packet whose destination is beyond the exit, the selector chooses all `L` Mix hops, and the final hop forwards to the destination outside the path. On a SURB, the forward exit and destination can be the same identity. A cover path loops back to the initiator as specified in the [mix cover traffic specification](mix-cover-traffic.md).

Cover paths are requested from a selector like any other path. A node MAY use a different selector for its cover packets than for its messages.


### 2.2 Validation

The completed path returned from the selector MUST satisfy all of the following:

1. It contains exactly `selector.pathLength` nodes.
2. No node identity appears more than once.
3. If the request has an endpoint, it is the final hop, with the supplied routing information.
4. Every sampled node is currently resolvable from the Mix pool and has usable addressing and key material.
5. No sampled node is excluded by the request.

Note that usable pool information does not establish that a node is online or trusted. The selector MUST return an error if the request is invalid or it cannot produce a valid path.

## 3. Random Path Selection (`RANDOM`)

The random selector samples a fresh path for every request. It keeps no state between requests and is the default.

### 3.1 Creating the selector

When creating the selector, the initiator MUST be able to specify the total path length and optionally supply trusted peer identities as an allowlist. The length includes the endpoint of a request, if it has one.

The allowlist restricts which identities can be drawn, and applies to every open position on every path. If omitted, the selector draws from the general pool. Each selected relay still needs a usable routing record in the local pool.

### 3.2 Selecting a path

For each path request, the random selector uses the distinct IDs in its configured allowlist, or the current pool identities if no allowlist was provided.

1. Place the endpoint, if the request has one, and reserve its identity.
2. For each open position, draw uniformly from the remaining identities in the sampling source that have a usable pool record and are allowed at that position.
3. Return the completed path, or an error if a path position cannot be filled.

Each new request starts with a fresh draw from the configured source (trusted peers or general mix pool).

### 3.3 De-anonymization probability

For an adversary controlling a fraction $`\beta`$ of the eligible sampling source (the supplied list or the general pool), the approximate probability that every sampled relay on one path is adversarial is

$$
\texttt{P-DLM} \approx \beta^R
$$

Here $`R`$ is the number of sampled relays, $`L`$ is the path length, and $`F`$ is 1 if the request has an endpoint and 0 otherwise, so $`R=L-F`$. For a forward path to a destination beyond the exit, all $`L`$ hops are sampled. When the destination is the fixed exit, $`R=L-1`$. The approximation assumes uniform sampling from a large, stable eligible source. For $`N`$ independent requests of the same kind, the corresponding session probability is

$$
\texttt{S-DLM}(N) \approx 1-(1-\beta^R)^N.
$$

### 3.4 Implementation suggestions
A simple API for the random selector can be as follows:

```text
RandomPathSelector.new(pool, rng, pathLength = 3)
RandomPathSelector.new(pool, rng, pathLength = 3, sampleFrom = trustedIds)
```

Here `sampleFrom` supplies the allowlist described in [Section 4.1](#41-creating-the-selector). Mix uses a three-hop random selector when the caller supplies none.

## 4. Session-Based Path Selection (`SESSION`)

The session selector is intended for applications that generate many related Mix packets during a short period of time.

Examples include:

- anonymous downloads
- anonymous uploads
- large request/response exchanges implemented using the Mix transport layer.

The initiator creates it before selecting the first forward path or building the first single-use reply block (SURB). It reuses that instance for subsequent sends, retries, control packets, and fresh SURBs in the session. The initiator discards the selector when the application ends the session and creates a separate instance for each independent session.

The initiator configures relay positions in order from its end of the path. Any of these positions can use a retained candidate set or a fresh draw from the pool. The selector samples a path for each packet. For example, when the destination is the exit, STANDARD uses four Mix hops. It draws one relay from `S1`, one from `S2`, and one from the general pool before reaching the fixed destination. This is the candidate-set strategy studied for [anonymous downloads](https://forum.research.logos.co/t/mix-path-selection/721).

### 4.1 Creating the selector

When creating the selector, the initiator MUST be able to specify the total path length and optionally supply trusted peer identities as an allowlist. The length includes the endpoint of a request, if it has one. The selector draws its retained candidate sets from the allowlist at session creation. Each selected relay still needs a usable routing record in the local pool.

The selector MUST also let the initiator configure individual relay positions, ordered from the initiator outward. At each configured position, the initiator MUST be able to choose any of the following behaviors and optionally exclude specific peer identities for the entire session.

| Choice for one session position | How the relay is chosen |
| --- | --- |
| Draw a fresh relay (`randomHop()`) | For each path, draw an eligible relay from the general pool. |
| Sample a retained set (`sampledHop(count)`) | At session creation, draw the requested number of distinct eligible identities from the general pool or a position-specific allowlist. For each path, choose an eligible member of that set. |
| Supply the exact candidate set (`explicitHop(ids)`) | Retain the identities supplied for that position. For each path, choose an eligible member of that set. |

Per-position exclusions apply in addition to the exclusions on each path request. If an allowlist or retained set has no eligible member for a required draw, the selector MUST report failure.

The session profiles use the following parameters. A custom session can configure each relay position individually.

| Parameter | Meaning | Valid range |
| --- | --- | --- |
| `pathLength` ($`L`$) | Number of Mix hops, including the endpoint of a request, if any | 3 to 5 |
| `hopCount` ($`L_f`$) | Number of retained candidate sets | 1 to $`L-1`$ |
| `candidatesPerHop` ($`K`$) | Identities in each candidate set | At least 1 |

At session creation, the initiator describes between one and $`L-1`$ relay positions in order, leaving room for a request's endpoint. At least one position must have a retained candidate set.

The selector first reserves the identities in all directly supplied sets. It rejects empty sets, duplicate identities within or across these sets, and candidates excluded at their own position. It then fills sampled sets in configuration order. It draws uniformly from usable identities in the specified source, skips reserved identities and exclusions for this position, and reserves each draw so all retained sets are disjoint. Each sampled set must request at least one identity. If a draw cannot fill the set, initialization returns an error.

The selector stores peer identities and per-position exclusions for the session. A profile assigns a retained set of size $`K`$ to each of its first $`L_f`$ positions. Any open positions beyond the configured ones draw from the general pool on each path.

### 4.2 Selecting a path

The session selector constructs each forward, SURB, or cover path in the following order.

1. Place the endpoint, if any, at the final hop and reserve its identity for this path.
2. The selector MUST map configured relay positions, including fresh pool draws, onto open positions in traversal order for a forward or cover path and in reverse traversal order for a SURB, so that the first configured position is always the relay next to the initiator.
3. Fill positions with candidate sets first. For each, draw one eligible identity from its own set and reserve it for this path.
4. Fill the remaining $`L-F-L_f`$ open positions from the current pool, reserving each choice. These include both configured fresh draws and positions beyond the descriptions.
5. Return the completed path in packet traversal order.

For each draw, the initiator resolves the candidate's identity through its local pool. With key rotation enabled, a peer whose record was last obtained from discovery more than `U` seconds ago is ineligible until discovery returns its record again ([Mix Key Rotation §5](mix-key-rotation.md#5-initiating-node-behavior)). If no member of a required set can fill its position, the selector fails that path request. The session continues with the same candidate identities, so a later request can use a member whose record has been refreshed.

For example, Alice excludes X from the pool draw nearest her and supplies `{A, B}` for the next relay. She reuses the same selector for forward packets to Bob and for SURBs returning to Alice.

With Bob as the destination and exit, the two independently selected paths have the following layouts.

```text
Forward: Alice -> pool except X -> A or B        -> Bob
SURB:    Bob   -> A or B        -> pool except X -> Alice
```

If the endpoint is a member of a retained set, the selector draws another member of that set for that path.

### 4.3 De-anonymization probability

The research model uses the following quantities.

- $`L_f`$ is the number of positions served by retained sets.
- $`\beta_f`$ is the estimated malicious fraction in the source from which retained candidates are sampled.
- $`\beta`$ is the estimated malicious fraction in the general relay pool.

Let $`L_{\mathrm{pool}}=L-F-L_f`$ be the number of general-pool draws per path. For a separate destination with no endpoint, $`L_{\mathrm{pool}}=L-L_f`$. A fixed destination or SURB endpoint occupies one hop. The model assumes large, stable pools, uniformly sampled retained sets of equal size $`K`$, and the same eligible malicious fractions across paths. Explicitly chosen sets or differing per-hop sources and exclusions require their own assumptions about those fractions. Under the model, the estimated upper bound for $`N`$ paths is

$$
\texttt{S-DLM}(N)
\lesssim
\left(1-(1-\beta_f)^K\right)^{L_f}
\left(
1-
\left(1-\beta^{L_{\mathrm{pool}}}\right)^N
\right)
$$

It has two parts:

$$
\underbrace{\left(1-(1-\beta_f)^K\right)^{L_f}}_{\text{a malicious candidate in each candidate set}}
\quad
\underbrace{\left(1-\left(1-\beta^{L_{\mathrm{pool}}}\right)^N\right)}_{\text{fully malicious random hops at least once}}
$$

For $`L_{\mathrm{pool}}=0`$ and at least one packet, the second factor is one. The first factor estimates the probability that every candidate set contains a malicious candidate. A fully malicious path also requires the same packet to select a malicious relay at every sampled position, so the finite-session expression is an upper bound.

If each eligible combination has positive sampling probability and either $`L_{\mathrm{pool}}=0`$ or $`\beta \gt 0`$, the long-run estimate is

$$
\lim_{N\to\infty}\texttt{S-DLM}(N)
\approx
\left[1-(1-\beta_f)^K\right]^{L_f}
$$

### 4.4 Session anonymity profiles

To simplify the anonymity requirement, we can provide simple and reusable anonymity profiles. A user can select one of three profiles when initializing the session selector:

```text
SessionProfile =
    LITE
  | STANDARD
  | STRICT
```

- `LITE` favors path diversity and availability by fixing fewer hops and having large candidate sets. It is the least likely to interrupt a session because of unavailable candidates.
- `STANDARD` balances path diversity, availability, and exposure to malicious candidates.
- `STRICT` prioritizes anonymity and limiting exposure to new nodes/candidates at the cost of lower path diversity and a greater chance that a path request fails when candidates are unavailable.

Each profile determines:

- the path length $`L`$
- the number of positions served by candidate sets $`L_f`$
- the candidate-set size $`K`$

The profile length includes the fixed endpoint. The table shows the layout of a forward path to a destination that acts as the exit. Each `S` denotes one draw from its corresponding candidate set, and each `R` denotes one fresh general-pool draw.

| Profile | $`L`$ | $`L_f`$ | $`K`$ | Forward layout with a destination exit |
| --- | ---: | ---: | ---: | --- |
| `LITE` | 4 | 1 | 5 | `S1 → R → R → destination` |
| `STANDARD` | 4 | 2 | 5 | `S1 → S2 → R → destination` |
| `STRICT` | 5 | 3 | 3 | `S1 → S2 → S3 → R → destination` |

For a SURB, the same relay positions appear in reverse traversal order before the fixed initiator. For example, a STANDARD reply travels `Bob → R → S2 → S1 → Alice`. For a forward path to a destination beyond the exit, the profile keeps the same total length and samples the exit from the general pool. This gives LITE three general-pool draws, STANDARD two, and STRICT two.

The table below gives the estimated de-anonymization probabilities for the three profiles after $`N`$ paths, next to `RANDOM` selection with the same path lengths. It assumes $`\beta=\beta_f=0.1`$ and a destination that acts as the exit ($`F=1`$).

| Selector | $`L`$ | $`N=10`$ | $`N=100`$ | $`N=1000`$ | $`N=\infty`$ |
| --- | ---: | ---: | ---: | ---: | ---: |
| `RANDOM` | 3 | 9.6% | 63.4% | ~100% | 100% |
| `RANDOM` | 4 | 1.0% | 9.5% | 63.2% | 100% |
| `RANDOM` | 5 | 0.1% | 1.0% | 9.5% | 100% |
| `LITE` | 4 | 3.9% | 26.0% | 40.9% | 41% |
| `STANDARD` | 4 | 10.9% | 16.8% | 16.8% | 17% |
| `STRICT` | 5 | 1.3% | 2.0% | 2.0% | 2% |

The `RANDOM` rows use $`\texttt{S-DLM}(N) \approx 1-(1-\beta^R)^N`$ with $`R=L-1`$. The profile rows are the upper bound from [Section 5.3](#53-de-anonymization-probability). The bound is loose for small $`N`$, where it can exceed the `RANDOM` value for the same length. The actual session probability is lower: when $`\beta_f=\beta`$, each path of a session is fully malicious with the same probability as a random path, and reusing the candidate sets makes these events correlated, so the session probability does not exceed that of `RANDOM` with the same length.

As $`N`$ grows, the probability for `RANDOM` approaches one, while a profile stays below the probability that each of its candidate sets contains a malicious candidate. Session selection therefore pays off for sessions with many packets.

### 4.5 Implementation suggestions

```text
SessionPathSelector.new(pool, rng, params)
SessionPathSelector.new(pool, rng, params, sampleFrom = trustedIds)
SessionPathSelector.new(pool, rng, hops = [hop1, hop2, ...], pathLength = 3)
```

Here `params` specifies the path length, candidate-set count, and set size, either explicitly or through a profile, and `sampleFrom` supplies the allowlist described in [Section 5.1](#51-creating-the-selector). The following example configures the relay nearest Alice to be any eligible pool member except X and the second relay to be A or B.

```text
session = SessionPathSelector.new(pool, rng, hops = [
    randomHop(excluded = [X]), explicitHop([A, B])
], pathLength = 3)
```

## 5. Security considerations

- The strategies proposed in this document do not define how a user/service establishes that a candidate is trustworthy. Constructing a pool of trusted nodes depends on each user/service and can be specified in a separate specification document.
- A discovery service can return an older, still-authenticated record for an honest relay. Packets sent using a key the relay has discarded are silently lost, which can look like deliberate dropping. In a session this can affect the same candidate relay across multiple requests. Avoiding that relay solely because of packet loss can shift traffic toward malicious candidates of its set. See [Mix Key Rotation §9.4](mix-key-rotation.md#94-silent-loss).
- Session-based selection reduces cumulative exposure within a bounded session. However, running multiple sessions would increase the probability of deanonymization. For users expecting multiple sessions within some bounded time, it might make sense to use the same selection strategy as it would reduce the cumulative exposure at the cost of possibly linking these sessions.
- Repeated use of fixed paths may allow nodes on these paths to infer that they belong to some fixed path. The degree of certainty depends on multiple factors, including traffic volume, path reuse, mixing delays, and the cover-traffic strategy. Further research is required to determine whether this creates a practical side channel.
- Concentrating traffic on a small set of fixed nodes may increase load and create congestion. Nodes selected for fixed paths should provide sufficient bandwidth and are expected to tolerate rate-limit/RLN restrictions. The selector can then choose the appropriate nodes for the mix pool passed to the selector.
- Restricting traffic to a smaller set of paths may also give a global passive adversary (GPA) more opportunities to link observations over time. Mixing and cover traffic may reduce this advantage, but their effectiveness under persistent path reuse requires further research and analysis.

### 5.1 Request exclusions

Exclusions need to be handled carefully so as not to help the adversary with confirmation attacks, i.e., confirming certain mix nodes are used within the fixed paths. Therefore, the path selector must not behave predictably based on the exclusions. For example, the path selector failing to produce a path for some destinations/exits would confirm that these destinations/exits are likely used in the path selector state since requests involving that node repeatedly fail.

Both forward and SURB path requests exclude the destination and exit ([Section 2.1](#21-path-requests)). For path selection strategies with fixed nodes or paths, these exclusions can prevent the selector from constructing a path with `L` distinct hops. Repeated failures may reveal that a peer belongs to a retained set. For a position with a candidate set, the selector tries other eligible members of that set.

## 6. Future work

A long-lived service that spans multiple sessions may need time-based path selection. One design under study uses a fixed layered topology. Its degree is the number of next-layer peers each node can reach. Nodes and active paths could have independent lifetimes. The choice of degree, lifetime distributions, and rotation rules is left to a future specification. See [Time-based path selection research](https://forum.research.logos.co/t/hidden-service-time-based-path-selection/730) for more information.

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

## References

- [Mix protocol](mix.md)
- [Path selection strategies for anonymous download](https://forum.research.logos.co/t/mix-path-selection/721)
- [Path selection simulations](https://github.com/logos-storage/hs-mix-sim)
- [Research introducing the de-anonymization likelihood metric](https://www.ndss-symposium.org/wp-content/uploads/2026-f2384-paper.pdf)
