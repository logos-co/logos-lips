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

This specification defines a generic/pluggable component for selecting a Mix path and lists two ways for an initiator to select a path through the [Mix protocol](mix.md). The default random selector samples fresh relays for each packet. The session selector draws some relay positions from candidate (possibly trusted) sets retained across related packets, such as the requests and replies in an anonymous download/upload. Retaining those sets limits how many different peers a session uses at those positions. Both selectors produce ordered Mix path.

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

`PathRequest` does not contain a separate path length, since path length is set at the path selector. Fixed hops carry complete node routing information, not only identities to ensure they are valid. All indices are zero-based and refer to packet traversal order.

Callers use `selectPath` which is the main entry point. It validates the selector, pool, and request, calls the selector's strategy (`samplePath`), then validates the returned path.


### Mix API integration

The public send and SURB-creation APIs:

```text
send(destination, service, payload, selector = nil)
send(destination, service, payload, pathLength)

createSurb(destination, selector = nil)
createSurb(destination, pathLength)
```

Both send and createSurb accept either a path selector or a path length. A supplied selector determines both strategy and length. An omitted or `nil` selector uses Mix's stored `defaultPathSelector`, initialized as a three-hop random selector. When you pass a path length, mix validates it, creates a random selector of that length, and delegates to the selector overload. A call does not supply both a selector and a separate length.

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

The selector fills `L - 1` positions, excluding the initiator from the sampled positions. The resulting path loops back to the initiator as specified in the [mix cover traffic specification](mix-cover-traffic.html).

