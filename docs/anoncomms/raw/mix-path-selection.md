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

This specification defines a generic/pluggable component for selecting a Mix path and lists two ways for an initiator to select a path through the [Mix protocol](mix.md). The default random selector samples fresh relays for each packet. The session selector draws relays for some positions from candidate sets (possibly trusted) retained across related packets, such as the requests and replies in an anonymous download/upload. Retaining those sets limits how many different peers a session uses at those positions. Both selectors produce an ordered Mix path.

## Definitions

- **Session.** A group of packets the initiating application treats as related. A download, including retries and replies, can be one session even if it spans several transport connections. The application determines when the session starts and ends.
- **Candidate set.** A set of peer identities assigned to one relay/hop position relative to the initiator. The identities stay fixed for the session. Each packet/path selection request draws a relay from the set. Example:
    ```
      Hop:              Hop 1          Hop 2         Hop 3

      candidate set:  (A1,A2,A3)    (B1,B2,B3)    (C1,C2,C3)

    ```
- **Caller-fixed hop.** A node whose identity, routing information, and position are supplied in the path request. For example, a SURB fixes the initiator at the final hop.
- **Global passive adversary (GPA).** An observer that can see network traffic globally.
- **Mix node adversary (MNA).** An adversary that controls a fraction $`\beta`$ of eligible Mix nodes.
- **De-anonymization likelihood metric (DLM).** P-DLM measures the probability that all sampled relays in one path are adversarial. S-DLM measures the probability that this occurs for at least one packet in a session. These metrics model relay compromise and do not quantify correlation by a GPA.

## Path selection interface

Path selection is an optional pluggable component, with random selection as the default. The Mix protocol requests a path from a `PathSelector` and passes the selected nodes to Sphinx construction. Different selectors can be chosen based on the anonymity and communication requirements and assumptions about the mixnet.

The selector type and selector state are local to the initiating node and are not encoded in Sphinx packets. Path selection is separate from packet construction.

The base selector holds a reference to the shared Mix node pool:

```nim
type PathSelector* = ref object of RootObj
    nodePool*: MixNodePool
```

Selectors own their configuration, cryptographic random generator, and any strategy state. They read current metadata from the shared pool when selecting a path; they do not copy or prune the pool.

Each selector implements a read-only `pathLength` getter and a `samplePath` method. The selector owns its length, which is fixed at construction and must be between `MinPathLength = 3` and `MaxPathLength = 5`. `DefaultPathLength` is 3.

The interface can be represented as follows:

```text
PathPurpose = Forward | Surb | Cover

PathConstraints {
    excludedNodeIds: Map<HopIndex, Set<NodeId>>
    fixedHops: Map<HopIndex, MixPubInfo>
}

PathRequest {
    purpose: PathPurpose
    constraints: PathConstraints
}

MixPath = seq[MixPubInfo]

selectPath(selector: PathSelector, request: PathRequest) -> Result<MixPath, string>
```

The selector owns the path length. Each fixed hop in a `PathRequest` supplies the peer’s identity and routing information so the validator can check both. All position indices in `PathConstraints` are zero-based and refer to packet traversal order.

Callers use `selectPath` as the main entry point. It validates the selector, pool, and request, calls the selector's strategy (`samplePath`), then validates the returned path.

### Constructing selectors

The following pseudocode illustrates the configuration choices. Both selectors use the same `selectPath` interface.

```text
RandomPathSelector.new(pool, rng, pathLength = 3)
RandomPathSelector.new(pool, rng, pathLength = 3, sampleFrom = trustedIds)
SessionPathSelector.new(pool, rng, params)
SessionPathSelector.new(pool, rng, params, sampleFrom = trustedIds)
SessionPathSelector.new(pool, rng, hops = [hop1, hop2, ...], pathLength = 3)
```

For RANDOM, `sampleFrom` supplies the identities eligible for every open hop on every request. Omitting it allows sampling from the whole pool.

For SESSION, `params` specifies the path length, candidate-set count, and set size, either explicitly or through a profile. With `params` and `sampleFrom`, the selector chooses the candidate sets from the supplied IDs once at construction. Positions configured for fresh random sampling still use the general pool. The `hops` form lets the application describe each position separately.

### Mix API integration

The public send and SURB-creation APIs:

```text
send(destination, service, payload, selector = nil)
send(destination, service, payload, pathLength)

createSurb(destination, selector = nil)
createSurb(destination, pathLength)
```

