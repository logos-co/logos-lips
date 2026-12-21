# MESSAGE-ENCAPSULATION-MECHANISM

| Field | Value |
| --- | --- |
| Name | Message Encapsulation Mechanism |
| Slug | 91 |
| Status | raw |
| Category | Standards Track |
| Editor | Marcin Pawlowski <marcin@logos.co> |
| Contributors | Youngjoon Lee <youngjoon@logos.co>, Alexander Mozeika <alexander.mozeika@logos.co>, Mehmet Gonen <mehmet@logos.co>, Álvaro Castro-Castilla <alvaro@logos.co>, Daniel Kashepava <danielkashepava@logos.co>, Daniel Sanchez Quiros <danielsq@logos.co>, Filip Dimitrijevic <filip@logos.co> |

<!-- timeline:start -->

## Timeline

- **2026-05-27** — [`b7602ed`](https://github.com/logos-co/logos-lips/blob/b7602ed8a225d41ca0bfaaa432524dc84d2ded7e/docs/blockchain/raw/message-encapsulation.md) — chore: move blockchain specs from notion to github
- **2026-05-18** — [`58b5698`](https://github.com/logos-co/logos-lips/blob/58b56988429f4d69a9e10a9fc118725e229e37c5/docs/blockchain/raw/message-encapsulation.md) — chore(blockchain): migrate contributor emails to @logos.co (#338)
- **2026-01-19** — [`f24e567`](https://github.com/logos-co/logos-lips/blob/f24e567d0b1e10c178bfa0c133495fe83b969b76/docs/blockchain/raw/message-encapsulation.md) — Chore/updates mdbook (#262)
- **2026-01-16** — [`89f2ea8`](https://github.com/logos-co/logos-lips/blob/89f2ea89fc1d69ab238b63c7e6fb9e4203fd8529/docs/blockchain/raw/message-encapsulation.md) — Chore/mdbook updates (#258)

<!-- timeline:end -->

# Revision History

| **Version** | **Changes** | **Date** |
| --- | --- | --- |
| 1.0.0 | Initial revision. | 2026-04-09 |
| 1.0.1 | [RFC] Remove Concept of a Session | 2026-06-22 |
| 1.1.0 | [RFC] Replace the BLAKE2b-Based PRNG with ChaCha20 (ChaCha20Rng) | 2026-08-28 |
| 1.2.0 | Add the proof of work case to the Proof of Quota generation procedure | 2026-08-31 |
| 1.2.1 | Retrieve the aged eligible root of the Proof of Leadership for the Proof of Quota | 2026-10-07 |
| 1.3.0 | Removed the `version` field from the public header ([Bedrock Eras](bedrock-eras.md)), and set `PAYLOAD_BODY_SIZE` to `Max_Body_Length`. | 2026-10-20 |
| 1.4.0 | Fill the epoch's first and last slots in the Proof of Quota public values, and `pol_sl` with a slot of the epoch in the core and proof of work cases | 2026-11-10 |
| 1.4.1 | The sender derives the X25519 public key of each selected node from its NSK public key with `derive_x25519` | 2026-12-03 |
| 1.4.2 | The nodes a node index selects are in the order of the list of core nodes of the Blend Protocol | 2026-12-01 |
| 1.4.3 | `PAYLOAD_BODY_SIZE` is 17757 bytes at the reference limits, following the addition of the `schedule_fingerprint` header field ([Block Construction, Validation and Execution](bedrock-block-construction.md)). | 2026-12-15 |
| 1.5.0 | Encrypt the private header with one key stream, sliced by blending header position | 2026-12-21 |
| 1.6.0 | Covered the private header in the public header and blending header signatures and stated their byte order, and corrected the order and the scope of the decapsulation checks | 2026-12-21 |
| 1.6.1 | Corrected the reference pseudocode, and gave each symbol one quantity | 2026-12-21 |
| 1.7.0 | Derived the shared key of a layer from an X-Wing encapsulation to the KEM key of the node, in place of X25519 between keys converted from Ed25519, carried the ciphertext as the last field of the blending header, and added a test vector of the layer key | 2026-12-21 |

# Introduction

The message encapsulation mechanism is part of the Blend Protocol and it describes the cryptographic operations necessary for building and processing messages by a Blend node.

This document is part of the [Formatting](blend-protocol.md#formatting) section. Please read through that document to better understand the context of the encapsulation mechanism and constructions used here.

# Overview

The Message Encapsulation Mechanism is a core component of the Blend Protocol that ensures privacy and security during node-to-node message transmission. By implementing multiple encryption layers and cryptographic operations, this mechanism keeps messages confidential while concealing their origins.

The encapsulation process includes:

- Building a multi-layered structure with public headers, private headers, and encrypted payloads
- Using cryptographic keys and proofs for layer security and authentication
- Applying verifiable random node selection for message routing
- Using shared key derivation for secure inter-node communication

This document outlines the cryptographic notation, data structures, and algorithms essential to the encapsulation process, providing a complete specification for implementing this mechanism within the Blend Protocol.

## Notation

- $`\mathbf K^{n}_h = \{(K^{n}_{0}, k^{n}_{0}, \pi_{Q}^{K_{0}^{n}}),...,(K^{n}_{h-1}, k^{n}_{h-1}, \pi_{Q}^{K_{h-1}^{n}}) \}`$ is a collection of $`h`$ key pairs for a node $`n`$ with proofs of quota, where $`K_{i}^{n}`$ is the $`i`$-th public key and $`k_{i}^{n}`$ is its corresponding private key, and $`\pi_{Q}^{K_{i}^{n}}`$ is its proof of quota.
  ```python
  Ed25519PublicKey = bytes
  Ed25519PrivateKey = bytes
  KEY_SIZE = 32
  KEY_NULLIFIER_SIZE = 32
  PROOF_SIZE = 128
  PROOF_OF_QUOTA_SIZE = KEY_NULLIFIER_SIZE + PROOF_SIZE


  class KeyPair:
      signing_public_key: Ed25519PublicKey
      signing_private_key: Ed25519PrivateKey
      proof_of_quota: ProofOfQuota

  class ProofOfQuota:
      key_nullifier: zkhash
      proof: bytes
  ```

  For more information about key generation mechanism please refer to [Key Types and Generation](key-types-and-generation.md).

  For more information about proof of quota please refer to [Proof of Quota](blend-protocol.md#proof-of-quota).

- $`P^n`$ is the KEM key of the node $`n`$, an [X-Wing](common-cryptographic-components.md#x-wing) encapsulation key, which is globally accessible using the Service Declaration Protocol (SDP) as `kem_key`. $`p^n`$ is its decapsulation key.
  ```python
  KEM_KEY_SIZE = 1216
  KEM_CIPHERTEXT_SIZE = 1120

  KemKey = bytes  # KEM_KEY_SIZE
  KemDecapsulationKey = bytes  # 32 bytes
  KemCiphertext = bytes  # KEM_CIPHERTEXT_SIZE
  ```

  For more information about Service Declaration Protocol please refer to [Service Declaration Protocol](bedrock-service-declaration-protocol.md).

- $`\mathcal{N} = \text{SDP}(e)`$ is the set of nodes globally accessible using the SDP, indexed in the order of the [list of core nodes](blend-protocol.md#notation).

- $`N =|\mathcal{N}|`$ is the number of nodes globally accessible using the SDP.
- $`\mathbf c^{n,m}_{i}`$ is the X-Wing ciphertext of the $`i`$-th layer and $`\kappa^{n,m}_{i}`$ is the shared key of that layer, between node $`n`$ and node $`m`$. The node $`n`$ computes $`(z, \mathbf c^{n,m}_{i}) = \text{Encapsulate}(P^{m})`$, the node $`m`$ computes $`z = \text{Decapsulate}(\mathbf c^{n,m}_{i}, p^{m})`$, and both derive $`\kappa^{n,m}_{i} = H_{\mathbf K}(z | K^{n}_{i})`$. $`z`$ is the 32-byte shared secret of X-Wing, and $`|\mathbf c|`$ is `KEM_CIPHERTEXT_SIZE`.
  ```python
  SharedKey = bytes  # KEY_SIZE
  ```

- $`\pi^{K^{n}_{l},m}_{S}`$ is the proof of selection of the public key $`K^{n}_l`$ to the node index $`m`$ from a set of all nodes $`\mathcal N`$.
  ```python
  ProofOfSelection = bytes
  PROOF_OF_SELECTION_SIZE = 32
  ```

  For more information about the proof of selection, please refer to [Proof of Selection](blend-protocol.md#proof-of-selection).

- $`H_{\mathbf N}()`$ is [Hash](common-cryptographic-components.md#blake2bgeneral-purpose-hashing) with the domain separation tag `b"BlendNode"`, dedicated to the node index selection.

- $`H_\mathbf{I}()`$ is [Hash](common-cryptographic-components.md#blake2bgeneral-purpose-hashing) with the domain separation tag `b"BlendInitialization"`, dedicated to the initialization of the blend header.

- $`H_\mathbf{b}()`$ is [Hash](common-cryptographic-components.md#blake2bgeneral-purpose-hashing) with the domain separation tag `b"BlendHeader"`, dedicated to the blend header encryption operations.

- $`H_\mathbf{P}()`$ is [Hash](common-cryptographic-components.md#blake2bgeneral-purpose-hashing) with the domain separation tag `b"BlendPayload"`, dedicated to the payload encryption operations.

- $`H_\mathbf{R}()`$ is [Hash](common-cryptographic-components.md#blake2bgeneral-purpose-hashing) with the domain separation tag `b"BlendRandom"`, dedicated to the randomization of a private header.

- $`H_\mathbf{K}()`$ is [Hash](common-cryptographic-components.md#blake2bgeneral-purpose-hashing) with the domain separation tag `b"BlendLayerKey"`, dedicated to the derivation of the shared key of a layer.
  ```python
  def layer_key(shared_secret: bytes, signing_public_key: Ed25519PublicKey) -> SharedKey:
      return Blake2b.hash256(b"BlendLayerKey" + shared_secret + signing_public_key)
  ```

- $`\beta_{max}`$ is the maximal number of blending headers in the private header ([Global Parameters](blend-protocol.md#global-parameters)).
  ```python
  ENCAPSULATION_COUNT: int
  ```

- $`\text {CSPRBG}()`$ is a generalized cryptographically secure pseudo-random bytes generator, it is implemented as [ChaCha20-Based PRNG Construction](common-cryptographic-components.md#chacha20-based-prng-construction).
- $`\text {CSPRBG}()_{x}`$ is a cryptographically secure pseudo-random bytes generator whose output is restricted to $`x`$ bytes, it is implemented as [ChaCha20-Based PRNG Construction](common-cryptographic-components.md#chacha20-based-prng-construction).
  ```python
  def pseudo_random(domain: bytes, key: bytes, size: int) -> bytes:
      rand = ChaCha20Rng.from_seed(Blake2b.hash256(domain + key)).generate(size)
      assert len(rand) == size
      return rand
  ```

  The $`\text {CSPRBG}`$ seed is exactly 32 bytes: the domain-separated hash functions above return 32-byte digests, which are used directly as the seed.

  Every $`\text {CSPRBG}`$ invocation in this specification generates at most a message-sized output, so the interoperability note of the [ChaCha20-Based PRNG Construction](common-cryptographic-components.md#chacha20-based-prng-construction) applies: an RFC 8439 (IETF) ChaCha20 with a zero nonce is byte-for-byte compatible.

- $`|t|`$ returns the length of the $`t`$ expressed in bytes.
- $`\oplus`$ is a XOR operation.
  ```python
  def xor(a: bytes, b: bytes) -> bytes:
      assert len(a) == len(b)
      return bytes(x ^ y for x, y in zip(a, b))
  ```

- $`\text {CSPRBG}(k)_{[a,b)}`$ is the bytes $`a`$ to $`b-1`$ of the generator output, counting from zero.
- $`\mathbf S(k)`$ is the key stream of a layer over the blending headers: $`\text {CSPRBG}(k)`$ with the bytes $`[|\mathbf b|-|\mathbf c|,~ |\mathbf b|)`$ replaced by zeros. These bytes are the ciphertext of the blending header at position $`1`$. The layer does not encrypt it, because the node reads it to derive the key.
- $`\mathbf s_j(k) = \mathbf S(k)_{[(j-1)\cdot|\mathbf b|,~ j\cdot|\mathbf b|)}`$ is the key stream of the blending header at position $`j`$, for $`j \in \{ 1,...,\beta_{max}+1 \}`$. Positions $`1`$ to $`\beta_{max}`$ are the blending headers of a private header, and position $`\beta_{max}+1`$ is a blending header reconstructed during decapsulation. One key stream of $`(\beta_{max}+1) \cdot |\mathbf b|`$ bytes covers all of them, of which the private header is the first $`|\mathbf h| = \beta_{max} \cdot |\mathbf b|`$.
  ```python
  def header_keystream(shared_key: bytes) -> bytes:
      stream = pseudo_random(
          b"BlendHeader", shared_key, BlendingHeader.SIZE * (ENCAPSULATION_COUNT + 1)
      )
      # The layer does not encrypt the ciphertext of the blending header at position 1.
      start = BlendingHeader.SIZE - KEM_CIPHERTEXT_SIZE
      return stream[:start] + bytes(KEM_CIPHERTEXT_SIZE) + stream[BlendingHeader.SIZE :]

  def keystream_at(stream: bytes, position: int) -> bytes:
      assert 1 <= position <= ENCAPSULATION_COUNT + 1
      return stream[(position - 1) * BlendingHeader.SIZE : position * BlendingHeader.SIZE]
  ```

- $`E_{k}(x)=D_{k}(x)=\text{CSPRBG}(k) \oplus x`$ encrypts and decrypts the payload $`x`$ under the key stream of the secret $`k`$. One operation serves both, because the exclusive-or is its own inverse.
  ```python
  def encrypt(data: bytes, keystream: bytes) -> bytes:
      assert len(keystream) == len(data)
      return xor(data, keystream)

  decrypt = encrypt
  ```

# Construction

## Message Structure

We start with a definition of the message structure that must be used to provide the protocol with the envisioned capabilities.

A node $`n`$ constructs a message $`\mathbf M = (\mathbf H, \mathbf h, \mathbf P)`$ according to the format presented below.

A structure is encoded as its fields in the order declared below, each at its stated size. `bytes()` writes a structure, `from_bytes()` reads one, and `validate()` checks the fields of a decoded structure.

![Diagram](message-encapsulation/assets/215261aa-09df-818e-9ffd-ed2d35b9d288.jpg)

```python
class Message:
    public_header: PublicHeader
    private_header: PrivateHeader
    payload: EncryptedPayload
```

1. $`\mathbf H`$ is a public header:
    1. $`K^{n}_i`$, a public key from the set $`\mathbf K^n_h`$.
    2. $`\pi^{K^{n}_i}_{Q}`$, a corresponding proof of quota for the key $`K^{n}_i`$ from the set $`\mathbf K^n_h`$ and contains its proof nullifier.
    3. $`\sigma_{K^{n}_{i}}(\mathbf {h|P}_i)`$, a signature over the $`|\mathbf h|`$ bytes of the private header followed by the bytes of the $`i`$-th encapsulation of the payload $`\mathbf P`$, in that order, that can be verified by the public key $`K^{n}_{i}`$.

    ```python
    Signature = bytes
    SIGNATURE_SIZE = 64

    class PublicHeader:
        signing_public_key: Ed25519PublicKey
        proof_of_quota: ProofOfQuota
        signature: Signature

        SIZE = KEY_SIZE + PROOF_OF_QUOTA_SIZE + SIGNATURE_SIZE
    ```

2. $`\mathbf h = (\mathbf b_1,...,\mathbf b_{\beta_{max}})`$ is an encrypted private blending header $`\mathbf b_l`$:
    1. $`K^{n}_{l}`$, a public key from the set $`\mathbf K^n_h`$.
    2. $`\pi^{K^{n}_{l}}_{Q}`$, a corresponding proof of quota for the key $`K^{n}_l`$ from the $`\mathbf K^n_h`$ and contains its proof nullifier.
    3. $`\sigma_{K^{n}_{l}}(\mathbf {h|P}_l)`$, a signature over the $`|\mathbf h|`$ bytes of the private header followed by the bytes of the $`l`$-th encapsulation of the payload $`\mathbf P`$, in that order, that can be verified by public key $`K^{n}_{l}`$.
    4. $`\pi^{K^{n}_{l+1},m_{l+1}}_{S}`$, a proof of selection of the node index $`m_{l+1}`$ assuming public key $`K^{n}_{l+1}`$.
    5. $`\Omega`$, a flag that indicates that this is the last blending header. It is $`0`$ or $`1`$.
    6. $`\mathbf c^{n,m_{l+1}}_{l+1}`$, the X-Wing ciphertext of the layer of the key $`K^{n}_{l+1}`$, for the node $`m_{l+1}`$. The key stream of that layer does not encrypt it at position $`1`$ ([Notation](#notation)).

    ```python
    EncryptedBlendingHeader = bytes
    PrivateHeader = List[EncryptedBlendingHeader]  # length: ENCAPSULATION_COUNT

    class BlendingHeader:
        signing_public_key: Ed25519PublicKey
        proof_of_quota: ProofOfQuota
        signature: Signature
        proof_of_selection: ProofOfSelection
        is_last: bool  # 1 byte
        kem_ciphertext: KemCiphertext

        SIZE = (
            KEY_SIZE + PROOF_OF_QUOTA_SIZE + SIGNATURE_SIZE + PROOF_OF_SELECTION_SIZE + 1
            + KEM_CIPHERTEXT_SIZE
        )
    ```

3. $`\mathbf P`$ is a payload.
    ```python
    EncryptedPayload = bytes

    PAYLOAD_BODY_SIZE = Max_Body_Length  # of Payload Formatting: 17757 at MAX_UNCLES = 4 and MAX_BLOCK_TXS = 1024

    class Payload:
        header: PayloadHeader
        body: bytes  # PAYLOAD_BODY_SIZE

    class PayloadHeader:
        payload_type: PayloadType  # 1 byte
        body_len: int  # u16

    class PayloadType(Enum):
        COVER = 0x00
        DATA = 0x01
    ```

## **Keys and Proof Generation**

A message uses two kinds of keys:

- The $`\mathbf K^n_h`$ contains Ephemeral Signing Keys (ESK) that are part of the PoQ generation and are used for message signing; these are included in the public and private headers.
- The shared key of a layer is derived from an X-Wing encapsulation to the Non-ephemeral KEM Key (NKK) of the receiver, retrieved from the SDP protocol, and from the ESK of the layer.

For more information, look at [Key Types and Generation](key-types-and-generation.md).

The first step is to generate a set of keys alongside all necessary proofs that will be used in the next steps of the algorithm.

1. Generate the collection $`\mathbf K^n_h`$, where $`h`$ defines the number of encapsulation layers such that $`h \le \beta_{max}`$.
    ```python
    def generate_key_collection(num_layers: int) -> List[KeyPair]:
        assert num_layers <= ENCAPSULATION_COUNT
        # Generate `num_layers` random KeyPairs non-deterministically.
        return [KeyPair.random() for _ in range(num_layers)]
    ```

    The key collection generation requires generation of Proof of Quota ([Proof of Quota](proof-of-quota.md)) for each key, as defined in the following steps.

    1. The `ProofOfQuotaPublic` ([Public values](proof-of-quota.md#public-values)) structure must be filled with public information:
        1. `core_quota`, `leader_quota`, `pow_quota`, `core_root`, `pow_blend_difficulty`, `pol_epoch_nonce`, `pol_t0`, `pol_t1`, `pol_eligible_aged`, `pol_window_first_slot`, `pol_window_last_slot` are retrieved from the blockchain.
        2. `K_part_one` and `K_part_two` are first and second part of the signature key (`KeyPair`) generated by the above `generate_key_collection`.
    2. The `ProofOfQuotaWitness` ([Witness](proof-of-quota.md#witness)) structure must be filled as follows:
        1. If the message contains cover traffic then:
            1. We assume that the core quota is used and the `selector=0` value must be specified.
            2. The `index` counts the number of cover messages and must be below `core_quota`.
            3. The `core_sk`, `core_path`, `core_path_selector` are filled by the node to prove that the node is the core node.
            4. The `pol_sl` is any slot of the epoch ([Constraints](proof-of-quota.md#constraints)), and the rest of the `ProofOfQuotaWitness` is filled with arbitrary data.
        2. If the message contains data and the node is using its leadership allowance then:
            1. We assume that the leader quota is used and the `selector=1` value must be specified.
            2. The `index` counts the number of data messages and must be below `leader_quota`.
            3. The `core_sk`, `core_path`, `core_path_selector` are filled with arbitrary data.
            4. The rest is filled with Proof of Leadership (PoL — [Proof of Leadership](cryptarchia-proof-of-leadership.md)) related data.
        3. If the node is using a proof of work solution then:
            1. The `selector=2` value must be specified.
            2. The `index` counts the blending operations already drawn against this solution and must be below `pow_quota`. Since `pow_quota` is the per-message blending count, a single message consumes all of one solution's indices.
            3. The `pow_nonce` is the private nonce the node ground to obtain the solution.
            4. The `pol_sl` is any slot of the epoch ([Constraints](proof-of-quota.md#constraints)), and the rest of the `ProofOfQuotaWitness` is filled with arbitrary data.
        4. The `ProofOfQuotaPublic` and `ProofOfQuotaWitness` are passed to the zero-knowledge circuits that generate the proof $`\pi^{K^{n}_{l}}_{Q}`$ which derives the `key_nullifier` ($`\nu_e`$) from `pol_epoch_nonce`, private `index`, private secret key during proof generation.

2. Select $`h`$ nodes from the set of nodes $`\mathcal{N}`$ in a random and verifiable manner. For $`i \in \{1,…,h\}`$, select $`l_i = \text{CSPRBG}(H_{\mathbf N}(\rho))_{8} \mod N`$, where $`\rho`$ is a [selection randomness](proof-of-quota.md) (using little-endian encoding), a shared secret derived during Proof of Quota generation, the output of the $`\text{CSPRBG}()_8`$ is returns 8 bytes (little-endian).
    ```python
    def select_nodes(selection_randomness: List[bytes], nodes: List[Node]) -> List[Node]:
        selected_nodes = []
        for randomness in selection_randomness:
            rand = pseudo_random(b"BlendNode", randomness, 8)
            index = modular_bytes(rand, len(nodes))
            selected_nodes.append(nodes[index])
        return selected_nodes

    def modular_bytes(data: bytes, modulus: int) -> int:
        # Convert data into an unsigned big integer using little-endian.
        return int.from_bytes(data, byteorder='little') % modulus
    ```

3. Generate proofs of selection $`\pi^{K^{n}_i,l_i}_{S}`$ for $`i \in \{1,…,h\}`$, which proves that the public key $`K^{n}_i`$ correctly maps to the index $`l_i`$ from the set of nodes $`\mathcal{N}`$.
4. For $`i \in \{1,…,h\}`$, retrieve KEM keys $`\mathcal P = \{ {P^{l_1},..., P^{l_h}} \}`$ for all $`h`$ selected nodes using the SDP protocol (defined as `kem_key` in [Identifiers](bedrock-service-declaration-protocol.md#identifiers)).
    ```python
    def blend_node_kem_keys(selected_nodes: List[Node]) -> List[KemKey]:
        return [node.kem_key for node in selected_nodes]
    ```

5. For $`i \in \{1,…,h\}`$, encapsulate to the KEM key of the selected node and derive the shared key: $`(z_i, \mathbf c^{n,l_i}_{i}) = \text{Encapsulate}(P^{l_i})`$ and $`\kappa^{n,l_i}_{i} = H_{\mathbf K}(z_i | K^{n}_{i})`$.
    ```python
    def derive_shared_keys(
        key_collection: List[KeyPair], blend_node_kem_keys: List[KemKey]
    ) -> tuple[List[SharedKey], List[KemCiphertext]]:
        assert len(key_collection) == len(blend_node_kem_keys)
        assert len(key_collection) <= ENCAPSULATION_COUNT

        shared_keys = []
        kem_ciphertexts = []
        for (keypair, kem_key) in zip(key_collection, blend_node_kem_keys):
            shared_secret, kem_ciphertext = XWing.Encapsulate(kem_key)
            shared_keys.append(layer_key(shared_secret, keypair.signing_public_key))
            kem_ciphertexts.append(kem_ciphertext)
        return shared_keys, kem_ciphertexts
    ```

In step 2 of the algorithm above, the sender constructs a blending path from nodes sampled at random but in a verifiable manner. The nodes are selected deterministically (and randomly) by the key value. The *key to node* mapping is proven in step 3.

The node selection proof $`\pi^{K^n_i,l_i}_{S}`$ is constructed in such a way that it proves only the fact that the key $`K^n_i`$ of the layer maps correctly to the node index $`l_i`$ from the stable set of nodes $`\mathcal{N}`$. This proof should be considered a private proof intended only for the recipient blend node.

This mechanism intends to limit the possibility of “double spending” the emission token. This restricts the sender's ability to use the same emission token twice, first for constructing and emitting a message and then for claiming a reward for it.

For more information about proof of selection please refer to [Proof of Selection](blend-protocol.md#proof-of-selection).

## **Message** **Initialization**

The second step is to create an empty message $`\mathbf M`$ and fill the private header with random values.

1. Create an empty message $`\mathbf M`$ (filled with zeros).
2. Randomize the private header: For $`\mathbf b_i \in \mathbf h = (\mathbf b_{1},...,\mathbf b_{\beta_{max}})`$, set $`\mathbf b_{i} = \text {CSPRBG}(H_\mathbf{R}(\rho_{i}))_{|\mathbf b|}`$, where $`\rho_i`$ is some random value.
    ```python
    def randomize_private_header() -> PrivateHeader:
        blending_headers = []
        for _ in range(ENCAPSULATION_COUNT):
            blending_header = pseudo_random(b"BlendRandom", entropy(), BlendingHeader.SIZE)
            blending_headers.append(blending_header)
        return blending_headers
    ```
3. Fill the last $`h`$ blend headers with reconstructable payloads. For $`i = \{ 1,...,h \}`$, with $`q=\beta_{max}-i+1`$ the position of the blend header $`\mathbf b_q`$:
    1. $`r_{i,1} = \text {CSPRBG}(H_\mathbf{I}(\kappa^{n,l_i}_i|1))_{|K|}`$
    2. $`r_{i,2} = \text {CSPRBG}(H_\mathbf{I}(\kappa^{n,l_i}_i|2))_{|\pi_{Q}|}`$
    3. $`r_{i,3}= \text {CSPRBG}(H_\mathbf{I}(\kappa^{n,l_i}_i|3))_{|\sigma|}`$
    4. $`r_{i,4}= \text {CSPRBG}(H_\mathbf{I}(\kappa^{n,l_i}_i|4))_{|\pi_{S}|}`$
    5. $`\Omega=0`$
    6. $`r_{i,5}= \text {CSPRBG}(H_\mathbf{I}(\kappa^{n,l_i}_i|5))_{|\mathbf c|}`$
    7. $`\mathbf{b}_q = \{ r_{i,1}, r_{i,2}, r_{i,3}, r_{i,4}, \Omega, r_{i,5}\}`$.

    ```python
    def fill_last_blending_headers(private_header: PrivateHeader, shared_keys: List[SharedKey]) -> PrivateHeader:
        assert len(private_header) == ENCAPSULATION_COUNT
        assert len(shared_keys) <= ENCAPSULATION_COUNT

        pseudo_random_blending_headers = []
        for shared_key in shared_keys:
            r1 = pseudo_random(b"BlendInitialization", shared_key + b"\x01", KEY_SIZE)
            r2 = pseudo_random(b"BlendInitialization", shared_key + b"\x02", PROOF_OF_QUOTA_SIZE)
            r3 = pseudo_random(b"BlendInitialization", shared_key + b"\x03", SIGNATURE_SIZE)
            r4 = pseudo_random(b"BlendInitialization", shared_key + b"\x04", PROOF_OF_SELECTION_SIZE)
            r5 = pseudo_random(b"BlendInitialization", shared_key + b"\x05", KEM_CIPHERTEXT_SIZE)
            is_last = False
            pseudo_random_blending_headers.append(r1 + r2 + r3 + r4 + bytes([is_last]) + r5)

        # Replace the last `len(shared_keys)` blending headers. Position
        # `ENCAPSULATION_COUNT - i + 1` holds the one built from the i-th shared key,
        # so the list is reversed before it is assigned.
        private_header[-len(shared_keys):] = list(reversed(pseudo_random_blending_headers))
        return private_header
    ```

4. Encrypt the last $`h`$ blend headers so that the node removing each one reconstructs it.

    Layer $`j`$ encrypts the blend header at position $`q+j`$, because every layer shifts the blending headers down by one before encrypting them.

    For $`i=\{ 1,...,h \}`$, with $`q=\beta_{max}-i+1`$:

    1. $`\mathbf{b}_q=\mathbf{b}_q \oplus \mathbf s_{\beta_{max}+1}(H_{\mathbf{b}}(\kappa^{n,l_i}_{i}))`$.
    2. For $`j=\{1, ..., i-1 \}`$, $`\mathbf{b}_q=\mathbf{b}_q \oplus \mathbf s_{q+j}(H_{\mathbf{b}}(\kappa^{n,l_j}_{j}))`$.

    ```python
    def encrypt_last_blending_headers(private_header: PrivateHeader, shared_keys: List[SharedKey]) -> PrivateHeader:
        assert len(private_header) == ENCAPSULATION_COUNT
        assert len(shared_keys) <= ENCAPSULATION_COUNT

        streams = [header_keystream(shared_key) for shared_key in shared_keys]

        for i, stream in enumerate(streams, start=1):
            position = ENCAPSULATION_COUNT - i + 1
            # The layer that removes this blending header.
            private_header[position - 1] = encrypt(
                private_header[position - 1],
                keystream_at(stream, ENCAPSULATION_COUNT + 1),
            )
            # The layers that encrypt it first, each at the position it then occupies.
            for j, earlier_stream in enumerate(streams[: i - 1], start=1):
                private_header[position - 1] = encrypt(
                    private_header[position - 1],
                    keystream_at(earlier_stream, position + j),
                )

        return private_header
    ```

## **Message Encapsulation**

The final part of the algorithm is the true encapsulation of the payload. That is, given the payload $`\mathbf P_0`$ and number of encapsulations $`h \le \beta_{max}`$ we do the following.

For $`i \in \{ 1,…,h \}`$ do the following:

1. If $`i=1`$ then generate a new ephemeral key pair:

    $`(K^n_0, k^n_0) \notin \mathbf K^n_h`$.

2. Calculate the signature of the concatenation of the header and payload as the previous layer left them:

    $`\sigma_{K^{n}_{i-1}}(\mathbf h_{E_{i-1}}| \mathbf P_{i-1})`$.

3. Using the shared key $`\kappa^{n,l_i}_i`$, encrypt the payload:

    $`\mathbf{P}_i = E_{H_\mathbf{P}( \kappa^{n,l_i}_i)}(\mathbf P_{i-1})=\mathbf{P}_{i-1} \oplus \text {CSPRBG}(H_\mathbf{P}(\kappa^{n,l_i}_i))`$
    

4. Shift blending headers by one downward:

    $`\mathbf b_z \rightarrow \mathbf b_{z+1}`$ for $`z \in \{ 1,…,\beta_{max} \}`$.
    
    The first blending header is now empty, and the last blending header is truncated.

5. Fill the blending header $`\mathbf b_1`$, where $`1`$ refers to the top position:
    1. If $`i=1`$ then:
        1. Fill the proof of quota with a key nullifier, which is $`32`$ random bytes reduced into the field of [$`\text{zkhash}`$](common-cryptographic-components.md#poseidon2-zk-friendly-hash-function), and with random bytes in place of the proof.
        2. Set the last flag to 1:
        
            $`\Omega=1`$

    2. Else set the last flag to 0:
    
        $`\Omega = 0`$
    
    3. $`\mathbf{b}_1 = \{ K^n_{i-1}, \pi^{K^{n}_{i-1}}_{Q}, \sigma_{K^{n}_{i-1}}(\mathbf h_{E_{i-1}}|\mathbf P_{i-1}), \pi^{K^{n}_i,l_i}_{S}, \Omega, \mathbf c^{n,l_i}_i \}`$.

6. Using shared key $`\kappa^{n,l_i}_i`$, encrypt the private header with one key stream:

    $`\mathbf{h}_{E_{i}} = \mathbf{h}_i \oplus \mathbf S(H_{\mathbf b}(\kappa^{n,l_i}_i))_{[0,~ |\mathbf h|)}`$.

Fill in the public header: $`\mathbf H=\{ K^{n}_h, \pi^{K^{n}_h}_{Q}, \sigma_{K^{n}_h}(\mathbf h_{E_h}|\mathbf P_h) \}`$.

The message is encapsulated.

```python
def encapsulate(
        private_header: PrivateHeader,
        payload: Payload,
        shared_keys: List[SharedKey],
        kem_ciphertexts: List[KemCiphertext],
        key_collection: List[KeyPair],
        list_of_pos: List[ProofOfSelection]
) -> bytes:
    # Step 1 ~ 6: Encapsulate private header and payload
    payload = payload.bytes()
    # Step 5.1: the innermost blending header carries a fresh key and, in place of a
    # proof of quota, a key nullifier in F_p and random bytes.
    prev_keypair = KeyPair.random()
    nullifier = FiniteField(entropy(), byte_order="little", modulus=p)
    prev_keypair.proof_of_quota = nullifier.to_bytes(
        KEY_NULLIFIER_SIZE, "little"
    ) + pseudo_random(b"BlendRandom", entropy(), PROOF_SIZE)
    is_first_selected = True
    for shared_key, kem_ciphertext, keypair, proof_of_selection in zip(
        shared_keys, kem_ciphertexts, key_collection, list_of_pos
    ):
        private_header, payload = encapsulate_private_part(
            private_header,
            payload,
            shared_key,
            prev_keypair.signing_private_key,
            prev_keypair.proof_of_quota,
            proof_of_selection,
            kem_ciphertext,
            # The first encapsulation is for the last decapsulation.
            is_last=is_first_selected,
        )
        prev_keypair = keypair
        is_first_selected = False

    # Fill in the public header
    public_header = PublicHeader(
        signing_public_key=prev_keypair.signing_public_key,
        proof_of_quota=prev_keypair.proof_of_quota,
        signature=sign(
            signing_body(private_header, payload), prev_keypair.signing_private_key
        ),
    )

    return public_header.bytes() + b"".join(private_header) + payload

def encapsulate_private_part(
    private_header: PrivateHeader,
    payload: EncryptedPayload,
    shared_key: SharedKey,
    signing_private_key: Ed25519PrivateKey,
    proof_of_quota: ProofOfQuota,
    proof_of_selection: ProofOfSelection,
    kem_ciphertext: KemCiphertext,
    is_last: bool
) -> tuple[PrivateHeader, EncryptedPayload]:
    # Step 2: Calculate a signature on `private_header + payload`.
    signature = sign(
        signing_body(private_header, payload),
        signing_private_key
    )
    # Step 3: Encrypt the payload
    payload = encrypt(payload, pseudo_random(b"BlendPayload", shared_key, len(payload)))
    # Step 4: Shift blending headers by one downward.
    private_header.pop()  # Remove the last blending header
    # Step 5: Add the new blending header to the front.
    blending_header = BlendingHeader(
        signing_private_key.public(),
        proof_of_quota,
        signature,
        proof_of_selection,
        is_last,
        kem_ciphertext
    )
    private_header.insert(0, blending_header.bytes())
    # Step 6: Encrypt the private header with one key stream.
    stream = header_keystream(shared_key)
    encrypted = encrypt(
        b"".join(private_header), stream[: BlendingHeader.SIZE * ENCAPSULATION_COUNT]
    )
    private_header = [
        encrypted[i * BlendingHeader.SIZE : (i + 1) * BlendingHeader.SIZE]
        for i in range(ENCAPSULATION_COUNT)
    ]

    return private_header, payload


def signing_body(private_header: PrivateHeader, payload: EncryptedPayload) -> bytes:
    return b"".join(private_header) + payload
```

## Message Decapsulation

If a message $`\mathbf M`$ is received by the node and its public header is correct - that is, it was verified according to the relay logic defined here: [Relaying](blend-protocol.md#relaying) - then the node $`l`$ executes the following logic:

1. If fewer than $`|\mathbf h|`$ bytes follow the public header, discard the message. Otherwise calculate the shared key. Read the ciphertext $`\mathbf c`$, the last $`|\mathbf c|`$ bytes of the blending header $`\mathbf b_1`$. Using $`\mathbf c`$, the decapsulation key $`p^l`$ of the node $`l`$ and the key $`K^{n}_l \in \mathbf H`$ from the public header of the message $`\mathbf M`$ calculate:

    $`z = \text{Decapsulate}(\mathbf c, p^l)`$ and $`\kappa^{n,l}_l = H_{\mathbf K}(z | K^{n}_l)`$.

    If $`\text{Decapsulate}`$ fails ([X-Wing](common-cryptographic-components.md#x-wing)), discard the message.

2. Decrypt the private header using the shared key $`\kappa^{n,l}_l`$, with one key stream:

    $`\mathbf{h} = \mathbf{h} \oplus \mathbf S(H_\mathbf{b}(\kappa^{n,l}_l))_{[0,~ |\mathbf h|)}`$.

3. Verify the header:
    1. If the proof $`\pi^{K^{n}_l,l}_{S}\in \mathbf b_1`$ is not correct, discard the message. Every condition of the [Proof of Selection](blend-protocol.md#proof-of-selection) is verified, including the one that ties it to the proof of quota of the public header.
    2. If the key $`K^{n}_{l-1} \in \mathbf b_1`$ was already seen, discard the message. A key enters the set of seen keys once the message is accepted, not when it is looked up.
    3. If $`\Omega \in \mathbf b_1`$ is neither $`0`$ nor $`1`$, discard the message.
    4. If $`\Omega \in \mathbf b_1`$ equals $`0`$ and the proof of quota the blending header carries, for the key $`K^{n}_{l-1}`$ it also carries, is incorrect, discard the message. This is $`\pi^{K^{n}_{l-1}}_{Q} \in \mathbf b_1`$, not the proof of quota of the public header.

4. Using the blending header $`\mathbf b_1`$, set the public header:

    $`\mathbf H_l = \{K^{n}_{l-1} \in \mathbf b_1, \pi^{K^{n}_{l-1}}_{Q} \in \mathbf b_1, \sigma_{K^{n}_{l-1}}(\mathbf h_{E_{l-1}}|\mathbf P_{l-1}) \in \mathbf b_1\}`$.

5. Decrypt the payload, using the shared key $`\kappa^{n,l}_l`$:

    $`\mathbf{P}_l =D_{H_\mathbf{P}(\kappa^{n,l}_l)}=\mathbf{P} \oplus \text {CSPRBG}(H_{\mathbf P}(\kappa^{n,l}_l))`$.

6. Reconstruct the blend header:
    1. $`r_{l,1} = \text {CSPRBG}(H_\mathbf{I}(\kappa^{n,l}_l|1))_{|K|}`$
    2. $`r_{l,2} = \text {CSPRBG}(H_\mathbf{I}(\kappa^{n,l}_l|2))_{|\pi_{Q}|}`$
    3. $`r_{l,3}= \text {CSPRBG}(H_\mathbf{I}(\kappa^{n,l}_l|3))_{|\sigma|}`$
    4. $`r_{l,4}= \text {CSPRBG}(H_\mathbf{I}(\kappa^{n,l}_l|4))_{|\pi_{S}|}`$
    5. $`\Omega=0`$
    6. $`r_{l,5}= \text {CSPRBG}(H_\mathbf{I}(\kappa^{n,l}_l|5))_{|\mathbf c|}`$
    7. $`b = \{ r_{l,1}, r_{l,2}, r_{l,3}, r_{l,4}, \Omega, r_{l,5} \}`$.

7. Encrypt the blending header with the key stream of position $`\beta_{max}+1`$:

    $`\hat b = b \oplus \mathbf s_{\beta_{max}+1}(H_\mathbf{b}(\kappa^{n,{l}}_{l}))`$

8. Shift blending headers by one upward:

    $`\mathbf b_z \rightarrow \mathbf b_{z-1}`$ for $`z \in \{ 1,…,\beta_{max} \}`$. The first blending header is truncated, and the last blending header is empty.

9. Reconstruct the private header. This is the header as layer $`l-1`$ left it:

    $`\mathbf h_{E_{l-1}} = \{`$ $`…`$ $`\mathbf{b}_{\beta_{max}} = \hat b`$, $`\}`$.

10. If the signature carried by the blending header $`\mathbf b_1`$ does not match the reconstructed header and the decrypted payload, discard the message:

    $`\text{verify\_sig}(\sigma_{K^{n}_{l-1}}(\mathbf{h}_{E_{l-1}}| \mathbf{P}_{l-1}) \in \mathbf b_1, \mathbf{h}_{E_{l-1}}| \mathbf{P}_{l-1}, K^{n}_{l-1} \in \mathbf b_1)`$.

11. The message is decapsulated.

12. Follow the message processing logic: [Processing](blend-protocol.md#processing). A node that read $`\Omega = 1`$ is the last node there.

```python
def decapsulate(
    message: bytes,
    kem_decapsulation_key: KemDecapsulationKey
) -> tuple[BlendingHeader, bytes]:
    # Step 1: Derive the shared key.
    public_header = PublicHeader.from_bytes(message[: PublicHeader.SIZE])
    private_part = message[PublicHeader.SIZE :]
    private_header_bytes = private_part[: BlendingHeader.SIZE * ENCAPSULATION_COUNT]
    assert len(private_header_bytes) == BlendingHeader.SIZE * ENCAPSULATION_COUNT
    kem_ciphertext = private_header_bytes[
        BlendingHeader.SIZE - KEM_CIPHERTEXT_SIZE : BlendingHeader.SIZE
    ]
    shared_secret = XWing.Decapsulate(kem_ciphertext, kem_decapsulation_key)
    shared_key = layer_key(shared_secret, public_header.signing_public_key)

    # Step 2: Decrypt the private header with one key stream.
    stream = header_keystream(shared_key)
    decrypted = decrypt(
        private_header_bytes, stream[: BlendingHeader.SIZE * ENCAPSULATION_COUNT]
    )
    private_header = [
        decrypted[i * BlendingHeader.SIZE : (i + 1) * BlendingHeader.SIZE]
        for i in range(ENCAPSULATION_COUNT)
    ]

    # Step 3: Verify the first blending header. This covers the check on the flag
    # only. The proof of selection, the seen key and the proof of quota are verified
    # by the caller, which holds the node set, the seen keys and the chain that this
    # function is not given; the blending header is returned so the caller has them.
    first_blending_header = BlendingHeader.from_bytes(private_header[0])
    first_blending_header.validate()

    # Step 4: Construct the new public header
    public_header = PublicHeader(
        signing_public_key=first_blending_header.signing_public_key,
        proof_of_quota=first_blending_header.proof_of_quota,
        signature=first_blending_header.signature,
    )

    # Step 5: Decrypt the payload
    payload = private_part[BlendingHeader.SIZE * ENCAPSULATION_COUNT :]
    payload = decrypt(payload, pseudo_random(b"BlendPayload", shared_key, len(payload)))

    # Step 6: Reconstruct the new blending header
    r1 = pseudo_random(b"BlendInitialization", shared_key + b"\x01", KEY_SIZE)
    r2 = pseudo_random(b"BlendInitialization", shared_key + b"\x02", PROOF_OF_QUOTA_SIZE)
    r3 = pseudo_random(b"BlendInitialization", shared_key + b"\x03", SIGNATURE_SIZE)
    r4 = pseudo_random(b"BlendInitialization", shared_key + b"\x04", PROOF_OF_SELECTION_SIZE)
    r5 = pseudo_random(b"BlendInitialization", shared_key + b"\x05", KEM_CIPHERTEXT_SIZE)
    is_last = False

    # Step 7: Encrypt the new blending header with the key stream of the position it takes.
    encrypted_new_blending_header = encrypt(
        r1 + r2 + r3 + r4 + bytes([is_last]) + r5,
        keystream_at(stream, ENCAPSULATION_COUNT + 1),
    )

    # Step 8: Shift blending headers by one upward.
    private_header.pop(0)  # Remove the first blending header.

    # Step 9: Add the new blending header to the end.
    private_header.append(encrypted_new_blending_header)

    # Step 10: Verify the signature
    verify_signature(
        first_blending_header.signature,
        signing_body(private_header, payload),
        first_blending_header.signing_public_key,
    )

    return (
        first_blending_header,
        public_header.bytes() + b"".join(private_header) + payload,
    )
```

# Appendix

## **Example**

This example follows one message with $`\beta_{max}=4`$ and $`h=3`$, so $`\beta_{max}+1=5`$ and $`\mathbf s_{5}`$ is the key stream of a reconstructed blending header. Three abbreviations keep the tables narrow:

- $`\mathbf s_j(\kappa_x)`$ is $`\mathbf s_j(H_{\mathbf b}(\kappa^{n,l_x}_x))`$, the key stream of position $`j`$ under the shared key of node $`l_x`$.
- $`\mathbf B_i = \{ K^n_{i-1}, \pi^{K^{n}_{i-1}}_{Q}, \sigma_{K^{n}_{i-1}}(\mathbf h_{E_{i-1}}|\mathbf P_{i-1}), \pi^{K^{n}_i,l_i}_{S}, \Omega, \mathbf c^{n,l_i}_i \}`$ is the blending header layer $`i`$ inserts.
- $`\mathbf R_i = \{ r_{i,1}, r_{i,2} ,r_{i,3}, r_{i,4}, \Omega, r_{i,5} \}`$ is the reconstructable blending header built from $`\kappa^{n,l_i}_i`$.

### **Initialization**

Step 2 randomizes the private header:

| Position | Blending header |
| --- | --- |
| $`1`$ | $`\text {CSPRBG}(H_\mathbf{R}(\rho_{1}))_{|\mathbf b|}`$ |
| $`2`$ | $`\text {CSPRBG}(H_\mathbf{R}(\rho_{2}))_{|\mathbf b|}`$ |
| $`3`$ | $`\text {CSPRBG}(H_\mathbf{R}(\rho_{3}))_{|\mathbf b|}`$ |
| $`4`$ | $`\text {CSPRBG}(H_\mathbf{R}(\rho_{4}))_{|\mathbf b|}`$ |

Step 3 fills the last $`h`$ blending headers, position $`\beta_{max}-i+1`$ taking $`\mathbf R_i`$:

| Position | Blending header |
| --- | --- |
| $`1`$ | $`\text {CSPRBG}(H_\mathbf{R}(\rho_{1}))_{|\mathbf b|}`$ |
| $`2`$ | $`\mathbf R_{3}`$ |
| $`3`$ | $`\mathbf R_{2}`$ |
| $`4`$ | $`\mathbf R_{1}`$ |

Step 4 pre-encrypts them. Each one carries the key stream of the position it holds when each earlier layer encrypts it, and the key stream of position $`\beta_{max}+1`$ under the layer that removes it. This state is $`\mathbf h_{E_0}`$:

| Position | Blending header |
| --- | --- |
| $`1`$ | $`\text {CSPRBG}(H_\mathbf{R}(\rho_{1}))_{|\mathbf b|}`$ |
| $`2`$ | $`\mathbf R_{3} \oplus \mathbf s_{3}(\kappa_{1}) \oplus \mathbf s_{4}(\kappa_{2}) \oplus \mathbf s_{5}(\kappa_{3})`$ |
| $`3`$ | $`\mathbf R_{2} \oplus \mathbf s_{4}(\kappa_{1}) \oplus \mathbf s_{5}(\kappa_{2})`$ |
| $`4`$ | $`\mathbf R_{1} \oplus \mathbf s_{5}(\kappa_{1})`$ |

### **Encapsulation**

Layer $`i=1`$ signs $`\mathbf h_{E_{0}}|\mathbf P_{0}`$, encrypts the payload to $`\mathbf P_{1}`$, removes the blending header at position $`\beta_{max}`$, inserts $`\mathbf B_{1}`$ at position $`1`$, and encrypts every position under $`\kappa^{n,l_{1}}_{1}`$. This gives $`\mathbf h_{E_{1}}`$:

| Position | Blending header |
| --- | --- |
| $`1`$ | $`\mathbf B_{1} \oplus \mathbf s_{1}(\kappa_{1})`$ |
| $`2`$ | $`\text {CSPRBG}(H_\mathbf{R}(\rho_{1}))_{|\mathbf b|} \oplus \mathbf s_{2}(\kappa_{1})`$ |
| $`3`$ | $`\mathbf R_{3} \oplus \mathbf s_{4}(\kappa_{2}) \oplus \mathbf s_{5}(\kappa_{3})`$ |
| $`4`$ | $`\mathbf R_{2} \oplus \mathbf s_{5}(\kappa_{2})`$ |

Layer $`i=2`$ signs $`\mathbf h_{E_{1}}|\mathbf P_{1}`$, encrypts the payload to $`\mathbf P_{2}`$, removes the blending header at position $`\beta_{max}`$, inserts $`\mathbf B_{2}`$ at position $`1`$, and encrypts every position under $`\kappa^{n,l_{2}}_{2}`$. This gives $`\mathbf h_{E_{2}}`$:

| Position | Blending header |
| --- | --- |
| $`1`$ | $`\mathbf B_{2} \oplus \mathbf s_{1}(\kappa_{2})`$ |
| $`2`$ | $`\mathbf B_{1} \oplus \mathbf s_{1}(\kappa_{1}) \oplus \mathbf s_{2}(\kappa_{2})`$ |
| $`3`$ | $`\text {CSPRBG}(H_\mathbf{R}(\rho_{1}))_{|\mathbf b|} \oplus \mathbf s_{2}(\kappa_{1}) \oplus \mathbf s_{3}(\kappa_{2})`$ |
| $`4`$ | $`\mathbf R_{3} \oplus \mathbf s_{5}(\kappa_{3})`$ |

Layer $`i=3`$ signs $`\mathbf h_{E_{2}}|\mathbf P_{2}`$, encrypts the payload to $`\mathbf P_{3}`$, removes the blending header at position $`\beta_{max}`$, inserts $`\mathbf B_{3}`$ at position $`1`$, and encrypts every position under $`\kappa^{n,l_{3}}_{3}`$. This gives $`\mathbf h_{E_{3}}`$:

| Position | Blending header |
| --- | --- |
| $`1`$ | $`\mathbf B_{3} \oplus \mathbf s_{1}(\kappa_{3})`$ |
| $`2`$ | $`\mathbf B_{2} \oplus \mathbf s_{1}(\kappa_{2}) \oplus \mathbf s_{2}(\kappa_{3})`$ |
| $`3`$ | $`\mathbf B_{1} \oplus \mathbf s_{1}(\kappa_{1}) \oplus \mathbf s_{2}(\kappa_{2}) \oplus \mathbf s_{3}(\kappa_{3})`$ |
| $`4`$ | $`\text {CSPRBG}(H_\mathbf{R}(\rho_{1}))_{|\mathbf b|} \oplus \mathbf s_{2}(\kappa_{1}) \oplus \mathbf s_{3}(\kappa_{2}) \oplus \mathbf s_{4}(\kappa_{3})`$ |

The message leaves the sender as $`\mathbf M = (\mathbf H, \mathbf h_{E_{3}}, \mathbf P_{3})`$, with $`\mathbf H = (K^{n}_{3},~ \pi^{K^{n}_{3}}_Q,~ \sigma_{K^{n}_{3}}(\mathbf h_{E_{3}}|\mathbf P_{3}))`$.

### Decapsulation

Each node decrypts every position, reads the blending header at position $`1`$, discards it, shifts the rest up by one, and appends $`\mathbf R_l`$ encrypted under $`\mathbf s_{\beta_{max}+1}`$.

Node $`l_{3}`$ reveals $`\mathbf B_{3}`$ at position $`1`$ and reconstructs $`\mathbf h_{E_{2}}`$:

| Position | Blending header |
| --- | --- |
| $`1`$ | $`\mathbf B_{2} \oplus \mathbf s_{1}(\kappa_{2})`$ |
| $`2`$ | $`\mathbf B_{1} \oplus \mathbf s_{1}(\kappa_{1}) \oplus \mathbf s_{2}(\kappa_{2})`$ |
| $`3`$ | $`\text {CSPRBG}(H_\mathbf{R}(\rho_{1}))_{|\mathbf b|} \oplus \mathbf s_{2}(\kappa_{1}) \oplus \mathbf s_{3}(\kappa_{2})`$ |
| $`4`$ | $`\mathbf R_{3} \oplus \mathbf s_{5}(\kappa_{3})`$ |

Node $`l_{2}`$ reveals $`\mathbf B_{2}`$ at position $`1`$ and reconstructs $`\mathbf h_{E_{1}}`$:

| Position | Blending header |
| --- | --- |
| $`1`$ | $`\mathbf B_{1} \oplus \mathbf s_{1}(\kappa_{1})`$ |
| $`2`$ | $`\text {CSPRBG}(H_\mathbf{R}(\rho_{1}))_{|\mathbf b|} \oplus \mathbf s_{2}(\kappa_{1})`$ |
| $`3`$ | $`\mathbf R_{3} \oplus \mathbf s_{4}(\kappa_{2}) \oplus \mathbf s_{5}(\kappa_{3})`$ |
| $`4`$ | $`\mathbf R_{2} \oplus \mathbf s_{5}(\kappa_{2})`$ |

Node $`l_{1}`$ reveals $`\mathbf B_{1}`$ at position $`1`$ and reconstructs $`\mathbf h_{E_{0}}`$:

| Position | Blending header |
| --- | --- |
| $`1`$ | $`\text {CSPRBG}(H_\mathbf{R}(\rho_{1}))_{|\mathbf b|}`$ |
| $`2`$ | $`\mathbf R_{3} \oplus \mathbf s_{3}(\kappa_{1}) \oplus \mathbf s_{4}(\kappa_{2}) \oplus \mathbf s_{5}(\kappa_{3})`$ |
| $`3`$ | $`\mathbf R_{2} \oplus \mathbf s_{4}(\kappa_{1}) \oplus \mathbf s_{5}(\kappa_{2})`$ |
| $`4`$ | $`\mathbf R_{1} \oplus \mathbf s_{5}(\kappa_{1})`$ |

The last table is the state of step 4, which is $`\mathbf h_{E_0}`$. Each hop's reconstruction is the state the sender signed for that layer, which step 10 verifies.

## Test Vectors

### Layer Key

`shared_secret` is the shared secret of the first test vector of the [X-Wing](common-cryptographic-components.md#x-wing) Internet-Draft, Appendix C.

| Name | Value |
| --- | --- |
| `shared_secret` | 0xd2df0522128f09dd8e2c92b1e905c793d8f57a54c3da25861f10bf4ca613e384 |
| `signing_public_key` | 0xd75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a |
| `layer_key(shared_secret, signing_public_key)` | 0x6fd77dda66773c7401a1668f3a746527b0042a0b01b4c01c1cb368e09ee42b98 |

### Header Key Stream

With the layer key above as the shared key $`\kappa`$ and $`\beta_{max} = 3`$, the key stream of the reconstructed blending header, $`\mathbf s_{\beta_{max}+1}(H_\mathbf{b}(\kappa))`$, is the bytes $`[4227,~5636)`$ of the $`5636`$-byte key stream:

```text
99a052b8ce3e092701bf41353b724b67e0642389da01565239d986b3ea4d52e72804a11b9e06752c9cd2a2394f4645cc18dc0854c222de92a4a4c32c3b41ecfe679ee39fbbd3f5f313219f9cbc810b1d231283ab72985b19e9dfa2dec5ac3367bc8065dda4f164bdf0a24a8a45a43af8f0f127cebb7f350cea28133850b954dea648aaea32a7de8508b3b482ac4a467539b7464ec9d27d3c520ed11ac90d5d2e9cadda3c65681003c0de88c1e541158d7cccc32a906b05fbb0460d28402b22b7ef78eba2b82c051984c5e7fdbf285599372c4c7da1d59c5f44796d690a4fa4be4a5bc1b2626e6aa2c9a36d74e77c8af51c00e6d84a5b1a19922c60c53f3ba9cfe82e93cab47a391a0a14e339111906ae1353f81aa6c797543b4c736b48f72f7499067ae5ffa00b2bc617488e06eb906c776e1dfd91d83ee7ea81f79b9af347d26d1de739bf7e83fec1156c2bb7af93dc2949fc985d4162a0896f6d36fa5b8e3ab2d894922ec1dfcd4a839e0acfe4f70c7d8f5a25ac0c1a3fd9cf717de0bfb4da098df44f1797d7d52e86f807cde5be2ceef1962e520af11c59d186dd8be82e797408fdcb016ba5d54c74d7ff877ed6e04b0b59fb16d12faa7bcc9ebe9d5000540a9355fffe1ad7f59f2e2997ca72dbdc1b7f9c964ad225220d27f0a19800b54e2b7786af2062c111117e1b0678b2654952910eb91777394fe06aa55fcdb2350229cac112f5f89ee3f0bbae87fd1106fa23acf3a39265f654313a0034e4958c88a699bffb30f71ec80e0495d5bfaee6b747a3d7f7c2dea38704e7c2a7eab1a4bc549a933029dc55c7edeeba7218c0fbd705786b0a852ea53067ae634c82fcd5a143405009929185d9994e24890049705aff5a399df9d036afb2559a4e980db0e549f0b9d9b378c70c4f25208d5b1cdeb896f7df13b0b04d10b5e17deab426751699cb97c66fc4fb0bd7e89bdb51ee770fc98461f34fffc8bbf3534314ac151f55c27d2cf3680acd7e11129138bbe9a50795ef04c917de2ada49e63c6ac5f23a093f8651f460503db439c5a31d22358187f02a92693edaaae4d33415ad5a1568c2388a39092aa16db6c81ba7fe6277acc546eed22030d36f5b5142392297bebd71310fb0d05c55f0e0ba27e6450a9468c8373d5fcaebce03c7a035a1a3217c7a3c433d90d42db873294a4896559f3d7462548b3155c901d548c104cec38f33af123725ca07e97f6cf12e1a48da5a900f3f0649bb5945fc3c425e44efc3c81ddba7453476d64425a90c7e4105ef06db3ac6368574f454ec0f43b7b7c1d3457fde429ddd0e24ce3683619bf6b3820d55fdd39cb5e4beeef77ed9ee1fd08209320f318732b0cc393f08bda7461f2a5639f9660463f59d29d484c03fafd8227c6bdca0680de257c8eaf78d374d666457baade05fb4f808aa40b6fb9e331895909cef442727f6f2cfc4f5913fca0aca54b6d3110b08651ee168428a83ca239b0549f9fa9d5578c784e0c9887bf3bb91b549b50d1724f9e611c77d1e55fa9b1a4fdcb66b94fae5946f8f3f0451df90c7dfa016e3efa59bdb1aa71c9054440ed8976e65f9fa9ae62b3a28d4425ffcb5fa10f202df3ad2309b9297838ecceb84a61cfef8135048a706c1169b81543c1c0b24a3ba195dd7d49843cdcc77726c9bd55281927f3a5da780b9f453d27322fb3571c32ea6e321d5fb1c28e416f2856aa3fbd4f3367361f93fa6f939283f9918d09739933153dd0ed929a91eee847842e71264afb422c0ebcad90c55a7dc8bc1021d8ea793d54844718ef4d882f5c94e5e23fafa7d2ef218650505bd3a6e2aac6b33831723be1f05be9f228219df69c944551a372477361d7d307eec5bc105d7874bbd8c9deb1a9d66391690be157054c36a03cf259a70782f79785fbf8599906c2dedbfa61db06efa1f8410ae48b7a8daa38e271244b00ec8452b391167943b033f082424d97cbf357348d7bbce30ed30c7eecdbab4
```