Mix initializes a separate random `coverPathSelector`, whose length comes from the cover configuration and defaults to three. It is independent of `defaultPathSelector` and session selectors. A future cover selector could apply [path health monitoring](mix-cover-traffic.html#112-path-health-monitoring).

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

```nim=
PathConstraints {
    excludedNodeIds: Map<HopIndex, Set<NodeId>>
    fixedHops: Map<HopIndex, MixPubInfo>
}
```

`excludedNodeIds` is a map of positions to excluded identities. This allows a path selection request to specify which nodes must be excluded at specific positions. This can serve many cases which require exclusion, such as peers which failed attempted connections. 

`fixedHops` allows an initiator or destination to be fixed at a hop position while excluded from all other hop positions.

Path constraints need to be handled carefully so as not to help the adversary with confirmation attacks, i.e., confirming certain mix nodes are used within the fixed paths. Therefore, the path selector must not behave predictably based on the constraints. For example, the path selector failing to produce a path for some destinations/exits would confirm that these destinations/exits are likely used in the path selector state since requests involving that node repeatedly fail.

As can be seen above, both forward and SURB path creation require excluding the destination and exit addresses. For path selection strategies with fixed nodes or paths, this could lead to failure to create a path where all `L` hops being unique thus confirming to an adversary that it is used by the user/service. Path selector must be able to handle such cases by having alterantive paths/nodes to choose from.

### Selector lifetime

| Selector | State across requests | Typical use |
| --- | --- | --- |
| `RANDOM` (default) | Samples a fresh path for each request | Unrelated messages |
| `SESSION` | Retains the same candidate sets for one logical session | Related requests and replies in sessions |


## Random Path Selection (`RANDOM`)

The random selector follows the current Mix Protocol path-selection behavior. For every path-selection request:

1. Place all caller-fixed hops and reserve their identities.
2. If any position remains open, sample from the remaining IDs in the mix pool while considering that position’s constraints. Keep each selected peer out of subsequent sampling.
4. Return the completed path, or an error if a path position cannot be filled.

No state is maintained between requests. Every packet therefore receives an independently selected path.

For an adversary controlling a fraction $`\beta`$ of the eligible Mix pool, the approximate probability that every sampled relay on one path is adversarial is

$$
\texttt{P-DLM} \approx \beta^R
$$

Here $`R`$ is the number of sampled relays, $`L`$ is the path length, and $`F`$ is the number of caller-fixed hops, so $`R=L-F`$. For a forward path to a destination beyond the exit, all $`L`$ hops are sampled. When the destination is the fixed exit, $`R=L-1`$. The approximation assumes uniform sampling from a large, stable pool. For $`N`$ independent requests with the same constraints, the corresponding session probability is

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

The selector retains the identities that can fill the positions nearest the initiator. It samples a path for each packet. For example, on a three-hop forward path with a separate destination, the STANDARD profile draws the first relay from `S1`, the second from `S2`, and the exit from the general pool. This is the candidate-set strategy studied for [anonymous downloads](https://forum.research.logos.co/t/mix-path-selection/721).

### Path selection algorithm

| Parameter | Meaning | Valid range |
| --- | --- | --- |
| `pathLength` ($`L`$) | Number of Mix hops, including any caller-fixed endpoint | 3 to 5 |
| `hopCount` ($`L_f`$) | Number of retained candidate sets | 1 to $`L`$ |
| `candidatesPerHop` ($`K`$) | Identities in each candidate set | At least 1 |

Initialization can use random nodes from Mix node pool or from a trusted set.

#### 1. Initialize the candidate sets

Initialization can use random nodes from Mix node pool or from a trusted set. Sample $`L_f \cdot K`$ distinct identities uniformly without replacement from the mix pool or trusted set. Assign the first $`K`$ identities to `S1`, the next $`K`$ to `S2`, and so on. Initialization fails if there are too few usable peers to fill every set. The selector stores the ordered sets of identities for the session. `S1` is nearest the initiator.

#### 2. Sample a path

The session selector must support forward and SURB paths. For each validated path request, it:

1. Places all $`F`$ caller-fixed hops specified by `PathConstraints` at their required positions and reserves their identities before sampling.
2. Lists the unfilled positions in packet traversal order. For a SURB, reverses that list so candidate sets remain ordered from the initiator outward. Returns an error if fewer than $`L_f`$ unfilled positions remain.
3. Assigns each candidate set to the corresponding position in that list. sample uniformly without replacement within that set for this request, skipping reserved identities, positional exclusions, and identities without usable routing records. Reserves the selected identity for the rest of the path (so we don't select them again).
4. Fills the remaining $`L-F-L_f`$ positions, in the same ordered list, by sampling uniformly from currently usable pool nodes under the same positional exclusions and uniqueness rules.
5. Returns the constructed path or error message.

For example, with two candidate sets and a three-hop path whose destination is the exit:

```text
Forward: Initiator -> S1 -> S2 -> Destination
SURB:    Destination -> S2 -> S1 -> Initiator
```

#### De-anonymization probability

The research model uses the following quantities.

- $`L_f`$ is the number of positions served by retained sets.
- $`\beta_f`$ is the estimated malicious fraction in the pool from which fixed-hop candidates are selected.
- $`\beta`$ is the estimated malicious fraction in the general relay pool.

Assume a large, stable pool, and a forward path with $`L-L_f`$ unrestricted positions and a separate destination. Under these assumptions the estimated upper bound for $`N`$ paths is

$$
\texttt{S-DLM}(N)
\lesssim
\left(1-(1-\beta_f)^K\right)^{L_f}
\left(
1-
\left(1-\beta^{L-{L_f}}\right)^N
\right)
$$

It has two parts:

$`
\underbrace{\left(1-(1-\beta_f)^K\right)^{L_f}}_{\text{malicious candidates in all fixed-hop sets}}
\quad
\underbrace{\left(1-\left(1-\beta^{L-{L_f}}\right)^N\right)}_{\text{fully malicious random hops at least once}}
`$

Under this approximation, two conditions must coincide. Every retained set must contain an adversarial candidate, and all random positions must select adversarial relays together at least once.

For arbitrarily many paths, this simplifies to:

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
- `STANDARD` is the default profile and balances path diversity, availability, and exposure to malicious candidates.
- `STRICT` prioritizes anonymity and limiting exposure to new nodes/candidates at the cost of lower path diversity and a greater chance that the session might end when candidates are unusable/offline.

Each profile determines:

- the path length $`L`$
- the number of fixed hop positions $`L_f`$
- the candidate-set size $`K`$

The recommended concrete values for these profiles are listed below with estimates of the de-anonymization probability for each profile.

Profile | $`L`$ | $`L_f`$ | $`K`$ |
|---|---:|---:|---:|
| `LITE` (`5-R-R`) | 3 | 1 | 5 |
| `STANDARD` (`5-5-R`) | 3 | 2 | 5 |
| `STRICT` (`3-3-3-R`) | 4 | 3 | 3 |

All three profiles use the same session path selection policy.

Assuming $`\beta_f=0.1`$ and $`N = \infty`$, the resulting probability of de-anonymization for each profile are:


| Profile | $`\texttt{S-DLM}`$ |
|---|---:|
| `LITE` (`5-R-R`) | 41% |
| `STANDARD` (`5-5-R`) | 17% |
| `STRICT` (`3-3-3-R`) | 2% |

## Security considerations

- The strategies proposed in this document do not define how a user/service establishes that a candidate is trustworthy. Constructing a pool of trusted nodes depends on each user/service and can be specified in a separate specification document.
- The session-based selection strategy reduce cumulative exposure within a bounded session. However, running multiple sessions would increase the probability of deanonymization. For users expecting multiple sessions within some bounded time, it might make sense to use the same selection strategy as it would reduce the cumulative exposure at the cost of possibly linking these sessions.
- Repeated use of fixed paths may allow nodes on these paths to infer that they belong to some fixed path. The degree of certainty depends on multiple factors, including traffic volume, path reuse, mixing delays, and the cover-traffic strategy. Further research is required to determine whether this creates a practical side channel.
- Concentrating traffic on a small set of fixed nodes may increase load and create congestion. Nodes selected for fixed paths should provide sufficient bandwidth and are expected to tolerate rate-limit/RLN restrictions. The selector can then choose the appropriate nodes for the mix pool passed to the selector.
- Restricting traffic to a smaller set of paths may also give a global passive adversary (GPA) more opportunities to link observations over time. Mixing and cover traffic may reduce this advantage, but their effectiveness under persistent path reuse requires further research and analysis.

## Future work

A long-lived service that spans multiple sessions may need time-based path selection. One design under study uses a fixed layered topology. Its degree is the number of next-layer peers each node can reach. Separate lifetimes for nodes or active paths. The choice of degree, lifetime distributions, and rotation rules is left to a future specification. See  [Time-based path selection research](https://forum.research.logos.co/t/hidden-service-time-based-path-selection/730) for more information.

## References

- [Mix protocol](mix.md)
- [Path selection strategies for anonymous download](https://forum.research.logos.co/t/mix-path-selection/721)
- [Path selection simulations](https://github.com/logos-storage/hs-mix-sim)
- [Research introducing the de-anonymization likelihood metric](https://www.ndss-symposium.org/wp-content/uploads/2026-f2384-paper.pdf)