Both `send` and `createSurb` accept either a path selector or a path length. A supplied selector determines both strategy and length. An omitted or `nil` selector uses Mix's stored `defaultPathSelector`, initialized as a three-hop random selector. When you pass a path length, Mix validates it, creates a random selector of that length, and delegates to the selector overload. A call does not supply both a selector and a separate length.

### Forward packets (`FORWARD`)

Let `L = selector.pathLength`. For a forward packet whose destination is separate from the exit, Mix excludes the initiator and destination from all sampled positions. The selector chooses all `L` Mix hops, and the final hop at index `L - 1` forwards to the destination outside that path.

If the destination is also the exit, Mix first supplies its routing information as a fixed final hop:

```text
purpose = Forward
fixedHops[L - 1] = destinationInfo
```

The selector then fills `L - 1` positions, excluding the initiator and destination from those sampled positions.

### SURB return path (`SURB`)

For a SURB created by the initiating node, Mix fixes that node as the final hop:

```text
purpose = Surb
fixedHops[L - 1] = initiatorInfo
```

The selector fills `L - 1` positions, excluding the initiator, forward exit, and forward destination from all sampled positions. The forward exit and destination can be the same identity.

### Cover traffic (`COVER`)

For a cover packet that returns to its origin:

```text
purpose = Cover
fixedHops[L - 1] = initiatorInfo
```

The selector fills `L - 1` positions, excluding the initiator from the sampled positions. The resulting path loops back to the initiator as specified in the [mix cover traffic specification](mix-cover-traffic.md).

