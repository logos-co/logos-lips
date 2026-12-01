# [RFC] Blend: Encrypt the private header with one key stream

**Motivation and proposal:** [PR #578](https://github.com/logos-co/logos-lips/pull/578)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |

## Reviewer Orientation

Read the PR's Motivation first; it states the attack being closed.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here** — [Message Encapsulation](../message-encapsulation.md) | the reconstructable pre-encryption in [Message Initialization](../message-encapsulation.md#message-initialization) step 4, checked against the Appendix tables: an error there surfaces as a signature failure several hops later, and each table must equal the one a layer below it |
| 2 | High | [Blend Protocol](../blend-protocol.md) | the signature over the private header in four places, and the three checks that decapsulation performs instead |
| 3 | Medium | [Message Formatting](../message-formatting.md) | the byte order of the two signature fields only |

# Discussion

## Why one key stream, and not a nonce

The requirement is that the blending headers of one layer are encrypted under different bytes. Randomness satisfies it only if the randomness varies per blending header. A nonce drawn once per message, or once per layer, still leaves one key stream covering all $`\beta_{max}`$ blending headers, and the linking test matched 300 of 300 pairs in simulation.

A nonce drawn per blending header does close the attack, but it has to come from the sender. A blend node strips its own layer and forwards the deeper blending headers untouched, so it cannot add randomness that a later node could remove: removing it would need the shared key of the next node, which the sender holds and this node does not. The sender would therefore generate every nonce at construction time and carry them in the message, where they label positions it already identifies by number. That costs $`\beta_{max}`$ nonces on the wire, makes the nonce array shift with the blending headers at every hop, leaves the pre-encryption bookkeeping unchanged, and makes distinctness a property of generation rather than of the structure: positions are distinct by construction, whereas a nonce collision silently restores the defect.

Keying each position separately, $`H_{\mathbf b}(\kappa|j)`$, was the other candidate. It is equivalent in effect and verifies identically. One stream was chosen because it is the Sphinx construction, it seeds the generator once per hop rather than $`\beta_{max}+1`$ times, and it needs no encoding of the position in a key.

## Why the reconstructed blending header uses position $`\beta_{max}+1`$

A node appends the blending header it reconstructs at the last position, so the obvious choice is the key stream of position $`\beta_{max}`$. That stream would then cover two values: the blending header received at position $`\beta_{max}`$ and the one appended. The two cancel, and an observer recovers $`\mathbf R_l`$ from the received and released messages alone:

```
R = in[beta_max] XOR out[beta_max - 1] XOR out[beta_max]
```

An observer cannot derive $`\mathbf R_l`$ independently, so the recovered value is not by itself a test. Its last byte is, because $`\Omega`$ is $`0`$ in every reconstructable blending header. Checking that byte links a pair with probability $`1`$ against $`1/256`$ for an unrelated pair — eight bits of evidence per hop, compounding along a path. Giving the reconstructed blending header the key stream of position $`\beta_{max}+1`$ removes the cancellation, and the test falls to chance.

## The position does not disclose a node's place on the path

A position is an index into a fixed-size array, not a hop counter. Every node decrypts the same $`\beta_{max}`$ positions and reads its own blending header from position $`1`$, at every hop, so the positions a node uses at the first hop and at the last are the same. Decapsulation takes no hop number as input. Given its shared key and everything derivable from it, a node can identify none of the blending headers it receives, across every combination of $`h`$ and hop tested. What keeps $`h`$ secret is that the private header always holds $`\beta_{max}`$ blending headers and that no party can tell a reconstructable one from a blending header still under a later layer's key. Both are blocks under keys it does not hold.

## The private header needs no separate authentication

Sphinx authenticates its header with a per-hop message authentication code. This construction does not need one, because the public header carries $`\sigma_{K^{n}_i}(\mathbf {h|P}_i)`$ over the private header and the payload, and a node verifies it during [Relaying](../blend-protocol.md#relaying) before the message reaches processing. A flip of any header byte and a block spliced from another message are refused there. A layer wrapped around the message, keeping the sender's signature, fails step 10, because a node reconstructs position $`\beta_{max}`$ from its own shared key rather than from the bytes it received, so the sender's signature pins a block no wrapper can reproduce. Re-signing the wrap makes it the attacker's own message, at the attacker's own quota.

Substituting the public key does not help. Keeping the sender's signature fails verification, and re-signing changes the shared key, so the private header decrypts to noise and the proof of selection fails. Note that the key derivation alone does not carry this: $`K`$, $`-K`$ and $`K`$ plus a point of small order are different keys that give a node the same shared key, so it is the signature that refuses them.

One forgery does pass relaying, and the signature is not what stops it: nothing binds a proof of quota to the message carrying it. It is specified under *Findings raised and not carried* below, and it is why step 3.1 is now verified in full rather than glossed as a node-index check.

The argument held only by the definition of the field. Five places stated the signature over the payload alone, four of them in a second document, and an implementer following them would have built a system in which nothing authenticates the private header and a blind flip of $`\Omega`$ survives. Four are corrected here and the fifth is deleted, which is why this change reaches a second document.

## Compatibility

No field is added and none changes size, so the wire format and the message length are untouched. The change alters which key stream bytes cover which blending header, so an implementation of the previous text and an implementation of this one cannot decapsulate each other's messages. Bedrock is pre-genesis, so no migration path is required.

## Why the last hop runs every step

Decapsulation stopped at the $`\Omega`$ check, which sat before the step that decrypts the payload, so a node reading the text literally released a payload still encrypted under its own layer key, and no node ever reconstructed $`\mathbf h_{E_0}`$ or verified the sender's innermost signature. Replacing the reconstructable blending header of the first layer with zeros still delivered every message, in all fifteen combinations of $`\beta_{max}`$ and $`h`$ tested.

The alternative was to stop building that blending header at all and fill only layers $`2`$ to $`h`$. The two are equal in security: the position it occupies never leaves the sender under either rule, and the wire bytes do not differ outside encrypted signature fields. Running every step was chosen because the implementation and the reference `decapsulate` already do it, and it costs one line against changes to the fill rule, the last worked table and the implementation. It does not make a node's work identical at every position, because the last hop still skips the proof of quota, which is the dominant cost.

## Why the corrections travel with this change

The fill order and the header state a layer signs are prerequisites: the pre-encryption rule is stated against both, so correcting the key stream alone would leave a specification that does not verify. The reversed fill order fails the layer signature for $`h \ge 2`$, 0 of 60 against 60 of 60 once corrected. The rest are carried because they sit in the same steps and the same reference functions.

$`\Omega`$'s domain is carried for the first reason, not the second. Moving the proof of quota behind the flag opened a range of flag values that no check covered, so stating the domain is what lets the check read plainly rather than guard against values the field should never hold. It is also a rule about one field of one structure this change already edits. The wider finding it resembles — that field elements have no stated encoding — is raised instead, because it is a codec rule spanning three other documents and a reviewer approving a key stream change should not be approving it.

## Findings raised and not carried

Each of these was found while reviewing this change. None is caused by it, and each needs a decision this change should not make.

- **No specification states the modulus of the field its nullifiers live in.** [Common Cryptographic Components](../common-cryptographic-components.md#poseidon2-zk-friendly-hash-function) names BN254 and specifies that 32 bytes convert to a field element only below $`p`$, but gives no value for $`p`$ and does not say which of the curve's two prime fields is meant; Poseidon2 uses the scalar field. The value appears twice, in two encodings and two domains, and in neither case in the document that states the rule: in hexadecimal in a lottery-threshold table of [Proof of Leadership](../cryptarchia-proof-of-leadership.md), which names it the order of the BN254 scalar field, and in decimal in `docs/storage/draft/merkle-tree.md`. A reader of this document is therefore told what to compare against and not what it is. The magnitude of getting it wrong is negligible — the two primes differ by about $`10^{38}`$ in $`2^{256}`$, so the accept boundary moves for about one value in $`10^{39}`$ — which is why this is a wording gap rather than a risk, and why it belongs with whoever owns that document.
- **The reference pseudocode draws randomness from a function no specification defines.** `entropy()` is called at two places: the randomization of the private header, which predates this change, and the dummy key nullifier it adds. No document states what `entropy()` returns or how many bytes, so the size of the draw is stated only in prose, and nothing obliges an implementation to match it. A draw shorter than $`32`$ bytes still encodes in `KEY_NULLIFIER_SIZE` bytes and still decodes, so neither call site refuses it, but it leaves the nullifier's high bytes zero. The last hop is the party that decrypts that field, so one message tells it which implementation built the message. That is the distinguisher this change avoids by stating the draw, reached instead through a function nothing states. One rule closes it: `entropy()` returns the number of bytes it is asked for, from a cryptographically secure source, and each call site states how many.
- **Field elements have no stated encoding.** The proof of selection and the proof of quota's nullifier are typed as 32 bytes with no domain. A residue class below the BN254 modulus has five or six encodings in 32 bytes, 5.29 on average, so four or five beyond the canonical one. Nothing in the specifications refuses the others: the only rule is a general conversion note in [Common Cryptographic Components](../common-cryptographic-components.md). Three consequences follow for an implementation that reduces rather than refuses. Anyone can re-send a relayed message under the further encodings of its nullifier, each fresh to a relaying cache keyed on bytes, with a signature and a proof that still verify, multiplying the network's load about fivefold at no quota cost and needing no insider. A sender can grind the proof of selection among encodings to reach a chosen node with one key with probability about 0.53% against 0.10% at a thousand nodes, a factor of 5.28, and bank that many more self-addressed tokens — which is what the proof of selection exists to prevent. And a reducing hop forwards a message that a refusing neighbour treats as malformed, so the neighbour blacklists it. The implementation is not exposed: every wire decode of these fields goes through a conversion that errors on a value at or above the modulus, and the node index is re-encoded canonically before it is hashed. Its unchecked conversion is reached only when building a reconstructable blending header, and in tests. So the exposure is in what the specification leaves unsaid, not in the network today — but nothing in the specification obliges a second implementation to refuse. One rule closes all three, in the shape [Payload Formatting](../payload-formatting.md) already uses: every field element on the wire is the canonical little-endian encoding of a value below the modulus, any other value discards the message, and the node index is derived from that encoding.
- **No specification says whether a relay refuses a wrong-length message.** [Relaying](../blend-protocol.md#relaying) check 1.3 discards a message with an incorrect header, closes the connection and blacklists the neighbour, and does not say whether a wrong length makes a header incorrect. The parts are all stated: [Message Encapsulation](../message-encapsulation.md) gives every header field's size and the private header's $`|\mathbf h|`$, and [Message Formatting](../message-formatting.md) gives the payload's as `Max_Payload_Length`. The [Blend Protocol](../blend-protocol.md)'s overhead note adds the headers to $`1124`$ bytes beside a payload of $`18195`$, and no document states a rule that discards on a wrong total. Relaying releases a message and queues it for Processing concurrently, so the release does not wait for the decapsulation that Processing runs: every node that attempts decapsulation discards a short message in Processing, and none of them stops it propagating. On one reading a relay discards a wrong-length message and blacklists the neighbour that sent it; on the other it relays the message, and a neighbour that refuses the length blacklists the relay. The implementation takes the first reading: it refuses a message that is not exactly its layout's length before it consults its duplicate cache or verifies any signature, and blacklists the peer the message came from. One message carrying one valid proof of quota is therefore enough to have a relay on the second reading blacklisted by each of its node-built neighbours. Decapsulation step 2 is not the whole rule either: it pins the private header, while nothing checks the payload's length or the message total, so a message with a whole private header and an empty payload passes every hop. The implementation refuses that at the wire as well, decoding the payload at its layout's exact size and rejecting the bytes left over. One rule closes both: a message is one public header, $`\beta_{max}`$ blending headers and a payload of `Max_Payload_Length` bytes, and any other length is discarded. Naming `Max_Payload_Length` is load-bearing, because Message Encapsulation's own `PAYLOAD_BODY_SIZE` is the stale literal of the item below, so until that is closed the payload's stated length is two different numbers: a body of $`34816`$ bytes there against the $`18192`$ [Payload Formatting](../payload-formatting.md) sets. Whoever files the length rule has to close that literal in the same change, or the rule contradicts the document it lands beside. Whether a wrong length also closes the connection and blacklists the neighbour, as check 1.3 does for an incorrect header, is for whoever owns Relaying.
- **A proof of quota is not bound to the message that carries it.** The proof takes the public key as a public input and proves no knowledge of its secret key, and the public header's signature covers the private header and the payload but not the proof. An attacker can keep a sender's key and signature and substitute a proof minted from its own quota, with a fresh nullifier, and relaying accepts it. Decapsulation refuses it today: step 3.1 requires the nullifier of the proof of selection's randomness to equal the nullifier of the public header's proof of quota, and step 3.2 refuses a second copy of a key already seen. Nothing here is left open by this change, and both checks are stated in it. What is deferred is binding the proof to its message in the circuit, which would remove the reliance on those two checks. A second consequence of the same root is separate: because the proof bytes lie outside the signature, a relay can re-randomise a proof without changing its nullifier. A node that receives that copy first decapsulates it and banks a blending token carrying the relay's bytes, which is the already-filed reward question. The swapped proof is never decapsulated and leaves no token.
- **The reconstructable blending header diverges from the implementation in three of its four fields.** The specification draws every field as pseudo-random bytes, which is implementable: no party decodes a reconstructable blending header, because it never reaches position $`1`$ for $`h \le \beta_{max}`$. The implementation decodes a blending header into a typed structure and so cannot carry three of its four fields verbatim. It replaces $`r_{i,1}`$ with the public key of a secret derived from those bytes, because 32 pseudo-random bytes are not always an Ed25519 point, and it reduces the first 32 bytes of $`r_{i,2}`$ and all of $`r_{i,4}`$ modulo the BN254 scalar field, which changes about 81% of uniform values each. Only $`r_{i,3}`$ is carried as drawn. The reduction comes from the one unchecked byte conversion in that implementation, which it reaches when building this blending header and nowhere on a decode path. A sender written from the specification fails the signature check against such a node. Because every hop now verifies against the reconstructable blending header of its own layer, this also decides whether a one-hop message from such a sender is accepted. One side must move, and either choice has to cover both fields.
- **A public key of small order is not refused, and it breaks a hop outright.** All seven low-order encodings give an all-zero shared key for every node private key, so that layer's whole key stream and its reconstructable blending header become public: anyone can decrypt that layer's private header and payload and link the hop, which is the property this document exists to provide. Such a key is also mintable, because the proof of quota attaches the signing key as a public input and proves no knowledge of its secret, and a signature under the identity point is forgeable unless verification is strict. The implementation refuses it in three places — a weak-key check on decode, a contributory check on the Diffie-Hellman, and strict verification — and [Key Types and Generation](../key-types-and-generation.md) specifies none of them. One rule closes it: a public key on the wire that is not of prime order discards the message, and an all-zero Diffie-Hellman output is refused.
- **The shared key is derived from the node's long-lived declared key.** A later compromise of that key links every hop ever recorded through that node. There is no forward secrecy and no rotation without a new declaration.
- **The public header's version byte is in the specifications and not in the implementation.** [Message Formatting](../message-formatting.md) puts it first in the public header, so the header is 257 bytes; the implementation's public header has no version field at all, making it 256. One byte of frame shift makes every blending header decrypt to noise, which surfaces as nobody ever being the recipient. This change states the length the field list had already decided — `SIZE = 1 + KEY_SIZE + PROOF_OF_QUOTA_SIZE + SIGNATURE_SIZE`, which is 257 — and corrects the overhead figure to match, because deferring was worse: a reader of an encoding left to the implementation could build 256 bytes conformantly and fail against 257 only by no node ever finding itself the recipient, and hiding the length does not remove it, since a reader still has to know where the private header starts. What remains open is the implementation, and with it whether the signature covers the version byte and what refuses a wrong value.
- **A nullifier or a seen key may be recorded before the message carrying it is accepted.** [Relaying](../blend-protocol.md#relaying) checks the nullifier cache before it verifies the signature and the proof of quota, and reads as a lookup that inserts. An attacker could then claim a nullifier by replaying someone else's proof of quota under its own signing key and suppress the genuine message. The implementation records a message only after its whole public header is verified, and says so in a comment; no document states the rule. Decapsulation now states it for the seen-key set, and relaying should state it for the nullifier cache.
- **A published activity proof names a node and a message nullifier in the clear.** The [Blend Protocol](../blend-protocol.md)'s activity proof carries the proof of quota from the public header of a message the whole network flooded, and its nullifier identifies that message network-wide. A claim therefore records permanently and publicly that a named node decapsulated a named message, which is one hop of that message's path. It does not join the two wire messages by itself, but it reduces the hop to a timing question over the messages that node emitted within the release delay. For the share of processed messages that win the activity lottery, that gives away what this document exists to hide. It needs a decision — prove the token in zero knowledge, or blind the nullifier in the claim.
- **Nothing enforces that a message uses all $`\beta_{max}`$ layers.** The quotas are denominated in blending operations on the assumption that one message consumes $`\beta_{max}`$ of them, but $`h`$ is chosen by the sender, appears in no proof, and no node can observe it — which is what the fixed-size header is for. A sender that uses one layer $`\beta_{max}`$ times instead of $`\beta_{max}`$ layers once gets $`\beta_{max}`$ payloads delivered for one solution.
- **The reconstructable blending header could be a key stream alone.** No party decodes one: it never reaches position $`1`$ for $`h \le \beta_{max}`$, and the proof of quota it carries is skipped when $`\Omega`$ is $`1`$. So its four domain-separated draws could be replaced by $`\hat b = \mathbf s_{\beta_{max}+1}(H_\mathbf{b}(\kappa^{n,l}_l))`$ over a zero plaintext, which would remove the three fields that diverge from the implementation, and would retire $`H_\mathbf{I}`$, whose only remaining uses are those four draws. Measured as one patch against this branch, it is 62 lines, 31 of them pseudocode, and the patched document still round-trips and matches its own worked tables. Round trip, rejection under a wrong key, indistinguishability from a blending header, and rejection of a zeroed block all hold under it. It changes wire bytes and the fields a node builds, so it is a design decision rather than a tidy.
- **`PAYLOAD_BODY_SIZE` is the literal `34 * 1024`** where [Message Formatting](../message-formatting.md) derives the payload length, so a change of block size does not reach it. The payload type enumeration beside it lists two values, `COVER` and `DATA`, where [Payload Formatting](../payload-formatting.md) has three and already states that any other value discards the message, so this copy is both stale and conflates a block proposal with a transaction. Both are copies that drifted from the document they restate.

# Details

## The private header is encrypted with one key stream

[Message Encapsulation](../message-encapsulation.md#message-encapsulation) step 6 and [Message Decapsulation](../message-encapsulation.md#message-decapsulation) step 2 act on the private header as one value:

```diff
-For each $`\mathbf b_j \in \mathbf h_i`$ using a shared key $`\kappa^{n,l_i}_i`$, encrypt the blending header:
-$`\mathbf{b}_j = E_{H_\mathbf{b}(\kappa^{n,l_i}_i)}(\mathbf{b}_j)=\mathbf{b}_j \oplus \text {CSPRBG}(H_\mathbf{b}(\kappa^{n,l_i}_i))`$
+$`\mathbf{h}_{E_{i}} = E_{H_{\mathbf b}(\kappa^{n,l_i}_i)}(\mathbf{h}_i) = \mathbf{h}_i \oplus \text {CSPRBG}(H_{\mathbf b}(\kappa^{n,l_i}_i))_{[0,~ |\mathbf h|)}`$
```

The superseded per-blending-header formula stated a different operation from the single-value form written directly above it, and only one of the two could govern.

## The key stream of a position

[Notation](../message-encapsulation.md#notation) adds the byte-range restriction and the key stream of a position:

- $`\text {CSPRBG}(k)_{[a,b)}`$ is the bytes $`a`$ to $`b-1`$ of the generator output, counting from zero.
- $`\mathbf s_j(k) = \text {CSPRBG}(k)_{[(j-1)\cdot|\mathbf b|,~ j\cdot|\mathbf b|)}`$ for $`j \in \{ 1,...,\beta_{max}+1 \}`$.

```python
def header_keystream(shared_key: bytes) -> bytes:
    return pseudo_random(
        b"BlendHeader", shared_key, BlendingHeader.SIZE * (ENCAPSULATION_COUNT + 1)
    )

def keystream_at(stream: bytes, position: int) -> bytes:
    assert 1 <= position <= ENCAPSULATION_COUNT + 1
    return stream[(position - 1) * BlendingHeader.SIZE : position * BlendingHeader.SIZE]
```

## The reconstructed blending header

[Message Decapsulation](../message-encapsulation.md#message-decapsulation) step 7 uses the key stream of position $`\beta_{max}+1`$, which the private header does not use:

```diff
-$`\hat b = E_{H_\mathbf{b}(\kappa^{n,{l}}_{l})}(b)`$
+$`\hat b = b \oplus \mathbf s_{\beta_{max}+1}(H_\mathbf{b}(\kappa^{n,{l}}_{l}))`$
```

## The reconstructable pre-encryption is position-aware

The blending header at position $`q=\beta_{max}-i+1`$ holds $`\mathbf R_i`$ and is removed by layer $`i`$. Layers $`1`$ to $`i-1`$ encrypt it first, each at the position it then occupies — layer $`j`$ at position $`q+j`$, because every layer shifts the blending headers down by one before encrypting them. Pre-encrypting with those same key streams cancels them, so the blending header layer $`i`$ removes is the one the node decapsulating layer $`i`$ reconstructs. [Message Initialization](../message-encapsulation.md#message-initialization) step 4 becomes, for $`i=\{ 1,...,h \}`$ with $`q=\beta_{max}-i+1`$:

1. $`\mathbf{b}_q=\mathbf{b}_q \oplus \mathbf s_{\beta_{max}+1}(H_{\mathbf{b}}(\kappa^{n,l_i}_{i}))`$.
2. For $`j=\{1, ..., i-1 \}`$, $`\mathbf{b}_q=\mathbf{b}_q \oplus \mathbf s_{q+j}(H_{\mathbf{b}}(\kappa^{n,l_j}_{j}))`$.

The superseded text applied $`\kappa^{n,l_1}_1`$ through $`\kappa^{n,l_i}_i`$ with no position, which is what position-independent key streams reduce to. The sentence claiming the step "prevents leakage of the encryption sequence" is removed: the step makes the removed blending header reconstructable, and $`h`$ is hidden by the private header always holding $`\beta_{max}`$ blending headers.

## The reconstructable blending headers are filled in the order the formulas give

Position $`\beta_{max}-i+1`$ holds the blending header built from the $`i`$-th shared key. The reference function assigned the list in the opposite order, so position $`\beta_{max}-h+1`$ held the first key's blending header:

```diff
-        private_header[-num_layers:] = pseudo_random_blending_headers
+        private_header[-len(shared_keys):] = list(reversed(pseudo_random_blending_headers))
```

## The reference code is the cipher the formulas specify

`encrypt` and `decrypt` took a key and hashed it under a `b"BlendEncapsulation"` domain that neither the notation nor any implementation defines, then ran the generator again. Every call therefore seeded twice, and the calls that pass a key stream slice encrypted under a hash of the slice rather than under the slice. Both streams also seeded on the same domain, so the first $`|\mathbf b|`$ bytes of the payload's key stream equalled the private header's. The helpers now take a key stream, and the two streams are seeded once, as $`H_\mathbf{b}(\kappa^{n,l}_l)`$ and $`H_\mathbf{P}(\kappa^{n,l}_l)`$:

```diff
-def encrypt(data: bytes, key: bytes) -> bytes:
-    return xor(data, pseudo_random(b"BlendEncapsulation", key, len(data)))
+def encrypt(data: bytes, keystream: bytes) -> bytes:
+    assert len(keystream) == len(data)
+    return xor(data, keystream)
```

With `b"BlendEncapsulation"` gone, every generator domain the document uses has a symbol in [Notation](../message-encapsulation.md#notation).

## The last hop runs every step

[Message Decapsulation](../message-encapsulation.md#message-decapsulation) step 3 stopped at $`\Omega = 1`$, before the step that decrypts the payload. $`\Omega`$ now gates only the proof of quota, which the last blending header does not carry, and step 12 decides the disposition once the signature has been verified:

```diff
-    3. If $`\Omega \in \mathbf b_1`$ equals $`1`$, then stop processing the message and process the payload.
-    4. If the proof $`\pi^{K^{n}_l,l}_{Q} \in \mathbf b_1`$ is incorrect, discard the message.
+    3. If $`\Omega \in \mathbf b_1`$ is neither $`0`$ nor $`1`$, discard the message.
+    4. If $`\Omega \in \mathbf b_1`$ equals $`0`$ and the proof $`\pi^{K^{n}_l,l}_{Q} \in \mathbf b_1`$ is incorrect, discard the message.
```

Step 3.1's gloss, that the check is whether the node index corresponds to the key in the public header, named the wrong relation and admitted a substituted proof of quota. It now states that the proof of selection is verified in full, including the equality of the nullifier derived from its selection randomness with the nullifier of the proof of quota in the public header. That equality, and not a binding to the key, is what refuses a substituted proof of quota.

[Message Decapsulation](../message-encapsulation.md#message-decapsulation) step 3 verified the first blending header's proof of quota before reading $`\Omega`$. The last blending header carries random bytes in place of that proof, so a message that reached its final hop was discarded there. Reading $`\Omega`$ first, and stopping when it is $`1`$, is the order the two steps require.

## The signature's byte order is stated once

Three documents defined the signature field, and their prose put the payload before the private header while the formula, the reference code and the implementation all put the private header first. Since this change makes that signature the sole authenticator of the private header, the field cannot be stated in two orders: an implementer who signs the payload first round-trips against itself, verifies its own messages at every hop, and cannot verify anyone else's. All four prose sites, in [Message Encapsulation](../message-encapsulation.md) and [Message Formatting](../message-formatting.md), now state it as bytes — the private header followed by the payload, in that order.

## The sender's public header signature covers the private header

Five places stated the signature over the payload alone: the sender's public header in [Message Encapsulation](../message-encapsulation.md#message-encapsulation), and in the [Blend Protocol](../blend-protocol.md) the public header and blending header fields of its message structure, its relaying check and its processing check. Four now cover the private header and the payload, which is what the field's own definition, the reference code and the implementation already did. The processing check is deleted rather than corrected: once the signature covers both, it verifies the same bytes under the same key as decapsulation step 10, and one operation is stated once. A node following it as written discarded every decapsulated message, because the payload-only check fails against a signature over both.

## A layer's signature covers the header as the previous layer left it

[Message Encapsulation](../message-encapsulation.md#message-encapsulation) step 2 named $`\mathbf h_{i-1}`$, the header before the previous layer encrypted it. A node reconstructs $`\mathbf h_{E_{i-1}}`$, so that is the state the signature must cover, and it is what the Appendix verifies at every hop:

```diff
-$`\sigma_{K^{n}_{i-1}}(\mathbf h_{i-1}| \mathbf P_{i-1})`$
+$`\sigma_{K^{n}_{i-1}}(\mathbf h_{E_{i-1}}| \mathbf P_{i-1})`$
```

## Decapsulation names the state it reconstructs

Steps 9 and 10 called the reconstructed header $`\mathbf h_{E_l}`$ and verified $`K^{n}_l`$'s signature against the received $`\mathbf{h|P}`$. A node reconstructs the state layer $`l-1`$ left, and the signature it checks is the one carried in $`\mathbf b_1`$:

```diff
-$`\text{verify\_sig}(\sigma_{K^n_l}(\mathbf{h}_{E_l}| \mathbf{P}_l), \mathbf{h}| \mathbf{P},{K^n_l})`$
+$`\text{verify\_sig}(\sigma_{K^{n}_{l-1}}(\mathbf{h}_{E_{l-1}}| \mathbf{P}_{l-1}) \in \mathbf b_1, \mathbf{h}_{E_{l-1}}| \mathbf{P}_{l-1}, K^{n}_{l-1} \in \mathbf b_1)`$
```

## The flag that marks the last blending header has a domain

$`\Omega`$ was defined as a flag with no stated domain and no rule for any other value. A sender signs every blending header it builds, so a value outside $`\{0, 1\}`$ is authentic, and the previous text treated it as "not last" while an implementation that decodes the field as a boolean discards the message. A sender could therefore set it in the blending header of one chosen hop and learn which software that declared node runs, from whether its own payload completes the path — one message, no observer, and nothing the node can refuse. It links no message and no sender, so it is a probe rather than a loss of unlinkability. The field is now $`0`$ or $`1`$, and decapsulation discards a message carrying any other value before it reads the flag for anything else.

## Two places where a formula and the reference code disagreed

Step 2 of [Message Initialization](../message-encapsulation.md#message-initialization) randomized the private header as $`\text{CSPRBG}(\rho_i)`$ while its code already hashed under a domain, so the formula is now $`\text{CSPRBG}(H_\mathbf{R}(\rho_i))`$ and the Appendix states it the same way in twelve cells. Encapsulation step 5.1.1 stated the innermost blending header's dummy proof of quota both as "random data" and as the exact draw $`\text{CSPRBG}(H_\mathbf{I}(k^n_0))`$. Nothing recomputes that field, so a deviation from the draw is undetectable and the implementation draws its own value; a rule nothing can enforce lets two conformant implementations put different bytes on the wire with nothing to surface it. But the field is not unread either: a node decodes the whole blending header before it can reach $`\Omega`$, and a proof of quota's key nullifier decodes only when it is below the Poseidon2 modulus, which random bytes are with probability $`p/2^{256}`$, about one in five. Either rule therefore loses the payload at the last hop about four times in five, with the same failure as a message not addressed to the node. The requirement is now a key nullifier of $`32`$ random bytes reduced into the field of $`\text{zkhash}`$, with random bytes in place of the proof, which always decodes. Zeros would also decode and are shorter to state, but the field is encrypted only in transit: the last hop decrypts it, so a constant would let that node tell a sender built from this specification from one built on the implementation. That partitions senders by implementation, and the sender is the party this document hides. The rule states reduction rather than a uniform draw because that is what the implementation does, and because reduction and rejection sampling give different distributions — about 29% of residues are a fifth more likely under reduction — so stating the property rather than the method would leave a weaker form of the same distinguisher. The 81% is measured; preferring this over zeros is a judgment about that distinguisher.

## The reference pseudocode derives the keys the formulas specify

The pseudocode passed the shared key itself to `encrypt` and `decrypt` for both the private header and the payload, where the formulas specify $`H_\mathbf{b}(\kappa^{n,l}_l)`$ and $`H_\mathbf{P}(\kappa^{n,l}_l)`$. As written, the first $`|\mathbf b|`$ bytes of the payload key stream equalled the private header's, contradicting the document's own note that domain separation keeps the two apart.

## The Appendix example

The example is rewritten as one table per header state, each row giving a blending header's contents and the key streams applied to it, with the positions. The previous nested $`E`$ chains carried no position and so no longer state the operation. Each decapsulation table is the encapsulation table of the layer below it, which is the property step 10 verifies.

## Chores

- [Message Initialization](../message-encapsulation.md#message-initialization) step 3 used $`i`$ for a position and $`t`$ for a shared key, where step 4 uses $`i`$ for the layer and $`q`$ for the position. Step 3 now follows step 4, which retires the symbol $`t`$, and its range `{ 1+\beta_{max}-h,...,\beta_{max})` opened with a brace and closed with a parenthesis.
- The four domain-separated hash functions each redefined one function `hashds` with a different default domain, and the signature `def hashds(domain=b"...", data: bytes)` does not parse. `hashds` is now defined once, taking the domain as its argument, and each of $`H_{\mathbf N}`$, $`H_\mathbf{I}`$, $`H_\mathbf{b}`$ and $`H_\mathbf{P}`$ names its domain. Every reference code block in the document now parses.
- `encrypt` and `decrypt` in [Notation](../message-encapsulation.md#notation) did not parse: the signature was missing a closing parenthesis and each body had one too many.
- Encapsulation step 6 referred to $`\mathbf b_{m_{max}}`$, a symbol the document does not define.
- `encapsulate` had a stray parenthesis in its `for` statement, signed an undefined `private_part`, joined `private_headers` where the variable is `private_header`, and cleared `is_first` where it reads `is_first_selected`, so every layer was marked as the last.
- `signing_body` joined `private_headers`; `decapsulate` was missing a comma between two arguments of `verify_signature`, and sliced the private header into bytes and then iterated over the bytes rather than the blending headers.
- The reconstructable blending header concatenated a `bool` to `bytes` in two functions.
- `PublicHeader` carried `SIZE` as a bare annotation in its body, which reads as a field rather than a constant. The length is now a constant beside the structure, derived from the field sizes the document already defines, which follows what `BlendingHeader` does and what decapsulation already slices by. [Message Structure](../message-encapsulation.md#message-structure) states the encoding rule once: a structure is its fields in the declared order, each at its stated size.
- `select_nodes` never bound `selection_randomness` and took the node count from an undefined `NUM_NODES`; `derive_shared_keys` named a variable the loop does not bind and used the node's signing key directly as a Diffie-Hellman key instead of its converted key; `encapsulate` serialised the payload inside the loop, so it did not run for $`h \ge 2`$, where the payload is already the bytes the previous layer returned; it now serialises once, before the loop.
- `Header.SIZE` was used in four offsets and defined nowhere, and the message has no header before the public header. The offsets now start at `PublicHeader.SIZE`, which the structure derives from its field sizes as `BlendingHeader.SIZE` does.
- `decapsulate` returned only the reconstructed message, so a caller could not tell a message to release from a payload to process, and releasing the result at the last hop would have sent the payload in clear beside a header identifying the message the node received. It now returns the revealed blending header with the message, which carries the flag and also the key, the proof of quota and the proof of selection that the checks outside this function need.
- The sizings of the reconstructable blending header carried, in their subscripts, properties the lengths do not have: $`|\sigma_{K}(\mathbf P)|`$ named a scope, and $`|\pi^{K}_{Q}|`$ and $`|\pi^{K,k}_{S}|`$ named keys, the second in a form the document does not define. A length belongs to the scheme, not to the key or to what is covered, so these now read $`|\sigma|`$, $`|\pi_{Q}|`$ and $`|\pi_{S}|`$. The signature sizings were also the last places in the document naming the signature over the payload alone, and so the first a reader checking the scope would find.
- The note claiming that domain separation preserves "the uniqueness of the key stream" is removed. It stated a consequence rather than a rule, and what keeps a layer's blending headers apart is the position slicing.
- Processing restated three checks that decapsulation performs and discards on — a signature, a proof of quota and a proof of selection — so all three are removed from it, leaving the nullifier cache entry, which decapsulation does not make. The generator is named `CSPRBG` throughout, where the [Blend Protocol](../blend-protocol.md) called it `CSPRNG` in three places.
- The Appendix abbreviated a key stream as $`\mathbf s_p`$ and called its subscript a position, where [Notation](../message-encapsulation.md#notation) writes a position as $`j`$, and the document has used $`p^m`$ for a node's private key since before this change. The Appendix now writes $`\mathbf s_j`$, and encapsulation step 5.1.1 names the field of $`\text{zkhash}`$ in place of a bare $`p`$, so each symbol carries one quantity.
- `PROOF_OF_QUOTA_SIZE` stated $`160`$ as a literal beside the `KEY_NULLIFIER_SIZE` and `PROOF_SIZE` it is the sum of, and `encapsulate` inlined the reduction that `modular_bytes` already defines. The size is now composed from its two parts, and the nullifier is drawn with `modular_bytes`. Step 5.1.1 states the rule alone; why the draw is reduced is in this document.

# Implementation

- [ ]  Derive one key stream of `BlendingHeader.SIZE * (ENCAPSULATION_COUNT + 1)` bytes per layer and encrypt the private header with its first `|h|` bytes
- [ ]  Encrypt the blending header reconstructed during decapsulation with the key stream of position `ENCAPSULATION_COUNT + 1`
- [ ]  Make the reconstructable pre-encryption position-aware, applying each layer's key stream at the position the blending header occupies at that layer
- [ ]  Fill the reconstructable blending headers so position `ENCAPSULATION_COUNT - i + 1` holds the one built from the i-th shared key
- [ ]  Read `is_last` before verifying the first blending header's proof of quota
- [ ]  Sign and verify the public header signature over the private header and the payload, in the sender and in relaying
- [ ]  Verify the blending header's own signature against the reconstructed header rather than the received one
- [ ]  Sign the header as the previous layer left it, and derive the private header and payload keys by domain-separated hash
- [ ]  Add a test that a message encapsulated `h` times decapsulates for every `h` from 1 to `ENCAPSULATION_COUNT`, asserting the layer signature verifies at every hop
- [ ]  Add a test that the exclusive-or of two received blending headers never equals the exclusive-or of the corresponding released ones
- [ ]  Add a test that a message is not discarded at its final hop
- [ ]  Take the key stream bytes at the specified offsets. A single stateful ChaCha20 generator filled one blending header at a time advances by whole 32-bit words, which places the positions at multiples of 292 rather than 289 bytes; it round-trips against itself, so only a test vector catches it, and the last position then runs 9 bytes past a correctly sized buffer, which a length assertion catches
- [ ]  Make every length and range check in the reference code a real check. All eleven are written as assertions, which an interpreter can be told to strip. With them stripped, a header signed as if it were full is still refused at the first hop's signature, but a sender that signs the short form is refused by no check in the reference code; the length rule of decapsulation step 2 is what discards it
- [ ]  Add or extend tests / test vectors that exercise the change
- [ ]  Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Message Encapsulation](../message-encapsulation.md) | Modified | Private header encryption, the reconstructable pre-encryption, the decapsulation check order, the signature scope, the reference pseudocode, and the Appendix example |
| [Message Formatting](../message-formatting.md) | Modified | The byte order of the public header and blending header signature fields |
| [Blend Protocol](../blend-protocol.md) | Modified | The signature over the private header in the message structure and in the relaying check, which public header a blending token reads, the removal of three checks that decapsulation performs, the public header's size in the overhead calculation, and the generator's name |
