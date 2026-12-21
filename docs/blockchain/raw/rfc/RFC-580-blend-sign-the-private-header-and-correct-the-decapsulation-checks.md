# [RFC] Blend: Sign the private header, and correct the decapsulation checks

**Motivation and proposal:** [PR #580](https://github.com/logos-co/logos-lips/pull/580)

## Change log

| **Revision** | **Description** | **Date** |
| --- | --- | --- |
| v1 | Initial RFC | 2026-12-02 |
| v2 | Master merged: the public header keeps no version field, the overhead calculation keeps master's 256-byte public header and 18,190-byte payload, and the rows become Blend 1.10.0, Message Encapsulation 1.5.0 and Message Formatting 1.2.0. | 2026-12-02 |
| v3 | `PublicHeader.SIZE` drops the version byte the master merge removed, so it is 256 bytes, and the Blend Protocol no longer claims an overhead correction. Decapsulation step 3 drops its closing sentence, which said a failed message is discarded, against Processing's release of a message whose next layer is not for the node. | 2026-12-11 |
| v4 | Master merged: the Message Encapsulation row becomes 1.6.0. | 2026-12-14 |
| v5 | Notation no longer states its own signature verification rule: signatures are verified as the EdDSA section of Common Cryptographic Components states for every node, which accepts a key of mixed order. The dummy key nullifier is drawn with `FiniteField` modulo $`p`$, as Mantle writes it, in place of `modular_bytes` and a `FIELD_MODULUS` no other document names. | 2026-12-15 |
| v6 | Master merged: the Blend Protocol row becomes 1.13.0, relaying check 6 keeps master's wording, which an earlier merge had reverted, and the proof of selection step that master reworded in Processing is still removed. | 2026-12-21 |
| v7 | Common Cryptographic Components requires every Ed25519 public key a structure carries, and the key of every EdDSA verification, to be of order $`\ell`$, but for the Genesis null key, so a key of mixed order is refused everywhere, in Blend and in every other structure. | 2026-12-21 |

## Reviewer Orientation

Read the PR's Motivation first; it states the two defects being closed.

| # | Priority | Document / Change | What to look for |
| --- | --- | --- | --- |
| 1 | Critical | **Start here** — [Message Encapsulation](../message-encapsulation.md#message-decapsulation) | the order of the checks in decapsulation step 3, and that every later step runs at the last hop |
| 2 | High | [Common Cryptographic Components](../common-cryptographic-components.md#eddsa) | check 2 of EdDSA verification and the public key rule: every Ed25519 public key is of order $`\ell`$, but for the Genesis null key. It applies to every key, not only Blend's |
| 3 | High | [Blend Protocol](../blend-protocol.md) | the signature over the private header in three places, and the checks removed from Processing because decapsulation performs them |
| 4 | Medium | [Message Formatting](../message-formatting.md) | the byte order of the two signature fields only |

# Discussion

## Why these corrections are one change

Each one answers the same question: what does a node know to be authentic when it strips a layer. The signature's scope and byte order decide what the signature covers; the step order decides what is checked before the message is released; the last flag's domain and the dummy proof of quota decide whether the last hop can read the field the step order now depends on. They are stated in the same steps and the same reference functions, and correcting one without the others leaves a node verifying a state it cannot reconstruct.

## Why the last hop runs every step

Decapsulation stopped at the $`\Omega`$ check, which sat before the step that decrypts the payload, so a node reading the text literally released a payload still encrypted under its own layer key, and no node ever reconstructed $`\mathbf h_{E_0}`$ or verified the sender's innermost signature.

The alternative was to stop building that blending header at all and fill only layers $`2`$ to $`h`$. The two are equal in security: the position it occupies never leaves the sender under either rule, and the wire bytes do not differ outside encrypted signature fields. Running every step was chosen because the implementation and the reference `decapsulate` already do it, and it costs one line against changes to the fill rule, the last worked table and the implementation. It does not make a node's work identical at every position, because the last hop still skips the proof of quota, which is the dominant cost.

## Why the dummy proof of quota is drawn from the field

Encapsulation step 5.1.1 stated the innermost blending header's dummy proof of quota both as "random data" and as the exact draw $`\text{CSPRBG}(H_\mathbf{I}(k^n_0))`$. Nothing recomputes that field, so a deviation from the draw is undetectable and the implementation draws its own value; a rule nothing can enforce lets two conformant implementations put different bytes on the wire with nothing to surface it. But the field is not unread either: a node decodes the whole blending header before it can reach $`\Omega`$, and a proof of quota's key nullifier decodes only when it is below the Poseidon2 modulus, which random bytes are with probability $`p/2^{256}`$, about one in five. Either rule therefore loses the payload at the last hop about four times in five, with the same failure as a message not addressed to the node.

Zeros would also decode and are shorter to state, but the field is encrypted only in transit: the last hop decrypts it, so a constant would let that node tell a sender built from this specification from one built on the implementation. That partitions senders by implementation, and the sender is the party this document hides. The rule states reduction rather than a uniform draw because that is what the implementation does, and because reduction and rejection sampling give different distributions — about 29% of residues are a fifth more likely under reduction — so stating the property rather than the method would leave a weaker form of the same distinguisher. The 81% is measured; preferring this over zeros is a judgment about that distinguisher.

## Why a public key must be of prime order

Whoever knows the secret key of a key $`K`$ of order $`\ell`$ can also sign under $`K + T`$ for each of the seven points $`T`$ of small order other than the neutral element, after as many attempts at the nonce, on average, as the order of $`T`$. Each of these keys has its own 32-byte encoding and gives a node the same X25519 shared key as $`K`$. Refusing every key not of order $`\ell`$ refuses all seven. The rule is stated in Common Cryptographic Components rather than in Blend, so that every signature applies the same check. It covers every key a structure carries, not only a key under a signature, so a node can refuse a key when it decodes it, as it already did for a key of small order. A node that applied it alone would refuse transactions that every other node accepts. $`-K`$ also gives the same shared key and is of order $`\ell`$, so this rule does not refuse it.

## Compatibility

No field is added and none changes size. A node that verifies the signature over the payload alone and a node that verifies it over the private header and the payload cannot accept each other's messages, so this is a breaking change to the authenticated bytes. A node that refuses a key of mixed order and one that accepts it also disagree on every signature under such a key, in transactions as well as in Blend. Bedrock is pre-genesis, so no migration path is required.

# Details

## Every Ed25519 public key is of prime order

[Common Cryptographic Components](../common-cryptographic-components.md#eddsa) defines a point of order $`\ell`$, and check 2 of verification requires the public key to be one:

```diff
-  2. $`\underline{A}`$ and $`\underline{R}`$ decode to points $`A`$ and $`R`$, neither of small order;
+  2. $`\underline{A}`$ decodes to a point $`A`$ of order $`\ell`$, and $`\underline{R}`$ to a point $`R`$ not of small order;
```

The sentence that let a key of mixed order pass is removed, and the implementation note adds the torsion check of $`A`$ to `verify_strict`. A new entry states the same rule for every Ed25519 public key a structure carries, with one exception: the null key of the Genesis block, the 32 zero bytes. The security consideration on small-order keys now covers every key not of order $`\ell`$.

## The sender's public header signature covers the private header

Five places stated the signature over the payload alone: the sender's public header in [Message Encapsulation](../message-encapsulation.md#message-encapsulation), and in the [Blend Protocol](../blend-protocol.md) the public header and blending header fields of its message structure, its relaying check and its processing check. Four now cover the private header and the payload, which is what the field's own definition, the reference code and the implementation already did. The processing check is deleted rather than corrected: once the signature covers both, it verifies the same bytes under the same key as decapsulation step 10, and one operation is stated once. A node following it as written discarded every decapsulated message, because the payload-only check fails against a signature over both.

## The signature's byte order is stated once

Three documents defined the signature field, and their prose put the payload before the private header while the formula, the reference code and the implementation all put the private header first. Since the key stream change makes that signature the sole authenticator of the private header, the field cannot be stated in two orders: an implementer who signs the payload first round-trips against itself, verifies its own messages at every hop, and cannot verify anyone else's. All four prose sites, in [Message Encapsulation](../message-encapsulation.md) and [Message Formatting](../message-formatting.md), now state it as bytes — the private header followed by the payload, in that order.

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

## The last hop runs every step

[Message Decapsulation](../message-encapsulation.md#message-decapsulation) step 3 stopped at $`\Omega = 1`$, before the step that decrypts the payload. $`\Omega`$ now gates only the proof of quota, which the last blending header does not carry, and step 12 decides the disposition once the signature has been verified:

```diff
-    3. If $`\Omega \in \mathbf b_1`$ equals $`1`$, then stop processing the message and process the payload.
-    4. If the proof $`\pi^{K^{n}_l,l}_{Q} \in \mathbf b_1`$ is incorrect, discard the message.
+    3. If $`\Omega \in \mathbf b_1`$ is neither $`0`$ nor $`1`$, discard the message.
+    4. If $`\Omega \in \mathbf b_1`$ equals $`0`$ and the proof $`\pi^{K^{n}_{l-1}}_{Q} \in \mathbf b_1`$ is incorrect, discard the message.
```

Step 3.1's gloss, that the check is whether the node index corresponds to the key in the public header, named the wrong relation and admitted a substituted proof of quota. It now states that the proof of selection is verified in full, including the equality of the nullifier derived from its selection randomness with the nullifier of the proof of quota in the public header. That equality, and not a binding to the key, is what refuses a substituted proof of quota.

Step 3.2 now states that a key enters the set of seen keys once the message is accepted, not when it is looked up, so a replayed proof of quota cannot claim a key and suppress the genuine message.

## A private header of the wrong length is discarded

Decapsulation step 2 states the rule: if fewer than $`|\mathbf h|`$ bytes follow the public header, discard the message. It is load-bearing rather than belt-and-braces. With the reference code's length assertions stripped, a sender that signs a short private header is decapsulated 10 times in 10 without the rule and discarded 10 times in 10 with it. The message total is not covered here, and is raised in the second RFC stacked on this one.

## The flag that marks the last blending header has a domain

$`\Omega`$ was defined as a flag with no stated domain and no rule for any other value. A sender signs every blending header it builds, so a value outside $`\{0, 1\}`$ is authentic, and the previous text treated it as "not last" while an implementation that decodes the field as a boolean discards the message. A sender could therefore set it in the blending header of one chosen hop and learn which software that declared node runs, from whether its own payload completes the path — one message, no observer, and nothing the node can refuse. It links no message and no sender, so it is a probe rather than a loss of unlinkability. The field is now $`0`$ or $`1`$, and decapsulation discards a message carrying any other value before it reads the flag for anything else.

## The dummy proof of quota decodes

Encapsulation step 5.1.1 states the rule alone: a key nullifier of $`32`$ random bytes reduced into the field of $`\text{zkhash}`$, with random bytes in place of the proof. The reasoning is in the Discussion above. The reference code draws it with `FiniteField` modulo $`p`$, as Mantle reduces into that field, and the two sizes it is composed of, `KEY_NULLIFIER_SIZE` and `PROOF_SIZE`, replace the literal `160`.

## The public header's length is stated from its fields

The reference code slices the message at `PublicHeader.SIZE`, which no class defined. It is now `KEY_SIZE + PROOF_OF_QUOTA_SIZE + SIGNATURE_SIZE`, which is 256 bytes, the size the [Blend Protocol](../blend-protocol.md)'s overhead note already uses. One byte of frame shift makes every blending header decrypt to noise, which surfaces as nobody ever being the recipient, so a reader needs the length to know where the private header starts.

## Processing does not repeat decapsulation's checks

[Processing](../blend-protocol.md#processing) and the Blend Protocol's overview each restated three checks that decapsulation performs and discards on — a signature, a proof of quota and a proof of selection. All three are removed from both, leaving the nullifier cache entry, which decapsulation does not make. The blending token is stated to take the proof of quota from the public header of the message as it was received, which is the header the node verified.

# Implementation

- [ ]  Sign and verify the public header signature over the private header and the payload, in the sender and in relaying
- [ ]  Verify the blending header's own signature against the reconstructed header rather than the received one
- [ ]  Sign the header as the previous layer left it
- [ ]  Read `is_last` before verifying the first blending header's proof of quota, and refuse a value outside `{0, 1}`
- [ ]  Discard a message whose private header is shorter than `|h|`
- [ ]  Draw the dummy key nullifier as 32 random bytes reduced modulo the BN254 scalar field, with random bytes in place of the proof
- [ ]  Record a seen key only once the message is accepted
- [ ]  Remove the processing checks that decapsulation performs, keeping the nullifier cache entry
- [ ]  Add a test that a message is not discarded at its final hop
- [ ]  Add a test that a message signed over the payload alone is refused at the first hop
- [ ]  Add or extend test vectors that exercise the change
- [ ]  Refuse an Ed25519 public key that is not torsion-free, in the key type beside the small-order check and in signature verification
- [ ]  Add a test that a key of mixed order is refused, including one under which `verify_strict` accepts a signature
- [ ]  Verify the implementation matches this specification

# Affected Specifications

| Specification | Status | Note |
| --- | --- | --- |
| [Message Encapsulation](../message-encapsulation.md) | Modified | The signature's scope and the state it covers, the decapsulation check order and the steps the last hop runs, the private header's length rule, the last flag's domain, the dummy proof of quota, and the public header's length |
| [Blend Protocol](../blend-protocol.md) | Modified | The signature over the private header in the message structure and in the relaying check, which public header a blending token reads, and the removal of three checks that decapsulation performs |
| [Message Formatting](../message-formatting.md) | Modified | The byte order of the public header and blending header signature fields |
| [Common Cryptographic Components](../common-cryptographic-components.md) | Modified | Every Ed25519 public key, and the key of every EdDSA verification, is of order $`\ell`$, but for the Genesis null key |
