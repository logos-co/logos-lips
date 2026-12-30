# [RFC] Blend: Replace the seen-key check with the nullifier cache

**Motivation and proposal:** [PR #626](https://github.com/logos-co/logos-lips/pull/626)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-24 |

## Reviewer Orientation

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | High | **Start here** — [Message Encapsulation](../message-encapsulation.md#message-decapsulation), decapsulation step 3 | the removed seen-key check, and that no remaining step relies on it ([Details](#decapsulation-no-longer-checks-a-seen-key)) |
| 2 | High | **Start here** — [Blend Protocol](../blend-protocol.md), Relaying check 4 and Processing step 2.3.1 | the nullifier cache kept over a restart ([Details](#the-nullifier-cache-survives-a-restart)), and filled when Processing checks a decapsulated nullifier ([Details](#a-decapsulated-nullifier-enters-the-cache-when-processing-checks-it)) |
| 3 | Medium | [Message Encapsulation](../message-encapsulation.md#message-decapsulation) steps 2, 3 and 10, and [Blend Protocol](../blend-protocol.md) Processing step 2.3.4 | every failed check makes the decapsulation fail, and Processing handles every failure the same way ([Details](#a-failed-decapsulation-is-one-outcome)) |

# Discussion

## Why the check is dropped rather than defined

These attacks were run against the reference pseudocode of [Message Encapsulation](../message-encapsulation.md), executed as written, with the step removed:

- an exact replay, at the recipient, at another node and at the last hop;
- a proof of quota, or a whole public header, substituted for the sender's;
- a released message wrapped again under another layer;
- one inner layer wrapped under two outer quota units;
- a key reused across layers or across messages, and one quota unit proven for two keys;
- a nullifier re-encoded above the field modulus;
- replays in and after the [Transition Period](../blend-protocol.md#transition-period), and after a restart.

With the nullifier cache kept over a restart, every attack a third party can build is refused: at decoding, by Relaying check 4 or 6, by decapsulation step 3.1 or step 10, or by Processing step 2.3.1. Without it, a replay after a restart is accepted again. The step alone refused only one kind of message: one built by the owner of a key, reusing that key with an unused quota unit. Such a message spends its own nullifier, earns one blending token per outer quota unit like any other, and is delivered once. Reusing a key links the sender's own messages and repeats its key stream toward one node, which harms only the sender. The search modelled the proofs as sound and read Relaying and Processing as prose. Finding no attack is not a proof that none exists.

Defining the set instead was examined too. It must be the same at every node:

- A set of the keys a node learns by decapsulating makes that node refuse a message at this check, where every other node accepts it or refuses it later, at step 10. A literal reading of the old wording let that refusal discard the message while other failures release it. An adversary can then test whether a chosen node released a given message, for two quota units.
- A set of the keys of received and verified public headers leaves out exactly one node: the one that released the message, whose copy coming back is discarded by the nullifier cache before its header is verified. Closing that gap means recording the key of every released message as well.

The set is then the key column of the nullifier cache. It covers the same messages for the same time, and doubles the size of a cache entry. Of the messages the other checks let through, it refuses only those of an owner reusing its own key.

The Blend Protocol's requirement that every message introduced to the network carry a unique ephemeral key ([Quota Application](../blend-protocol.md#quota-application)) stands as a requirement on senders. No check enforces it now, as no check in Relaying enforced it before.

A seen-key check in Relaying is not proposed either. An adversary could republish a victim's released message with its own proof of quota for the same key, and a relay that saw that copy first would refuse the genuine message: one message killed for each quota unit spent.

## Compatibility

No field or message changes. The node has never kept a set of seen keys, so dropping the check removes nothing from it. The node keeps its nullifier cache in memory, and checks a decapsulated nullifier only when it releases the message. Both change. Bedrock is pre-genesis, so no migration path is required.

# Details

## Decapsulation no longer checks a seen key

[Message Decapsulation](../message-encapsulation.md#message-decapsulation) step 3 loses its second check, and the two after it move up:

```diff
-    2. If the key $`K^{n}_{l-1} \in \mathbf b_1`$ was already seen, discard the message. A key enters the set of seen keys once the message is accepted, not when it is looked up.
-    3. If $`\Omega \in \mathbf b_1`$ is neither $`0`$ nor $`1`$, discard the message.
-    4. If $`\Omega \in \mathbf b_1`$ equals $`0`$ and the proof of quota the blending header carries, ... is incorrect, discard the message.
+    2. If $`\Omega \in \mathbf b_1`$ is neither $`0`$ nor $`1`$, the decapsulation fails.
+    3. If $`\Omega \in \mathbf b_1`$ equals $`0`$ and the proof of quota the blending header carries, ... is incorrect, the decapsulation fails.
```

## The nullifier cache survives a restart

[Relaying](../blend-protocol.md#relaying-2) check 4 keeps the cache's entries for the current epoch and the Transition Period, as before, and now across a restart of the node:

```diff
-Cached entries are retained for the duration of the current epoch and the [Transition Period](#transition-period).
+Cached entries are retained for the duration of the current epoch and the [Transition Period](#transition-period), including across a restart of the node.
```

## A decapsulated nullifier enters the cache when Processing checks it

[Processing](../blend-protocol.md#processing-2) step 2.3.1 adds the nullifier of the decapsulated public header to the cache as soon as the check passes. Before, the nullifier entered the cache only when the message was released, so a second message carrying the same inner nullifier could pass the check in between. Relaying check 4 now points to step 2.3.1 for it, and keeps the release as the time for a message the node generates:

```diff
-        1. If the PoQ nullifier ... was already seen, then ... the message must be discarded. The cache is the one maintained by [Relaying](#relaying).
+        1. If the PoQ nullifier ... was already seen, then ... the message must be discarded. The cache is the one maintained by [Relaying](#relaying). Otherwise the node adds $`\nu_i`$ to the cache.
```

```diff
-The node also adds to the cache, when it releases them, the PoQ nullifier of every message it generates or processes, so that a copy coming back from a neighbor is a duplicate.
+The node also adds to the cache the PoQ nullifier of every message it generates, when it releases it, so that a copy coming back from a neighbor is a duplicate. The PoQ nullifier of a decapsulated public header enters the cache at Processing step 2.3.1.
```

## A failed decapsulation is one outcome

The decapsulation checks said "discard the message", while [Processing](../blend-protocol.md#processing-2) step 2.3.4 releases the message when a subsequent decapsulation fails. Decapsulation steps 2, 3.1, 3.2, 3.3 and 10 now say that the decapsulation fails, and Processing alone decides what follows. After a failed first attempt, Processing does nothing more, and Relaying releases the message as it does any other. After a failed subsequent attempt, the formatted message is released. Step 2.3.4 also loses the gloss "(meaning no more layers remain)": a layer for the node can be present and still fail, for example at its signature, and every failure is handled the same way.

```diff
-        4. If the decapsulation fails (meaning no more layers remain), randomly delay the message and release the formatted message according to the [Releasing](#releasing) logic.
+        4. If the decapsulation fails, randomly delay the message and release the formatted message according to the [Releasing](#releasing) logic.
```

## Chores

- The comment in the reference `decapsulate` no longer lists a seen key among the checks left to the caller.
- The Processing overview of the [Blend Protocol](../blend-protocol.md) follows steps 2.3.1 and 2.3.4.

# Implementation

- [ ]  Keep the nullifier cache across a restart of the node, with its entries for the current epoch and the Transition Period
- [ ]  Check the nullifier of a decapsulated public header against the cache when the message is processed, and add it there, before the message is released
- [ ]  Confirm that a failed subsequent decapsulation releases the formatted message whichever check failed (the node does, in [`receive.rs`](https://github.com/logos-blockchain/logos-blockchain/blob/f54c0c21f3f06f50e6af789d4c6df0bf8fe5c423/blend/provers/src/crypto/core_and_leader/receive.rs#L142-L146))
- [ ]  Add tests: a second message with the same inner nullifier, arriving between decapsulation and release, is discarded; a cached nullifier still refuses its message after a restart
- [ ]  Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Message Encapsulation](../message-encapsulation.md) | Modified | The seen-key check is removed, and every failed decapsulation check makes the decapsulation fail |
| [Blend Protocol](../blend-protocol.md) | Modified | The nullifier cache survives a restart and takes a decapsulated nullifier when Processing checks it; a failed subsequent decapsulation releases the message whichever check failed |