Mix initializes a separate random `coverPathSelector`, whose length comes from the cover configuration and defaults to three. It is independent of `defaultPathSelector` and session selectors. A future cover selector could apply [path health monitoring](mix-cover-traffic.md#112-path-health-monitoring).

### Path validity

Before sampling, `selectPath` checks that the selector and pool exist, the selector's length is supported, and all constraint indices lie within the path. Fixed identities must be distinct, have usable routing information, and not be excluded at their own positions.

The completed path must satisfy all of the following:

1. It contains exactly `selector.pathLength` nodes.
2. No node identity appears more than once.
3. Every caller-fixed hop retains its required position and supplied metadata.
4. Every sampled node is currently resolvable from the selector's pool, has usable addressing and key material, and matches the current resolved metadata.
5. No node is excluded at its selected position.

Note that usable pool information does not establish that a node is online or trusted. An invalid request or unsuccessful selection returns an error.

### Path constraints

```text
PathConstraints {
    excludedNodeIds: Map<HopIndex, Set<NodeId>>
    fixedHops: Map<HopIndex, MixPubInfo>
}
```

`excludedNodeIds` maps each hop position to the peer IDs excluded there. For example, Mix excludes peers the initiator recently failed to dial from the first hop of forward and cover paths while dial backoff is active.

`fixedHops` allows an initiator or destination to be fixed at a hop position while excluded from all other hop positions.

Path constraints need to be handled carefully so as not to help the adversary with confirmation attacks, i.e., confirming certain mix nodes are used within the fixed paths. Therefore, the path selector must not behave predictably based on the constraints. For example, the path selector failing to produce a path for some destinations/exits would confirm that these destinations/exits are likely used in the path selector state since requests involving that node repeatedly fail.

As can be seen above, both forward and SURB path creation require excluding the destination and exit addresses. For path selection strategies with fixed nodes or paths, these exclusions can prevent the selector from constructing a path with `L` distinct hops. Repeated failures may reveal that a peer belongs to a retained set. The selector must be able to choose from alternative paths or nodes in such cases.

### Selector lifetime

| Selector | State across requests | Typical use |
| --- | --- | --- |
| `RANDOM` (default) | Samples a fresh path for each request | Unrelated messages |
| `SESSION` | Retains the same candidate sets for one logical session | Related requests and replies in sessions |

Both selectors resolve sampled peers against current local pool records when building a path.

## Random Path Selection (`RANDOM`)

For each path request, the random selector uses the distinct IDs in its configured list, or the current pool identities if the trustedlist was not provided.

1. Place all caller-fixed hops and reserve their identities.
2. For each open position, draw uniformly from the remaining identities in the sampling source that have a usable pool record and are allowed at that position. Reserve the selected peer for the rest of the path.
3. Return the completed path, or an error if a path position cannot be filled.

Each new request starts with a fresh draw from the configured source (trusted peers or general mix pool).

For an adversary controlling a fraction $`\beta`$ of the eligible sampling source (the supplied list or the general pool), the approximate probability that every sampled relay on one path is adversarial is

$$
\texttt{P-DLM} \approx \beta^R
$$

Here $`R`$ is the number of sampled relays, $`L`$ is the path length, and $`F`$ is the number of caller-fixed hops, so $`R=L-F`$. For a forward path to a destination beyond the exit, all $`L`$ hops are sampled. When the destination is the fixed exit, $`R=L-1`$. The approximation assumes uniform sampling from a large, stable eligible source. For $`N`$ independent requests with the same constraints, the corresponding session probability is

$$
\texttt{S-DLM}(N) \approx 1-(1-\beta^R)^N.
$$

## Session-Based Path Selection (`SESSION`)

The session selector is intended for applications that generate many related Mix packets during a short period of time.

Examples include:

- anonymous downloads
- anonymous uploads
- large request/response exchanges implemented using the Mix transport layer.

The initiator creates it before selecting the first forward path or building the first single-use reply block (SURB). It reuses that instance for subsequent sends, retries, control packets, and fresh SURBs in the session. The initiator discards the selector when the application ends the session and creates a separate instance for each independent session.

The initiator configures relay positions in order from its end of the path. Any of these positions can use a retained candidate set or a fresh draw from the pool. The selector samples a path for each packet. For example, when the destination is the exit, STANDARD uses four Mix hops. It draws one relay from `S1`, one from `S2`, and one from the general pool before reaching the fixed destination. This is the candidate-set strategy studied for [anonymous downloads](https://forum.research.logos.co/t/mix-path-selection/721).

### Path selection algorithm

The session profiles use the following parameters. A custom session can configure each relay position individually.

| Parameter | Meaning | Valid range |
| --- | --- | --- |
| `pathLength` ($`L`$) | Number of Mix hops, including any caller-fixed endpoint | 3 to 5 |
| `hopCount` ($`L_f`$) | Number of retained candidate sets | 1 to $`L-1`$ |
| `candidatesPerHop` ($`K`$) | Identities in each candidate set | At least 1 |

#### 1. Initialize the candidate sets

At session creation, the initiator describes between one and $`L-1`$ relay positions in order, leaving room for a fixed endpoint. At least one position must have a candidate set. Each hop description below accepts an optional `excluded` list of identities (i.e., a blacklist) that cannot serve at that position during the session.

| Position configuration | What the selector stores |
| --- | --- |
| `randomHop()` | Only the positional exclusions. Each path draws a relay from the current pool. |
| `sampledHop(count)` | A set of the requested number of distinct, currently usable pool identities. |
| `sampledHopFrom(ids, count)` | A set of the requested size drawn from the given list. |
| `explicitHop(ids)` | The exact identities supplied. Their routing records need only be usable when selected for a path. |

The selector first reserves the identities in all directly supplied sets. It rejects empty sets, duplicate identities within or across these sets, and candidates excluded at their own position. It then fills sampled sets in configuration order. It draws uniformly from usable identities in the specified source, skips reserved identities and exclusions for this position, and reserves each draw so all retained sets are disjoint. Each sampled set must request at least one identity. If a draw cannot fill the set, initialization returns an error.

The selector stores peer identities and per-position exclusions for the session. A profile configures its first $`L_f`$ positions with retained sets of size $`K`$, sampled from the pool or from a common supplied list. Any open positions beyond the configured ones draw from the general pool on each path.

#### 2. Sample a path

The session selector constructs each forward or SURB path in the following order.

1. Place all $`F`$ caller-fixed hops at their requested positions and reserve their identities for this path.
2. List the open positions in packet traversal order and reverse the list for a SURB. Map each configured relay position, including fresh pool draws, to the corresponding entry. Return an error if the descriptions outnumber the open positions.
3. Fill positions with candidate sets first. For each, draw one eligible identity from its own set and reserve it for this path.
4. Fill the remaining $`L-F-L_f`$ open positions from the current pool, reserving each choice. These include both configured fresh draws and positions beyond the descriptions.
5. Return the completed path in packet traversal order.

For example, Alice excludes X from the pool draw nearest her and supplies `{A, B}` for the next relay. She reuses the same selector for forward packets to Bob and for SURBs returning to Alice.

```text
session = SessionPathSelector.new(pool, rng, hops = [
    randomHop(excluded = [X]), explicitHop([A, B])
], pathLength = 3)
```

With Bob as the destination and exit, the two independently selected paths have the following layouts.

```text
Forward: Alice -> pool except X -> A or B        -> Bob
SURB:    Bob   -> A or B        -> pool except X -> Alice
```

#### De-anonymization probability

The research model uses the following quantities.

- $`L_f`$ is the number of positions served by retained sets.
- $`\beta_f`$ is the estimated malicious fraction in the source from which retained candidates are sampled.
- $`\beta`$ is the estimated malicious fraction in the general relay pool.

Let $`U=L-F-L_f`$ be the number of general-pool draws per path. For a separate destination with no fixed hops, $`U=L-L_f`$. A fixed destination or SURB endpoint occupies one hop. The model assumes large, stable pools, uniformly sampled retained sets of equal size $`K`$, and the same eligible malicious fractions across paths. Explicitly chosen sets or differing per-hop sources and exclusions require their own assumptions about those fractions. Under the model, the estimated upper bound for $`N`$ paths is

$$
\texttt{S-DLM}(N)
\lesssim
\left(1-(1-\beta_f)^K\right)^{L_f}
\left(
1-
\left(1-\beta^U\right)^N
\right)
$$

It has two parts:

$`
\underbrace{\left(1-(1-\beta_f)^K\right)^{L_f}}_{\text{a malicious candidate in each candidate set}}
\quad
\underbrace{\left(1-\left(1-\beta^U\right)^N\right)}_{\text{fully malicious random hops at least once}}
`$

For $`U=0`$ and at least one packet, the second factor is one. The first factor estimates the probability that every candidate set contains a malicious candidate. A fully malicious path also requires the same packet to select a malicious relay at every sampled position, so the finite-session expression is an upper bound.

If each eligible combination has positive sampling probability and either $`U=0`$ or $`\beta \gt 0`$, the long-run estimate is

$$
\lim_{N\to\infty}\texttt{S-DLM}(N)
\approx
\left[1-(1-\beta_f)^K\right]^{L_f}
$$

### Session anonymity profiles
To simplify the anonymity requirement, we can provide simple and reusable anonymity profiles. A user can select one of three profiles when initializing the session selector:

```text
SessionProfile =
    LITE
  | STANDARD
  | STRICT
```

- `LITE` favors path diversity and availability by fixing fewer hops and having large candidate sets. It is the least likely to interrupt a session because of unavailable candidates.
- `STANDARD` balances path diversity, availability, and exposure to malicious candidates.
- `STRICT` prioritizes anonymity and limiting exposure to new nodes/candidates at the cost of lower path diversity and a greater chance that the session might end when candidates are unusable/offline.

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

Assuming $`\beta_f=0.1`$ and $`N = \infty`$, the table below gives the estimated de-anonymization probabilities for the three profiles.


| Profile | $`\texttt{S-DLM}`$ |
|---|---:|
| `LITE` | 41% |
| `STANDARD` | 17% |
| `STRICT` | 2% |

## Security considerations

- The strategies proposed in this document do not define how a user/service establishes that a candidate is trustworthy. Constructing a pool of trusted nodes depends on each user/service and can be specified in a separate specification document.
- Session-based selection reduces cumulative exposure within a bounded session. However, running multiple sessions would increase the probability of deanonymization. For users expecting multiple sessions within some bounded time, it might make sense to use the same selection strategy as it would reduce the cumulative exposure at the cost of possibly linking these sessions.
- Repeated use of fixed paths may allow nodes on these paths to infer that they belong to some fixed path. The degree of certainty depends on multiple factors, including traffic volume, path reuse, mixing delays, and the cover-traffic strategy. Further research is required to determine whether this creates a practical side channel.
- Concentrating traffic on a small set of fixed nodes may increase load and create congestion. Nodes selected for fixed paths should provide sufficient bandwidth and are expected to tolerate rate-limit/RLN restrictions. The selector can then choose the appropriate nodes for the mix pool passed to the selector.
- Restricting traffic to a smaller set of paths may also give a global passive adversary (GPA) more opportunities to link observations over time. Mixing and cover traffic may reduce this advantage, but their effectiveness under persistent path reuse requires further research and analysis.

## Future work

A long-lived service that spans multiple sessions may need time-based path selection. One design under study uses a fixed layered topology. Its degree is the number of next-layer peers each node can reach. Nodes and active paths could have independent lifetimes. The choice of degree, lifetime distributions, and rotation rules is left to a future specification. See [Time-based path selection research](https://forum.research.logos.co/t/hidden-service-time-based-path-selection/730) for more information.

## References

- [Mix protocol](mix.md)
- [Path selection strategies for anonymous download](https://forum.research.logos.co/t/mix-path-selection/721)
- [Path selection simulations](https://github.com/logos-storage/hs-mix-sim)
- [Research introducing the de-anonymization likelihood metric](https://www.ndss-symposium.org/wp-content/uploads/2026-f2384-paper.pdf)
