# [RFC] Blend: Encrypt the private header with one key stream

**Motivation and proposal:** [PR #578](https://github.com/logos-co/logos-lips/pull/578)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-01 |
| v2 | Reduced to the key stream change. The signature's scope and byte order, the decapsulation check order, the dummy proof of quota, the reference pseudocode corrections and the findings raised while reviewing moved to the two follow-up RFCs stacked on this one | 2026-12-02 |
| v3 | Master merged: the private header is sliced from `PublicHeader.SIZE`, and the revision row becomes 1.4.0. | 2026-12-02 |
| v4 | Master merged: the revision row becomes 1.5.0. | 2026-12-14 |
| v5 | The Appendix gains a header key stream test vector | 2026-12-14 |

## Reviewer Orientation

Read the PR's Motivation first; it states the attack being closed.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here** — [Message Encapsulation](../message-encapsulation.md) | the reconstructable pre-encryption in [Message Initialization](../message-encapsulation.md#message-initialization) step 4, checked against the Appendix tables: an error there surfaces as a signature failure several hops later, and each table must equal the one a layer below it |
| 2 | Important | [Message Encapsulation](../message-encapsulation.md), Appendix test vector | recompute $`\kappa`$ from the two seeds with `derive_x25519`, then the $`289`$ bytes: the BLAKE2b-256 digest of `b"BlendHeader"` followed by $`\kappa`$ seeds ChaCha20, the nonce is zero, and the slice is the bytes $`[867,~1156)`$ |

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

The argument holds by the definition of the signature field. Several other places state that signature over the payload alone, which is a defect of its own; the first follow-up RFC stacked on this one corrects them.

## Compatibility

No field is added and none changes size, so the wire format and the message length are untouched. The change alters which key stream bytes cover which blending header, so an implementation of the previous text and an implementation of this one cannot decapsulate each other's messages. Bedrock is pre-genesis, so no migration path is required.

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

The superseded text applied $`\kappa^{n,l_1}_1`$ through $`\kappa^{n,l_i}_i`$ with no position, which is what position-independent key streams reduce to.

## The reconstructable blending headers are filled in the order the formulas give

Position $`\beta_{max}-i+1`$ holds the blending header built from the $`i`$-th shared key, which is what step 3 states. The reference function assigned the list in the opposite order, so position $`\beta_{max}-h+1`$ held the first key's blending header. Under position-aware pre-encryption the mismatch fails the layer signature for $`h \ge 2`$, 0 of 60 against 60 of 60 once corrected:

```diff
-        private_header[-num_layers:] = pseudo_random_blending_headers
+        private_header[-len(shared_keys):] = list(reversed(pseudo_random_blending_headers))
```

## The reference code is the cipher the formulas specify

`encrypt` and `decrypt` took a key and hashed it under a `b"BlendEncapsulation"` domain that neither the notation nor any implementation defines, then ran the generator again. Every call therefore seeded twice, and a call that passes a key stream slice would encrypt under a hash of the slice rather than under the slice. Both streams also seeded on the same domain, so the first $`|\mathbf b|`$ bytes of the payload's key stream equalled the private header's. The helpers now take a key stream, and the two streams are seeded once, as $`H_\mathbf{b}(\kappa^{n,l}_l)`$ and $`H_\mathbf{P}(\kappa^{n,l}_l)`$:

```diff
-def encrypt(data: bytes, key: bytes) -> bytes:
-    return xor(data, pseudo_random(b"BlendEncapsulation", key, len(data)))
+def encrypt(data: bytes, keystream: bytes) -> bytes:
+    assert len(keystream) == len(data)
+    return xor(data, keystream)
```

## The Appendix example

The example is rewritten as one table per header state, each row giving a blending header's contents and the key streams applied to it, with the positions. The previous nested $`E`$ chains carried no position and so no longer state the operation. Each decapsulation table is the encapsulation table of the layer below it.

## The header key stream test vector

The Appendix states one slice of the key stream: position $`\beta_{max}+1`$ of a $`\beta_{max}=3`$ stream. That is the position the offset arithmetic gets wrong. A generator restarted for each blending header returns the bytes of position $`1`$ instead. A single stateful generator that advances by whole 32-bit words returns the bytes $`[876,~1165)`$, which differ from the specified slice in $`288`$ of its $`289`$ bytes. Both round-trip against themselves, so no encapsulation and decapsulation test separates them from the specified stream.

The vector starts from two Ed25519 seeds and states $`\kappa`$ on the way, so a mismatch shows whether the key derivation or the key stream is wrong. The value is cross-checked against the node, against a standard-library implementation of the primitives checked against RFC 8032 and RFC 7748, and against libsodium's Ed25519 to X25519 conversion.

## Chores

These are lines the change rewrites, so they could not be left as they were:

- `encrypt` and `decrypt` in [Notation](../message-encapsulation.md#notation) did not parse: the signature was missing a closing parenthesis and each body had one too many. Both are replaced by the key-stream form above.
- `fill_last_blending_headers` assigned through an undefined `num_layers`, on the line whose fill order this change corrects.
- The reconstructable blending header concatenated a `bool` to `bytes` in `decapsulate`, on the line whose key stream this change changes.
- `BlendingHeader.SIZE` is stated beside the structure, derived from the field sizes the document already defines. The key stream is sliced by it, and three reference functions already used it undefined.

# Implementation

- [ ]  Derive one key stream of `BlendingHeader.SIZE * (ENCAPSULATION_COUNT + 1)` bytes per layer and encrypt the private header with its first `|h|` bytes
- [ ]  Encrypt the blending header reconstructed during decapsulation with the key stream of position `ENCAPSULATION_COUNT + 1`
- [ ]  Make the reconstructable pre-encryption position-aware, applying each layer's key stream at the position the blending header occupies at that layer
- [ ]  Fill the reconstructable blending headers so position `ENCAPSULATION_COUNT - i + 1` holds the one built from the i-th shared key
- [ ]  Derive the private header and payload key streams by domain-separated hash, as $`H_\mathbf{b}(\kappa)`$ and $`H_\mathbf{P}(\kappa)`$
- [ ]  Take the key stream bytes at the specified offsets. A single stateful ChaCha20 generator filled one blending header at a time advances by whole 32-bit words, which places the positions at multiples of 292 rather than 289 bytes; it round-trips against itself, so only a test vector catches it, and the last position then runs 9 bytes past a correctly sized buffer, which a length assertion catches
- [ ]  Add a test that a message encapsulated `h` times decapsulates for every `h` from 1 to `ENCAPSULATION_COUNT`, asserting the layer signature verifies at every hop
- [ ]  Add a test that the exclusive-or of two received blending headers never equals the exclusive-or of the corresponding released ones
- [ ]  Check the key stream against the test vector in the Appendix
- [ ]  Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Message Encapsulation](../message-encapsulation.md) | Modified | The private header's encryption, the key stream of a position, the reconstructable pre-encryption, the reference cipher, and the Appendix example and test vector |
