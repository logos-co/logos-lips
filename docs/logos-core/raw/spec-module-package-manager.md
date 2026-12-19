# LOGOS-MODULE-PACKAGE-MANAGER

| Field        | Value                                                         |
|--------------|---------------------------------------------------------------|
| Name         | Logos Package Manager                                         |
| Slug         | 311                                                           |
| Status       | raw                                                           |
| Category     | Standards Track                                               |
| Editor       | ksr <ksr@status.im>                                           |
| Contributors | Jarrad Hope <jarrad@status.im>, Jacek Sieka <jacek@status.im> |

## Abstract

This specification defines the Package Manager module contract.

The Package Manager contract is an intentionally limited Core baseline.
It provides the package verification, dependency-closure, materialization,
installed-state, and Runtime-handoff behavior needed by the Core architecture.
It defines a bounded dependency solver, not a general package ecosystem or an arbitrary dependency-constraint language.
More advanced catalog policy, alternative or optional dependencies,
general transactions, rollback operations, and lifecycle automation may be defined separately.
The contract supplies installed-state change hints and optional invocation-scoped operation progress.

Package Manager is responsible for package, catalog, install, update, removal, dependency, and package-state operations.
It is a Logos module contract for a runtime-adjacent responsibility.
A provider bound by runtime or deployment policy to this contract is a system service provider.
Every Package Manager provider MUST be a local module provider backed by a local module instance.
It uses the same contract, provider, route, and transport model as other local Logos module providers.
Runtime MUST maintain ordinary provider and lifecycle records for its module instance.
Package Manager providers are not a separate module class, ABI class, transport class, or lifecycle class.
An implementation MAY co-locate or statically link Package Manager code.
Runtime MUST represent that code as a direct-mode local module instance.
Remote facades MUST NOT be bound as Package Manager providers in this revision.
Host or deployment services that are not module providers MUST NOT be bound as Package Manager providers in this revision.
Implementing the Package Manager contract does not grant authority.
Authority comes from runtime or deployment policy.
Bootstrap policy may bind a provider to the package-manager responsibility.
It may grant the operations needed for that deployment.

The canonical flat runtime module name is `logos_package_manager`.
The canonical schema namespace is `logos.package_manager`.
The `logos.package_manager` CDDL blocks in this specification collectively define the normative module contract.
Appendix A lists the complete contract schema in one block.
The Package Manager module schema imports two supporting schemas: Package Manifest from Section 4 and Module Configuration Types from LOGOS-MODULE-CONFIGURATION.

Package Manager exposes Logos-level package records and operations.
It does not expose the internals of the underlying build or package tool.

This specification defines a small author-facing package manifest and an expanded installed package record.
Package authors provide the manifest.
Package Manager derives installed records, local artifact records, and Runtime handoff records after resolution or installation.

The package manifest is a CDDL-defined supporting schema.
It has schema identity and value commitment support.

Package Manager may materialize packages through the LGX or Nix realization profile.
LGX installs prebuilt package archives.
Nix realizes manifest-bearing flake outputs.
Both profiles consume the same canonical package manifest.
They produce the same package, artifact, and Runtime handoff records.

Package production is independent of the realization profile.
Any build system may produce an LGX package.
The LGX profile does not evaluate build definitions, build source code, or package-provided installation scripts.

This specification does not define module lifecycle semantics, routing semantics,
implementation realization mechanics, authorization policy, permission-grant semantics,
or a trust-store representation.
It defines the mandatory baseline package-signature container and algorithm
and Package Manager's responsibility to verify signed package material
before producing installed records or Runtime handoffs.
It also defines selection and enforcement boundaries for the optional SLSA package-provenance profile.
The excluded responsibilities belong to LOGOS-MODULE-RUNTIME, Module Loader,
Capability Authority, or security profiles.

## Requirements Language

Uppercase requirement keywords in this specification follow BCP 14 [RFC 2119] [RFC 8174].
Lowercase forms retain their ordinary English meanings.

## Scope

This specification defines:

- the canonical author-facing Logos package manifest;
- the manifest's role as a supporting schema with schema identity and
  value commitment support;
- the expanded installed package record derived by Package Manager;
- the LGX package structure used for prebuilt package material;
- the mandatory baseline package-signature container and algorithm;
- protected selection and fail-closed enforcement of the optional SLSA package-provenance profile;
- the LGX and Nix realization profiles;
- compatible platform-variant selection and local artifact materialization;
- package catalog query records;
- package inspect records;
- package source records;
- module declarations;
- implemented-interface and provider-requirement declarations carried in Runtime handoffs;
- artifact records;
- bounded deterministic transitive package dependency resolution;
- requested permission declarations as module metadata;
- install, update, and remove behavior;
- closed method-specific results and package errors;
- package-manager method request and response records;
- resolved runtime handoff records for LOGOS-MODULE-RUNTIME;
- the boundary between Package Manager, Runtime, Module Loader,
  Capability Authority, package producers, and Logos Storage.

This specification does not define:

- arbitrary version-range or Boolean dependency expressions;
- optional, alternative, feature-selected, or virtual dependencies;
- multi-objective optimization across dependency solutions;
- a Logos build language;
- a generic archive format;
- generic package installation scripts;
- package formats other than LGX;
- a package trust-policy language;
- a trust-store administration API;
- permission approval rules;
- a rollback API;
- a general package transaction state machine;
- a replayable package lifecycle event stream;
- durable package jobs or recoverable progress histories;
- module lifecycle semantics;
- implementation realization mechanics.

## 1. Responsibility Split

Package Manager owns the Logos package contract.
It answers questions such as:

- which Logos packages are available or installed;
- which Logos modules a package declares;
- which optional primary module contract and implemented interface contracts are declared for a module;
- which package dependencies, module requirements, and requested permissions are declared by the package manifest;
- which local artifacts were produced or materialized for a package;
- which Runtime handoff records are derived for installed artifacts;
- which install, update, remove, and package method results are visible to the runtime host.

Package producers own the mechanics of building and assembling package artifacts.
The LGX profile consumes prebuilt packages.
The Nix profile delegates realization to Nix.
It does not expose Nix evaluation or store internals through ordinary Package Manager results.

Package Manager MUST NOT run package-provided installation scripts
while inspecting, resolving, installing, updating, or removing a package.
Package-controlled Nix work permitted by Section 7.3 is realization work rather than an installation script.
It is permitted only under that section's pre-verification rules.
It MUST materialize selected artifacts under Package Manager or deployment control
before Runtime or Module Loader uses them.

## 2. Logos Package Eligibility

Package material is installable only if it contains the canonical Logos package manifest.
It MUST also contain a compatible, complete artifact variant.
It MUST contain signature material accepted by the active package-signing profile.
LGX inputs MUST satisfy the LGX structure and validation rules defined by this specification.
Nix inputs MUST realize an output that satisfies the Nix profile defined in Section 7.3.

Package Manager is the verification owner for package signatures and manifest artifact hashes.
It MUST verify the package signature before reporting package material as installed
or producing Runtime handoffs from that material.
Runtime remains responsible for checking that executable bytes match the accepted artifact digest before realizing them.
Active authority policy separately decides whether a caller may install the package,
whether Runtime may execute its artifacts,
and whether requested permissions may be granted.
Successful signature or digest verification grants none of those authorities.

The package manifest is the source of author-declared Logos package facts.
Archive names, catalog metadata, Storage metadata,
and producer-specific build metadata MUST NOT override the canonical manifest.

The package manifest identifies:

- the package identity;
- the package Semantic Version;
- module declarations;
- artifact references;
- package dependency declarations;
- provider requirements and requested permissions declared for each module;
- platform and ABI constraints where needed.

The manifest MAY be authored directly or generated during package production.
Package Manager consumes the manifest from the selected realization profile.
It MUST NOT infer missing package facts from backend-specific metadata.

## 3. Manifest Location And Encoding

A conforming LGX package MUST contain the canonical manifest at:

```text
manifest.cbor
```

It MUST contain the corresponding package-signature container at:

```text
manifest.cose
```

The manifest file MUST be encoded as Logos deterministic CBOR.
Its decoded value MUST match `logos.package_manifest.manifest`.
It MUST be validated against the normative CDDL defined in Section 4.
Its encoded size MUST NOT exceed 4 MiB.
The manifest bound alone does not bound expanded installed records or configuration-bearing Runtime handoffs.

The Nix profile defines the manifest location within a realized Nix output.

## 4. Manifest Schema Identity

`logos.package_manifest.manifest` is a CDDL-defined Logos data type.
It is authored in CDDL, processed through the Logos canonical schema model, and assigned a Logos schema root according to LOGOS-MODULE-COMMITMENT-MODEL and LOGOS-MODULE-HASH-PROFILE.

The package manifest schema namespace is:

```text
logos.package_manifest
```

This namespace is distinct from the Package Manager module API namespace:

```text
logos.package_manager
```

The `logos.package_manifest.manifest` type is the root manifest value type.
Its qualified schema definition name is:

```text
logos.package_manifest.manifest
```

The Package Manifest is a supporting schema because it defines non-callable package data used by the Package Manager contract.
It defines no methods, events, provider surface, module identity, or lifecycle.
Keeping it separate from the Package Manager module schema gives manifest values an independent schema root,
so a Package Manager API change does not change the schema identity of signed manifests.

The following CDDL block is the complete normative Package Manifest schema:

```cddl
logos.package_manifest.package_name = tstr .size (1..128)
logos.package_manifest.package_version = tstr .size (1..128)
logos.package_manifest.package_variant_id = tstr .size (1..128)
logos.package_manifest.artifact_id = tstr .size (1..128)

logos.package_manifest.manifest = {
  package: logos.package_manifest.package_name,
  version: logos.package_manifest.package_version,
  modules: [* logos.package_manifest.module_declaration],
  variants: [* logos.package_manifest.package_variant],
  ? dependencies: [* logos.package_manifest.package_dependency],
  ? contract_documents: [* logos.package_manifest.contract_document],
}

logos.package_manifest.contract_document = {
  commitment: logos.schema_commitment,
  schema_artifact: logos.package_manifest.artifact_id,
  ? input_artifacts: [* logos.package_manifest.artifact_id],
}

logos.package_manifest.module_declaration = {
  module: tstr .size (1..64),
  artifact: logos.package_manifest.artifact_id,
  ? primary_contract: logos.schema_commitment,
  ? implements: [* logos.schema_commitment],
  ? extends: [* logos.schema_commitment],
  ? requires: [* logos.package_manifest.provider_requirement],
  ? requested_permissions: [* logos.package_manifest.requested_permission],
  ? configuration: logos.package_manifest.configuration_declaration,
}

logos.package_manifest.configuration_declaration = {
  schema_artifact: logos.package_manifest.artifact_id,
  root: tstr .size (1..255),
  schema_commitment: logos.schema_commitment,
  ? default_artifact: logos.package_manifest.artifact_id,
  ? live_reconfiguration: true,
}

logos.package_manifest.provider_requirement = {
  contract: logos.schema_commitment,
  cardinality: "single" / "all-runtime-visible",
}

logos.package_manifest.requested_permission = {
  permission: tstr .size (1..128),
  constraints: bstr .size (1..1048576),
  ? reason: tstr .size (1..512),
}

logos.package_manifest.package_dependency = {
  package: logos.package_manifest.package_name,
  requirement: logos.package_manifest.package_version_requirement,
  ? contracts: [* logos.schema_commitment],
}

logos.package_manifest.package_version_requirement = {
  kind: "exact" / "compatible",
  version: logos.package_manifest.package_version,
}

logos.package_manifest.package_variant = {
  id: logos.package_manifest.package_variant_id,
  platform: logos.package_manifest.platform_constraint,
  artifacts: [* logos.package_manifest.manifest_artifact],
}

logos.package_manifest.platform_constraint = {
  ? os: tstr .size (1..64),
  ? architecture: tstr .size (1..64),
  ? abi: tstr .size (1..64),
}

logos.package_manifest.manifest_artifact = {
  id: logos.package_manifest.artifact_id,
  kind: "module-binary" / "resource" / "schema" / "data",
  path: tstr .size (1..4096),
  hash: bstr .size 32,
}
```

`configuration`, when present, declares one configuration schema for the module.
`schema_artifact` identifies a `schema` artifact containing the UTF-8 CDDL document, and `root` names the configuration root in that document.
`schema_commitment` binds the complete schema document.
Package Manager derives the selected root's schema subtree root when it constructs the configuration-owned Runtime handoff defined by LOGOS-MODULE-CONFIGURATION.

`default_artifact`, when present, identifies a `data` artifact containing the exact deterministic-CBOR bytes of one complete default value.
The schema and default artifacts MUST exist in every package variant in which the module's implementation artifact exists.
Different module declarations MAY reference the same schema or default artifact.

`live_reconfiguration` is present only when the module declares support for the live-reconfiguration behavior defined by LOGOS-MODULE-CONFIGURATION.
It does not grant configuration or lifecycle authority.

A schema commitment identifies one exact module or interface contract by schema root.
The schema root already commits to the contract namespace.
Package release versions do not form part of contract identity.

Within one module declaration, implemented contract commitments, extended contract commitments, required contract commitments, and requested permission names MUST each be unique.
The implementation artifact referenced by each module declaration MUST occur in at least one package variant
and MUST have kind `module-binary` wherever it occurs.
The `constraints` field contains the exact deterministic-CBOR encoding of one value owned by the named permission definition.

Variant order is significant because it determines platform selection.
All other manifest arrays use canonical order:

- module declarations by `module` UTF-8 bytes;
- artifacts within each variant by `id` UTF-8 bytes;
- dependencies by `package` UTF-8 bytes;
- implemented contracts, extended contracts, provider requirements, a dependency's contracts, and contract documents by the deterministic-CBOR bytes of their schema commitment; and
- requested permissions by `permission` UTF-8 bytes.

Package Manager MUST reject a manifest with `invalid-package` when its arrays violate these ordering or uniqueness rules.

`contract_documents`, when present, MUST be non-empty and MUST contain at most one entry for each commitment.
Each entry names the `schema` artifact that holds the contract document for that commitment and, in `input_artifacts`, the `schema` artifacts that hold the interface and supporting schema documents needed to construct it.
Those artifacts MUST exist in every package variant.
Package Manager MUST construct the schema root from those documents of the selected variant and MUST fail with `invalid-package` when it differs from the commitment.
A document that defines a contract under a name reserved by LOGOS-MODULE-INTERFACE Section 1.3 is validated as a Logos-defined contract, and every other document as an ordinary contract; carrying such a document grants no authority to provide that contract.
When a module declaration's contract and a commitment in its `extends` both have entries, Package Manager MUST verify the extension under LOGOS-MODULE-COMMITMENT-MODEL and fail with `invalid-package` when it does not hold.
A manifest does not select a realization strategy or placement.

Package Manager MUST verify each referenced artifact against its signed manifest hash before parsing or validating its content.
A missing artifact or hash mismatch MUST fail with `artifact-integrity-failed`.
Invalid CDDL, a document schema-commitment mismatch, an absent or invalid root, an unresolved non-common schema reference, or an invalid default value MUST fail with `invalid-package`.

Under the fixed commitment and hash identifiers, the assigned schema root is `ee02d7bfffdef853237c34051dfa44647904c869e10e71769992802f0d5e4ae7`,
and the `logos.package_manifest.manifest` subtree root is `23de138c1edb5437388a419928f73901ad7ada309b9a357c35ff6690c06f6d78`.
These hexadecimal values decode to 32-byte roots and are normative.
Package Manager selects the manifest schema by the `schema_root` and `schema_subtree_root` of the signed manifest commitment and validates `manifest.cbor` against that schema.
A Package Manager conforming to this revision MUST support the manifest schema identified by the roots above and MUST NOT accept a manifest under any other pair of roots.
A later revision that changes the manifest schema lists the earlier manifest schema roots that remain accepted and defines how their manifests are presented through the Package Manager contract.

When a manifest value commitment is required, the value commitment MUST bind the decoded deterministic CBOR value to:

- the semantic commitment-model revision identifier;
- the schema root for `logos.package_manifest`;
- the schema subtree root for `logos.package_manifest.manifest`;
- the normalized Logos value model for the manifest value.

`manifest.cose` is a security container for a signed package claim.
It is not a CDDL schema and does not replace `manifest.cbor`.
The signed claim MUST bind the exact manifest value commitment,
including its commitment-model revision, schema roots, value root, hash profile, and hash suite.
Because the committed manifest contains every variant's artifact identifiers and hashes,
the signature transitively binds those declared artifact hashes.
Package Manager MUST still hash the selected materialized artifact bytes
and compare them with the signed manifest before use.

The selected package-signing profile defines the concrete security container,
signer and trust-anchor identification, algorithms, key requirements, and verification procedure.
Package Manager MUST reject a package when the signature is missing,
the signer is not accepted by active trust policy,
the signature is invalid,
or the signed commitment does not equal the commitment computed from `manifest.cbor`.
Catalog entries, Storage metadata, Nix metadata, and archive names MUST NOT override the signed manifest claim.

### 4.1 Package-Signing Trust

Protected package-signing trust configuration MUST use a monotonically ordered revision or an equivalent protected continuity mechanism covering profile selection, key mappings, and exact-name authorization.
The accepted high-water state MUST survive ordinary restart.
Older state or different contents at the same revision MUST be rejected; identical replay MAY be accepted without changing trust.
Intentional reauthorization of an older key requires a newly authorized later state.
Loss of continuity MUST require protected re-establishment before operations relying on current trust can succeed.
This requirement does not establish resistance to rollback of the entire protection boundary without an independent continuity anchor.

Deployment documentation MUST state whether continued execution depends on current package-signing trust acceptance.
Withdrawal blocks subsequent accepted package operations and handoffs under this section; existing execution remains subject to its independent execution authority.
Where that authority depends on current signer acceptance, trust changes, expiry, or source loss MUST invalidate dependent execution authorization through Capability Authority's protected attribute-source integration.
Retained verification provenance MUST NOT substitute for current trust.

The active package-signing profile consumes protected trust input
supplied by the runtime host or deployment environment.
That input MUST bind each accepted trust-anchor identifier
to its public key or other profile-defined verification material.
It MUST also bind each accepted signer to a non-empty set of exact package names for which that signer is authorized.
Package-name authorization uses byte-for-byte equality of the package-name UTF-8 encoding.
It MUST NOT use case folding, Unicode normalization, prefixes, wildcard patterns, or an authorization covering every package name.
Adding an exact package name to an accepted signer's set is a change of protected trust input and requires a later trust revision under the continuity rules above.
A bare identifier, package field, catalog entry, or downloaded key does not establish a trust anchor.
The concrete key encoding, signature algorithms, and signature-container processing are defined by the selected package-signing profile.

Package Manager MUST verify each package against the currently accepted package-signing trust anchors
and require the authenticated signer to be authorized for the exact package name in the signed manifest.
If no accepted anchor validates the signer and signature,
or if that signer is not authorized for the exact package name,
Package Manager MUST reject the package with `signature-verification-failed`.
Package Manager MAY cache successful signature verification.
It MUST invalidate an affected cache entry when the corresponding signature profile,
trust anchor, signer, or exact-name authorization is no longer accepted.

One signer MAY be authorized for multiple exact package names,
and multiple signers MAY be authorized for the same exact package name.
Trust-anchor or signer rotation MAY accept old and new identities for that exact package name during a configured overlap period.
After an anchor is removed or revoked,
Package Manager MUST NOT use it for a new successful resolution, installation, update, or Runtime handoff.
Whether an already-running module is stopped is a separate Runtime and active-authority decision.

Package catalogs locate candidate package material.
Catalog trust MAY authenticate catalog claims,
but it MUST NOT replace verification of the package's own signature and artifact hashes.
Package material, catalog metadata, Storage content, and Nix metadata MUST NOT add,
replace, or reactivate a package-signing trust anchor.

Package-signing trust, remote Runtime enrollment trust,
and Capability Authority execution authorization are distinct decisions.
Configuring the same key material for more than one purpose does not merge those decisions.
A local development deployment MAY configure its own package-signing trust anchor through the same protected trust-input path.

### 4.2 Catalog, External Anchoring, And Freshness

Protected package-signing trust input and verification of each package signature are the mandatory baseline trust mechanism.
The baseline does not require an online catalog, transparency log, consensus system,
or other network trust service.

A selected package-signing or catalog profile MAY additionally require transparency-log inclusion, a consensus checkpoint, or equivalent external anchoring.
The profile MUST identify the accepted external trust root and verification rules through protected trust input.
An address, log name, catalog field, downloaded key, or package-supplied checkpoint MUST NOT establish that trust.

Verified external anchoring can show that an exact signed manifest commitment was included, ordered, or finalized under the selected mechanism.
It does not by itself authorize the signer, make the package safe,
approve its requested permissions, or authorize installation or execution.
Catalog and external-anchor evidence MUST remain bound to the exact package signature
and manifest commitment to which it applies.

A valid package signature authenticates one immutable manifest claim.
It does not prove that the package is the newest release,
that it remains unrevoked, or that its version remains acceptable.
When active package-signing trust input requires revocation, a minimum accepted version,
or fresh external-anchor evidence,
Package Manager MUST enforce that requirement before a successful resolution, installation, update, or Runtime handoff.
The selected profile MUST define any version comparison, trusted checkpoint,
maximum evidence age, and rollback-detection rule it requires.

Package Manager MUST retain the trusted state needed to reject an older signer state,
checkpoint, or package state after accepting a newer one under such a profile.
After loss of that state, it MUST re-establish freshness from protected trust input
or fail operations that require freshness.
Failure to obtain fresh optional catalog data does not invalidate immutable installed bytes by itself,
but Package Manager MUST NOT produce a result or handoff whose active trust requirements it cannot verify.

### 4.3 Baseline Package-Signature Profile

Every conforming Package Manager MUST implement `logos.package-signing.cose-sign1-slh-dsa-sha2-192s`.
This profile uses tagged `COSE_Sign1` from RFC 9052 with the fixed implicit algorithm `SLH-DSA-SHA2-192s` from FIPS 205.
It uses the application-context mechanism in RFC 9052 Appendix A and assigns no COSE algorithm identifier.
The algorithm, parameter set, key purpose, and container are fixed by this profile and MUST NOT be selected from received package material.

The signed payload is this deterministic-CBOR claim:

```cddl
_module = "logos_package_manager"

logos.package_manager.package_signing_profile =
  "logos.package-signing.cose-sign1-slh-dsa-sha2-192s"

logos.package_manager.package_signing_key_id = bstr .size (1..128)

logos.package_manager.package_signer = {
  profile: logos.package_manager.package_signing_profile,
  public_key: bstr .size 48,
}

logos.package_manager.package_signature_claim = {
  profile: logos.package_manager.package_signing_profile,
  manifest_commitment: logos.package_manager.manifest_commitment,
}
```

`manifest.cose` MUST be one tagged `COSE_Sign1` object using CBOR tag 18.
The protected header map MUST contain exactly `kid`, with COSE label `4` and a `logos.package_manager.package_signing_key_id` value.
An explicit `alg` header MUST be rejected, including one that identifies the algorithm fixed by this profile.

The unprotected header map MUST be empty.
The outer `COSE_Sign1` object and serialized protected header map
MUST use the core deterministic encoding requirements of RFC 8949 Section 4.2.1.
The payload MUST be present as a byte string
containing the Logos deterministic-CBOR encoding of `logos.package_manager.package_signature_claim`.
Detached payloads, additional protected or unprotected headers,
multiple signatures, countersignatures, and critical-header extensions are not accepted by this profile.

The `Sig_structure` is the deterministic-CBOR encoding of the RFC 9052 `Signature1` structure, using the protected header bytes from the object and the exact embedded payload bytes.
Its `external_aad` MUST be the UTF-8 bytes of `logos.package-signing.cose-sign1-slh-dsa-sha2-192s`, without a terminator.
The verifier MUST derive this value and the fixed algorithm from its protected package-signing context before signature verification, not from the received claim or headers.
The context MUST bind the expected profile, algorithm, `COSE_Sign1` structure, package-signing purpose, accepted `kid`, and exact public key.
The profile identifier inside the signed payload MUST equal the expected profile after verification.
This profile defines no nonce or algorithm negotiation.
A verifier MUST NOT retry with another algorithm, context, or profile after verification fails.

Protected package-signing trust input MUST map each accepted `kid` to exactly one 48-byte `SLH-DSA-SHA2-192s` public key.
The public-key encoding is the FIPS 205 concatenation `PK.seed || PK.root`, with 24 bytes in each component.
The same key material MUST NOT be used for provenance signing, call-evidence signing, TLS authentication, or another signature algorithm.
Two accepted trust anchors MUST NOT use the same `kid`.
The `kid` selects candidate verification material;
it does not establish trust without that protected mapping.
For this profile, the authenticated `kid` identifies the signer whose exact-name authorization is required by Section 4.1.

The `package_signer` record identifies the verified cryptographic signer by profile and exact public-key bytes; it does not identify a publisher or assert current trust.
Package Manager MUST derive this record from the verification that accepted the adjacent manifest commitment and retain it with installed state.
Each inspection result MUST report the signer established by verification of its inspected package signature.
A Runtime handoff MUST report the signer retained with its selected installed record.
Equal manifest commitments MUST NOT by themselves establish equal signer provenance.
Historical signer facts MUST NOT be reconstructed from a later `kid` mapping.
A retained authenticated `kid` may support diagnostics but MUST NOT substitute for profile-bound key identity.
The signing private key is not package content or a Package Manager input.
Package producers MUST generate signing keys using FIPS 205 key generation and its randomness requirements and MUST protect them against disclosure and unauthorized signing.
Private-key storage encoding is package-producer configuration outside this specification.

Signatures MUST use pure `SLH-DSA-SHA2-192s` with the zero-length FIPS 205 context.
The message supplied to FIPS 205 `slh_sign` or `slh_verify` is the exact encoded `Sig_structure`.
The FIPS 205 pure-mode prefix is applied by those operations and MUST NOT be added again to their message input.
HashSLH-DSA, an additional prehash, another parameter set, and a nonempty context MUST NOT be used.
Signers SHOULD use FIPS 205 hedged signing with fresh randomness and MUST fail signing if required randomness cannot be obtained.
Verifiers MUST accept both deterministic and hedged signatures that satisfy the same FIPS 205 verification procedure.
A signature is exactly 16,224 bytes.
Package Manager MUST apply FIPS 205 `slh_verify` and accept only its successful result; it MUST NOT truncate, pad, normalize, or otherwise repair a key or signature.
Package Manager MUST reject an object with a malformed tag or structure,
non-deterministic CBOR, a missing or detached payload,
an unknown or duplicate `kid`, any header not permitted above,
an invalid protected signing context, an invalid public-key or signature length,
or a failed signature verification.
It MUST then decode the signed claim,
require the exact profile identifier,
fail with `unsupported-manifest` when the claim names a manifest schema that Package Manager does not support,
recompute `manifest_commitment` from `manifest.cbor`,
and require every commitment field to match the signed value.
Any other failure produces `signature-verification-failed`
and MUST occur before artifact material is accepted or a Runtime handoff is produced.

This signature profile contains no signing time, expiry, or validity interval.
Clock-skew processing therefore does not apply.
Signer revocation, trust-anchor rotation, minimum accepted versions,
and optional external freshness evidence use the active trust rules in Sections 4.1 and 4.2.
An implementation MUST NOT infer freshness from successful signature verification alone.

### 4.4 Artifact And Catalog Signature Boundaries

The baseline defines no separate signature container for each package artifact.
The package signature authenticates the complete manifest commitment,
and the committed manifest binds every field of every variant's artifact record.
Package Manager then verifies the exact materialized bytes against the signed hash.
This signature-to-manifest-to-bytes chain is the baseline artifact-authentication mechanism.
A detached artifact signature MUST NOT substitute for any step in that chain.

Catalog records are discovery and presentation inputs,
not package signatures or security containers.
The baseline therefore does not require a COSE signature over each catalog entry or catalog response.
A catalog-supplied manifest or commitment is not trusted package material
until Package Manager obtains the package's own signature and completes the verification in Sections 4.1 through 4.3.
Catalog metadata MUST NOT establish signer trust, artifact integrity, package freshness,
installation authority, or execution authority.

A deployment that requires authenticated catalog ordering, freshness, or external anchoring MUST select a catalog profile satisfying Section 4.2.
That additional profile does not replace the baseline package signature,
materialized-byte verification, or Runtime's load-boundary digest check.

### 4.5 Optional Package-Provenance Enforcement

The baseline package signature and artifact checks do not establish how package artifacts were built.
This specification defines `logos.package-provenance.slsa-v1.2`,
an optional package-provenance profile based on [SLSA v1.2].
A Package Manager MAY implement this profile.

While this profile is selected, a request selecting a direct Nix source MUST fail with `unsupported-source` before Nix evaluation or realization.
Direct Nix sources MUST be excluded from root and dependency candidates before Nix evaluation or realization; resolution MAY use another eligible source.
The dependency-resolution failure rules in Section 11 apply when no eligible complete closure exists.
A package built with Nix and supplied as an LGX source remains eligible under this profile.

For an LGX source accepted under this profile, `provenance_object` MUST be present.
Package Manager MUST retrieve the identified object from the Logos Storage provider selected by `storage`
and MUST use that detached object as the profile's provenance evidence.
It MUST NOT use an attestation embedded in the LGX archive to satisfy this profile.
An absent locator, an unavailable object, a retrieval failure, or an object that does not satisfy every profile requirement MUST cause rejection without baseline-only fallback.

The provenance object for this profile MUST be a standard DSSE v1 JSON envelope [DSSE v1]
whose `payloadType` is exactly `application/vnd.in-toto+json`.
Its decoded `payload` MUST be one UTF-8 JSON in-toto Statement [in-toto Attestation v1]
whose `_type` is exactly `https://in-toto.io/Statement/v1`,
whose `predicateType` is exactly `https://slsa.dev/provenance/v1`,
and whose predicate conforms to SLSA Build Provenance v1 [SLSA v1.2].

The envelope and decoded Statement MUST each be valid UTF-8 JSON containing exactly one value,
contain no duplicate object member names, and have no trailing data.
The `payload` and every `sig` value MUST use a base64 form permitted by DSSE v1,
the `signatures` array MUST be nonempty,
and every decoded `sig` value MUST be nonempty.
Package Manager MUST apply the DSSE and in-toto rules for unrecognized fields.

Package Manager MUST verify each signature over the DSSE pre-authentication encoding [DSSE Protocol] of the exact `payloadType` and decoded `payload` bytes.
It MUST parse and evaluate the same payload bytes whose signature it verified.
It MUST NOT normalize, reserialize, translate, or substitute the payload before signature verification.
This profile uses native DSSE and in-toto evidence so Package Manager can verify producer attestations without translation.
A translated or re-encoded representation does not retain the DSSE authentication and MUST NOT satisfy this profile.
Another envelope or encoding requires a distinct package-provenance profile.

Protected provenance trust input MUST bind each accepted provenance signer identity to a nonempty set of exact builder identifiers.
Protected deployment policy MUST select every accepted provenance-signing profile.
Each provenance-signing profile MUST define its signature algorithms, authenticated signer-identity construction,
certificate or key requirements, revocation processing, and any required transparency verification.
The envelope, Statement, `keyid`, builder, package, source, catalog, or caller MUST NOT select or weaken a provenance-signing profile.

DSSE `keyid` is an unauthenticated key-selection hint and MUST NOT establish signer identity or trust.
Package Manager MUST evaluate each signature independently.
The signature boundary succeeds only when at least one signature verifies under an accepted provenance-signing profile
and its authenticated signer identity is authorized for the Statement's exact `builder.id`.
An additional invalid or unaccepted signature neither grants trust nor invalidates an otherwise accepted signer-builder pair.
Builder-identifier comparison is case-sensitive exact string equality.
A prefix, wildcard, redirect, case folding, Unicode normalization, or URI normalization MUST NOT establish equality.
Failure to obtain an accepted signer-builder pair MUST cause package rejection without baseline-only fallback.

An implementation supporting `logos.package-provenance.slsa-v1.2` MUST implement `logos.provenance-signing.dsse-slh-dsa-sha2-192s`.
Protected deployment policy selects whether that provenance-signing profile is accepted.
This requirement does not make package-provenance enforcement mandatory.
A configuration selecting an unsupported provenance-signing profile MUST be rejected before processing packages.

The `logos.provenance-signing.dsse-slh-dsa-sha2-192s` profile uses pure `SLH-DSA-SHA2-192s` from FIPS 205 with a zero-length context.
Its public-key encoding, key generation, signature length, signing randomness, and verification procedure are those defined in Section 4.3.
The message supplied to `slh_sign` or `slh_verify` is the exact DSSE pre-authentication encoding of `payloadType` and the decoded `payload` bytes.
It MUST NOT be wrapped in COSE, re-encoded, prefixed a second time for FIPS 205, or prehashed before that operation.
The authenticated signer identity is the pair of this exact provenance-signing profile identifier and the exact 48-byte public key.
Protected trust input MUST bind that identity to its accepted builder identifiers and authorize the key for provenance signing.
The same key material MUST NOT be used for package signing, call-evidence signing, TLS authentication, or another signature algorithm.

An optional DSSE `keyid` MAY narrow candidate lookup only within the accepted protected provenance trust input.
It MUST NOT supply a key, select an algorithm, change builder authorization, or cause network key discovery.
An absent or empty `keyid` requires lookup within the accepted protected key set under the same bounds.
Protected configuration MUST define finite limits for envelope size, signature count, accepted keys, and candidate-verification attempts.
An implementation MUST reject a configuration whose required limits or verification rules it cannot enforce.
Failure to verify under this profile MUST NOT cause acceptance under an unselected profile or baseline-only package acceptance.
An independently selected provenance-signing profile retains its own verification and trust rules.

Removal or revocation of a provenance signer or builder authorization MUST prevent its use for a new successful verification, resolution, installation, update, or Runtime handoff.
Any cached result MUST be bound to the exact evidence and active trust configuration and invalidated when an applicable profile, key, builder authorization, or required binding changes.
Rotation MAY admit distinct old and new signer identities during a protected overlap period.
This provenance-signing profile defines no certificate validation, transparency requirement, trusted signing time, or automatic historical exemption from revocation.
A Statement timestamp MUST NOT establish such an exemption.

For this profile, at least one entry in the Statement's `subject` array MUST identify the complete gzip-compressed LGX archive bytes obtained from the package source.
That entry's `digest` map MUST contain a `sha256` entry equal to SHA-256 [RFC 6234] over those exact bytes.
Package Manager MUST determine this subject match only from that `sha256` entry.
Subject `name`, `uri`, and digest entries using other algorithms MUST NOT establish the match.
Additional conforming subject entries are permitted and MUST NOT prevent a match established by any entry's required `sha256` digest.
Package Manager MUST compute that digest before decompression, extraction, normalization, or any other transformation.
The digest identifies one distributed LGX object;
it is not the package identity or manifest identity.
A manifest commitment, decompressed-archive digest, artifact digest, or module-binary digest MUST NOT substitute for the exact LGX digest.

Conforming LGX writers may produce different DEFLATE bitstreams for the same archive content.
A recompressed LGX is therefore a different SLSA subject even when its manifest and artifacts are unchanged.
Provenance naming the digest of one LGX object MUST NOT authorize another LGX object.
This profile requires no additional whole-LGX digest;
the existing Logos BLAKE3 manifest commitments and artifact hashes remain independently mandatory.

Build provenance for this profile MUST bind the LGX subject to the package source.
Protected deployment policy MUST associate each exact package name with a nonempty set of accepted `buildType` definitions.
Each accepted `buildType` definition MUST bind one exact `buildType` identifier to the external parameter that supplies the package source.
It MUST define a deterministic mapping from that parameter to exactly one `resolvedDependencies` resource descriptor.
The provenance predicate's `buildDefinition.buildType` value MUST equal the identifier of one definition associated with the exact package name in the signed manifest.
Matching MUST use case-sensitive exact string equality.
A prefix, wildcard, redirect, case folding, Unicode normalization, or URI normalization MUST NOT establish equality.
Only protected deployment policy may supply or select an accepted `buildType` definition and its mapping.
The provenance object, Statement, package, manifest, catalog, source, and caller MUST NOT do so.
Package Manager MUST apply the associated definition's mapping.
It MUST reject provenance when the mapping selects no descriptor or more than one descriptor.
An otherwise accepted repository appearing only as another resolved dependency does not satisfy source binding.

Protected deployment policy MUST associate each exact package name with a nonempty set of accepted source repository identifiers and accepted immutable source-identity rules.
The selected source descriptor's `uri` MUST equal one of those identifiers as an exact case-sensitive string.
A redirect, repository mirror, alternate transport URI, case folding, Unicode normalization, or other alias does not establish equality unless protected policy lists that exact identifier separately.

The selected source descriptor's `digest` MUST contain at least one entry that protected policy recognizes as either a complete immutable source revision identifier or a source-tree digest.
For Git, a `gitCommit` value MUST be the complete Git object identifier;
an abbreviated object name does not satisfy this profile.
A source-tree digest is accepted only when protected policy or a selected source-evidence profile defines its algorithm and canonical tree construction.
A mutable branch or tag name MAY be retained as diagnostic information but MUST NOT substitute for an accepted immutable source identity.

The exact source repository identifier and immutable source identity form the binding for additional source evidence.
This profile does not require a source-evidence format.
An additional protected source-evidence profile MAY require a Git commit signature,
a SLSA Source Verification Summary Attestation [SLSA Source v1.2], or other independently authenticated evidence.
Such a profile MUST bind the evidence to exactly the same source repository identifier and immutable source identity,
verify it under trust rules distinct from build-provenance and package-signing trust,
and fail closed when required evidence is absent or invalid.
Source evidence MUST NOT replace build provenance or the package signature.
The source-evidence signer or issuer, build-provenance signer, builder identity, and package signer are distinct identities,
even when protected policy authorizes the same credential for more than one role.

Source binding establishes only what source the accepted provenance claims the builder used.
It does not prove source safety, prove compliance with a source-control process without independently verified source evidence,
or protect against a malicious or compromised accepted build platform.

Only protected deployment policy may select an active package-provenance profile.
A manifest, package sidecar, catalog, Storage object, Nix metadata, provenance object, or caller MUST NOT select, disable, or weaken that profile.
Protected configuration for package-provenance enforcement MUST satisfy the protected continuity rules in Section 4.1.
The protected state MUST cover profile selection, including the absence of a selected profile, accepted provenance-signing profiles and signer-builder authorizations, build-type and source bindings, and any selected source-evidence requirements and their trust inputs.
Re-enabling withdrawn trust or weakening a previously accepted requirement requires a newly authorized later state.
These requirements do not require package-signing and provenance configuration to share one revision counter or storage representation.

When no package-provenance profile is selected,
Package Manager applies the mandatory package-signature and artifact-verification baseline
and MUST NOT claim that package provenance was verified.
When protected deployment policy selects a package-provenance profile,
Package Manager MUST enforce every requirement of that profile before a successful inspection, resolution, installation, update, or Runtime handoff.
An implementation that does not support the selected profile MUST reject the protected policy configuration before accepting package material under it.

Missing, malformed, untrusted, stale, revoked, or otherwise non-qualifying provenance evidence MUST NOT cause fallback to baseline-only acceptance while a package-provenance profile remains selected.
Successful provenance verification does not replace the baseline package signature,
artifact-hash verification, signer authorization, or Runtime's load-boundary digest check.

## 5. Package Records

The package manifest is the small author-facing Logos package object.
It is independent of the realization profile used to materialize local artifacts.
The normative signed-manifest schema is defined in Section 4.
Package Manager records reference that canonical schema directly.

```cddl
logos.package_manager.package_identity = {
  package: logos.package_manifest.package_name,
  version: logos.package_manifest.package_version,
}
```

The `variants` array MUST be non-empty.
Each variant's `artifacts` array MUST be non-empty.

`package_version` values MUST be Semantic Versioning 2.0.0 strings.
They MUST NOT include a leading `v` or build metadata.
Pre-release versions are allowed and use SemVer precedence.
Package identity uses the complete version text,
while version selection uses SemVer precedence.

The expanded installed package record is Package Manager output.
It is derived from a manifest, a source record, the realization backend, and the local install state.

```cddl
logos.package_manager.installed_package_record = {
  signer: logos.package_manager.package_signer,
  identity: logos.package_manager.package_identity,
  source: logos.package_manager.package_source,
  variant: logos.package_manifest.package_variant_id,
  manifest_commitment: logos.package_manager.manifest_commitment,
  modules: [* logos.package_manifest.module_declaration],
  artifacts: [* logos.package_manager.installed_artifact],
  resolved_dependencies: [* logos.package_manager.resolved_package_dependency],
}

logos.package_manager.package_source =
  {
    kind: "lgx",
    storage: tstr .size (1..128),
    object: bstr .size (1..4096),
    ? provenance_object: bstr .size (1..4096),
  } /
  {
    kind: "nix",
    flake_ref: tstr .size (1..4096),
    ? attr: tstr .size (1..255),
    ? locked_ref: tstr .size (1..4096),
  }

logos.package_manager.manifest_commitment = {
  commitment_model: "logos.commitment-model.2026-10",
  schema_root: bstr .size 32,
  schema_subtree_root: bstr .size 32,
  value_root: bstr .size 32,
  hash_profile: "logos.hash-profile.2026-08.choice-index",
  hash_suite: "logos.hash-suite.blake3-256",
}

```

The `modules` array contains only module declarations whose implementation artifact occurs in the selected variant,
in manifest declaration order.
It MUST NOT contain a module declaration whose implementation artifact is absent from the selected variant.

The source record gives Package Manager enough information to locate or realize the package.
It does not expose backend evaluation as a Logos module API.
An installed record is installed by definition.
Package Manager MUST retain the selected artifact bytes while their installed record remains present.
For one package identity, the installed set MUST NOT contain records with different manifest commitments.

Before committing an installed record or replacement, Package Manager MUST verify that every complete required single-record result derived from it fits the 16 MiB Transport body limit.
The check MUST include install and update results, a one-record installed-list page with maximum legal cursor and call identifier, and each selected module's complete Runtime handoff including resolved configuration schema and default.
All surrounding result, commitment, and Transport fields count toward the limit.
An operation that cannot satisfy this admission bound MUST fail through the invocation-error channel with `MODULE_ERROR` and no validation detail without committing that record; a failed replacement preserves the prior installed record.
Dependencies already committed remain governed by the existing dependency-operation semantics.
An implementation MUST preserve the admitted bounds when restoring state or changing its local artifact paths; it MUST NOT silently skip an installed record that cannot fit a page.
Larger deployment-specific Transport limits do not relax this Core-owned state-admission bound.

## 6. Catalog And Source Records

Catalog document formats, acquisition and refresh mechanisms, and catalog-policy configuration are implementation-defined and MUST be documented.
These choices MUST preserve the package verification and selected freshness requirements of Sections 4.1 through 4.4.

Catalog records expose package availability in Logos terms.
They do not expose the backend dependency graph or package-manager internals.

```cddl
logos.package_manager.package_catalog_entry = {
  identity: logos.package_manager.package_identity,
  source: logos.package_manager.package_source,
}

logos.package_manager.package_inspect_record = {
  signer: logos.package_manager.package_signer,
  source: logos.package_manager.package_source,
  manifest: logos.package_manifest.manifest,
  manifest_commitment: logos.package_manager.manifest_commitment,
}
```

An LGX source's `storage` identifies a deployment-configured binding to a Logos Storage provider.
Its `object` identifies the package archive within that binding.
The `object` and `provenance_object` fields are opaque byte locators.
The retrieval API and locator encoding for each binding are implementation-defined and MUST be documented.
Reusing a source locator in another deployment requires compatible bindings and locator interpretations.
Its optional `provenance_object` field identifies one detached package-provenance object in the same Logos Storage provider.
When present, `provenance_object` MUST differ from `object`.
The field is untrusted location data only;
its presence neither selects a package-provenance profile nor establishes that provenance was verified.
A Nix source identifies the input consumed by the Nix realization profile.
When `locked_ref` is present,
it identifies the concrete locked input selected from `flake_ref`.
Every catalog identity contains an exact package version.
Catalog entries contain location data only;
they do not carry another manifest or trusted package metadata projection.

An inspection record is returned only after the manifest, signature, and commitment have been verified.
Its commitment MUST correspond to its manifest value under the `logos.package_manifest` schema.

Presentation metadata and search may be supplied by application catalog contracts.
Such contracts MUST distinguish unverified display claims from facts verified against an exact package manifest and its artifacts.
The Core catalog does not define pre-install retrieval or verification of a presentation projection.
Display names and descriptive publisher text MUST NOT establish signing trust or execution authority.

## 7. Realization Profiles

A conforming Package Manager implementation MUST support at least one realization profile defined by this specification.
An implementation may conform through LGX only, Nix only, or both profiles.

The package source kind selects the realization profile and changes how package material is obtained and materialized.
It does not change manifest semantics, installed package records, dependency declarations,
requested permissions, or Runtime handoffs.
If a request selects a source kind whose profile is not implemented,
the implementation MUST return `unsupported-source`.

### 7.1 LGX Profile

The LGX profile installs prebuilt package material and MUST NOT build source code or run package-provided installation scripts.

An LGX package is a gzip-compressed USTAR archive with the following structure:

```text
package.lgx
├── manifest.cbor
├── manifest.cose
└── variants/
    └── <variant-id>/
        └── <artifact files>
```

Only `manifest.cbor`, `manifest.cose`, and `variants/` may appear at the archive root.
The `variants/` directory MUST contain exactly one directory for each manifest variant.
It MUST NOT contain files directly.
Directory entries MAY be omitted when their existence follows from descendant entries.
Every explicit directory entry MUST use USTAR directory type `5` and size zero.
Each variant directory name MUST equal the corresponding manifest `id`.
Variant ids MUST be lowercase ASCII strings containing only letters, digits, `.`, `_`, and `-`.
Each variant id MUST form one non-empty path segment.

A directory path MAY end with one slash; that slash is removed before path validation, duplicate detection, and entry ordering.
A regular-file path MUST NOT end with a slash.
Archive paths MUST be relative, UTF-8, and Unicode NFC-normalized.
They MUST NOT contain an empty segment, a `.` or `..` segment, a backslash, or a NUL byte.
Every stored archive path MUST be representable using the USTAR `name` and `prefix` fields without an extension header.
Its UTF-8 encoding MUST either fit in the 100-byte `name` field or split at a slash into a nonempty prefix of at most 155 bytes and a nonempty name of at most 100 bytes.
These byte limits include the `variants/<variant-id>/` prefix and any stored directory trailing slash.
PAX extended headers and GNU long-name headers MUST NOT be used.
The general manifest artifact-path bound does not relax these LGX constraints.
The archive MUST NOT contain duplicate normalized paths, symbolic links, or hard links.
It MUST NOT contain device nodes, FIFOs, or other special files.
Package Manager MUST reject a selected variant whose paths collide under the path-comparison rules of the filesystem and namespace used for installation.

The installation root is the protected destination selected by Package Manager or deployment for materializing the selected artifacts.
Its layout and the installed inventory's per-user, per-host, or service-instance scope are deployment choices.
Distinct Package Manager instances do not implicitly share an installed inventory.
A deployment sharing mutable installation state MUST establish coherent mutation ownership, serialization, and crash recovery across every writer, or reject that shared configuration.
Shared artifact storage MUST preserve verified-byte binding and retention for every installed record that depends on it.
The deployment MUST document those rules; an operating-system name alone does not determine them.
Before writing an extracted entry,
Package Manager MUST verify that its resolved destination remains within the selected installation root.

LGX writers MUST order entries lexicographically by normalized path bytes.
USTAR user and group identifiers and modification times MUST be zero.
User and group names MUST be empty.
Directory modes MUST be `0755`, and regular-file modes MUST be `0644`.
Gzip headers MUST omit the original filename, use modification time zero, and use operating-system byte `255`.
An LGX archive MUST contain exactly one complete gzip member.
Package Manager MUST validate its CRC32 and ISIZE and MUST reject additional members or bytes following that member's trailer.
The decompressed stream MUST contain one USTAR archive with its two zero-filled 512-byte end blocks; any subsequent archive padding MUST consist of complete zero-filled 512-byte blocks.
The compressed DEFLATE bitstream is not package identity and may differ between conforming writers.

Package Manager MUST bound compressed input size, decompressed size, archive entry count,
individual entry size, and extracted output size before processing untrusted LGX input.
The deployment profile defines the concrete limits.
Package Manager MUST reject an archive before installation when any limit is exceeded.

Protected deployment policy supplies the target execution environment used for variant selection.
As part of the deployment requirements in LOGOS-MODULE-SYSTEM-BCP Section 5, the deployment profile MUST define the supported `os`, `architecture`, and `abi` values and their matching rules, including any native ABI or version constraints they represent.
An absent platform field imposes no constraint for that field.
A present platform field MUST match under those rules.
A value with no defined matching rule MUST NOT match.
Package Manager evaluates manifest variants in their declared order and selects the first compatible variant.
It MUST return `incompatible-platform` when no variant is compatible.
Cross-deployment use of a package requires compatible platform-value definitions and matching rules; this specification defines no global registry or additional runtime-profile selector.
The selected variant id is recorded in the installed package record.
A package MAY declare a single variant.
A producer MAY publish separately signed packages with the same package identity for different platforms, each declaring only the variants for those platforms.
Such packages have different manifest commitments and are distinct candidates under Section 11; platform eligibility and protected catalog commitment selection determine which one a host uses.

Artifact paths are relative to the directory of the variant that declares them.
Every regular file in a variant directory MUST be declared by exactly one artifact record in that variant.
Every declared artifact path of every variant MUST identify one regular file in that variant's directory.
A module declaration whose implementation artifact occurs in the selected variant is a selected module declaration.
Every artifact referenced by a selected module declaration MUST occur exactly once in the selected variant.
A module declaration whose implementation artifact is absent from the selected variant is not selected.
Package Manager MUST omit it from the installed package record
and MUST NOT produce a Runtime handoff for it.
Package Manager MUST verify required artifact hashes before exposing or installing the package.
It MUST extract selected artifacts into a Package Manager or deployment-controlled location
before Runtime or Module Loader uses them.
Runtime and Module Loader MUST NOT execute code directly from an LGX archive or remote Storage object.

### 7.2 Profile Equivalence

LGX and Nix are peer realization profiles.
An implementation conforming through either profile MUST satisfy the same manifest, validation,
installed-record, and handoff requirements.

### 7.3 Nix Profile

A Nix source uses `source.kind` equal to `"nix"`.
`flake_ref` identifies the flake to realize.
`attr` selects the package output when the flake exposes more than one.
`locked_ref` records the concrete locked flake input when one is available.
Package Manager MUST resolve `attr` using the Nix flake output rules for the selected target system.
When `attr` is absent, it MUST select the flake's default package output for that system.

The selected flake output MUST represent exactly one Logos package.
A flake MAY expose more than one package output,
but Package Manager realizes one selected output for each package operation.
Before installation, Package Manager MUST resolve the source to an immutable realized output.
The installed package source MUST record `locked_ref`
unless `flake_ref` already identifies an immutable realized output.

For this profile, package-controlled Nix work means evaluating the selected flake or an input it controls,
or executing a builder, hook, or evaluation-triggered derivation selected or influenced by that material,
before Package Manager has accepted the embedded package signature.

Package Manager MAY obtain the exact immutable realized output without a pre-verification isolation boundary
only when protected deployment input selects that exact output and obtaining it performs no package-controlled Nix work.
A substituter configuration, cache hit, locked flake input, or immutable flake reference does not by itself establish this condition.

When obtaining the output requires package-controlled Nix work,
Package Manager MUST establish a deployment-defined pre-verification isolation boundary before any such work begins.
The boundary MUST contain the evaluator, every induced builder or hook,
and every Nix service or store operation influenced by the unaccepted material.
Protected deployment input MUST define and enforce the boundary's filesystem, process, network, credential, IPC,
CPU, memory, storage, and time access.
The work MUST NOT read or modify package-signing or provenance trust input,
Package Manager installed state, deployment credentials, Runtime, Capability Authority, or Module Loader control surfaces,
or other protected host state.
It MUST NOT modify state outside its isolated store and disposable working state.
Only an immutable realized output and bounded non-sensitive diagnostics may leave the boundary.

Package Manager MUST treat the realized output as untrusted candidate material.
It MUST verify the package signature, manifest, selected variant, and artifact hashes
before reporting successful inspection, resolution, installation, update, or Runtime handoff.
Nix store-object authentication may support protected output selection,
but it does not verify the Logos package signature or make the output accepted package material.

If no protected pre-resolved output is available and the required isolation boundary cannot be established,
Package Manager MUST return `package-unavailable` before starting package-controlled Nix work.
It MUST NOT fall back to unconfined local or remote evaluation or building.

The realized output MUST contain the canonical manifest at:

```text
share/logos/package.cbor
```

It MUST contain the corresponding package-signature container at:

```text
share/logos/package.cose
```

The decoded manifest MUST validate as `logos.package_manifest.manifest`.
The manifest is the authoritative source for package identity, module declarations, contracts, variants, artifacts, dependencies, requested permissions, and handoff derivation.
Flake attributes and Nix package metadata MUST NOT define a second Logos package manifest.
They MUST NOT override the embedded manifest.

Manifest artifact paths are relative to the realized output.
Package Manager MUST select a compatible manifest variant and verify its declared artifacts.
It MUST produce the same installed package and Runtime handoff records required by the LGX profile.

Nix evaluation, dependency closures, builders, substituters, store layout,
profiles, generations, and garbage collection are backend internals.
They MUST NOT appear in ordinary Package Manager results.
Their status as backend internals does not weaken the pre-verification requirements above.

Package Manager MUST NOT install packages into the user's ordinary Nix profile.
It MUST maintain the roots or equivalent reachability needed to keep installed artifacts available
while their installed package records remain active.
It MAY use an existing Nix installation or a deployment-provided compatible service.
A conforming host need not run NixOS.

The Nix profile and LGX profile may coexist in one implementation.
A package produced with Nix but distributed and installed as an LGX archive uses the LGX profile.

## 8. Validation Rules

Package Manager MUST validate package material before exposing it as installable or installed.

Package Manager MAY stop at the first detected validation failure and return its assigned error, subject to the validation-order requirements in this specification.

A package MUST be rejected with `invalid-package` when the required canonical manifest is absent.

A package MUST be rejected with `invalid-package` when the manifest:

- is not Logos deterministic CBOR;
- does not validate against `logos.package_manifest.manifest`;
- declares a package name or version that conflicts with the selected package reference;
- declares a package version or dependency requirement version that is not a permitted `package_version`;
- declares duplicate variant ids;
- declares duplicate artifact ids within a variant;
- references a module implementation artifact that is absent from every manifest variant;
- references a schema or default artifact that is not present exactly once in every manifest variant containing the referencing module's implementation artifact;
- references an artifact whose kind differs from the kind that the reference requires;
- contains an artifact path that violates the artifact path rules of this section or of the selected realization profile;
- declares duplicate package dependency names;
- declares duplicate module identities;
- assigns one implementation artifact to more than one module declaration;
- contains an invalid schema commitment record.

An LGX package MUST be rejected with `invalid-package`
when its archive structure, entry types, paths, or encoding do not satisfy Section 7.1.
An absent `manifest.cose` is a missing signature and not a structure failure.

A package MUST be rejected with `incompatible-platform` when no manifest variant is compatible with the target execution environment under Section 7.1.

A package MUST be rejected with `package-unavailable` when the selected profile cannot materialize the selected package.

A package MUST be rejected with `artifact-integrity-failed` when:

- an LGX archive lacks the file of an artifact declared by any manifest variant;
- a required artifact is missing from the realized output;
- the resolved location of a manifest artifact path lies outside its variant directory or realized output;
- an artifact hash does not match the materialized artifact.

A package MUST be rejected with `signature-verification-failed` when its required signature is missing,
invalid, rooted in an unaccepted signer or trust anchor,
or bound to a manifest commitment other than the commitment computed from its canonical manifest.

Manifest artifact paths MUST be relative paths.
They MUST NOT be absolute paths.
They MUST NOT contain parent-directory traversal.
They MUST NOT identify remote resources.

## 9. Module Declarations

A package manifest declares zero or more canonical `logos.package_manifest.module_declaration` values.

The `module` field is the flat runtime module name used by LOGOS-MODULE-RUNTIME.
It identifies the module independently of any contract.
`artifact` identifies the one selected realization artifact for that packaged module.
Two module declarations in one manifest MUST NOT identify the same module or artifact.

`primary_contract`, when present, identifies the module's primary concrete contract.
`implements` lists exact implemented interface contracts.
A module declaration may omit `primary_contract`, `implements`, or both.
A module with neither field declares no contract and requires no
provider behavior merely because it is a module.
A module may implement interface contracts without declaring a primary concrete contract.
When `implements` is present, its schema commitments MUST be unique.

`requires` declares provider requirements for the module.
`requested_permissions` declares permissions requested for that module.
Neither field grants authority or creates a route.
The `implements`, `extends`, `requires`, and `requested_permissions` arrays MUST be non-empty when present.

`configuration` is the signed package declaration from which Package Manager constructs Runtime configuration input.
It preserves the schema and default artifact identifiers, root, schema commitment, and live-reconfiguration declaration until that construction.

Schema commitments and provider requirements use their canonical Package Manifest shapes.
Runtime, Interface, Transport, Commitment Model, and Hash Profile do not depend on Package Manager to define them.
If `primary_contract` is present and Package Manager can compute or obtain that contract's schema identity,
Package Manager MUST reject any `implements` entry that is not committed by that concrete contract.
When Package Manager can construct both contracts from supplied schema documents, it MUST reject an `extends` entry that the declaring module's contracts do not extend under LOGOS-MODULE-COMMITMENT-MODEL.
Package Manager MUST reject a module declaration that has `extends` and has neither `primary_contract` nor `implements`.
If Package Manager cannot validate the declared contract metadata during inspection, Runtime still MUST validate selected providers before exposing ready invocation paths.

The schema commitments in a module declaration are exact signed expectations.
They do not contain the CDDL schema documents or deterministic provider call-surface descriptor defined by LOGOS-MODULE-INTERFACE.
A package may carry declared schema artifacts as ordinary hashed package material, but Package Manager MUST NOT treat a schema commitment or schema artifact as proof that the selected executable exposes that call surface.

## 10. Artifact Records

Manifest artifact records describe author-declared artifact references.
Installed artifact records describe local or source-addressed package outputs in Logos terms.

```cddl
logos.package_manager.installed_artifact = {
  id: logos.package_manifest.artifact_id,
  kind: "module-binary" / "resource" / "schema" / "data",
  local_path: tstr .size (1..4096),
  hash: bstr .size 32,
}
```

For the LGX profile, manifest artifact paths are relative to the corresponding variant directory.
For the Nix profile, manifest artifact paths are relative to the realized output.
The hash suite named by the manifest commitment defines the artifact-digest algorithm and digest length.
The artifact hash is that hash suite applied to the artifact's exact file bytes.
It is not a schema or value root produced by the Logos Hash Profile.

An artifact id identifies the same logical artifact role across variants.
It may occur once in each variant, with a different path and hash for that variant.
Module scope is variant-specific and is determined by the presence of the module's implementation artifact.
The installed artifact list contains only artifacts from the selected variant.
The platform-value definitions and matching rules in Section 7.1 determine variant compatibility.
Variant ids do not define platform compatibility.

`local_path` is the resolved local artifact location produced by Package Manager.
Runtime and Module Loader consume resolved local artifacts.
They MUST NOT execute code directly from a remote Storage object.
Package Manager MUST keep each installed path bound to the verified bytes while the installed record remains present.

`local_path` is an installation location, not a guaranteed module-visible path.
Module-visible access to packaged resources and data is established by protected deployment configuration and the selected realization, subject to active permissions.
The access convention is implementation-defined and MUST be documented; a module may receive resource locations through its schema-typed configuration.
Native library dependencies are resolved through the deployment-selected dynamic-linker integration, which LOGOS-MODULE-LOADER does not define.
A packaged native library is a declared artifact of the selected variant, and the verified-byte binding above applies to its installed path.
The Runtime handoff and Interface initialization input do not provide a package-root directory or artifact lookup table.

A `resource` artifact supplies auxiliary content and a `data` artifact supplies application-defined data, including declared configuration defaults.
Neither kind authorizes execution, module realization, application activation, or access to an operating-system resource.
Package Manager MUST NOT execute those artifacts as part of inspection or materialization.
An authorized consumer or presentation implementation may interpret their content under its own contract and applicable authority.
The defined Module Loader strategies still require the implementation forms assigned by LOGOS-MODULE-LOADER.
This specification assigns no executable-bundle or view-only realization form.

License and attribution material may be supplied as verified resource artifacts under documented application conventions.
Replacing installed executable bytes requires acceptance of the replacement through the applicable artifact, trust, and authorization rules; it MUST NOT bypass verified-byte binding.
This specification defines no license-compliance assessment or common notice-discovery contract.

## 11. Dependencies And Requested Permissions

Package dependencies are Logos-level declarations.
They are independent of build-time dependency metadata and backend-internal dependency closures.

```cddl
logos.package_manager.resolved_package_dependency = {
  identity: logos.package_manager.package_identity,
  manifest_commitment: logos.package_manager.manifest_commitment,
}
```

The `dependencies` array MUST be non-empty when present.
Dependency package names MUST be unique within one manifest.
Each dependency identifies one package name and one structured version requirement.
A dependency MAY also list the contracts it needs from that package in `contracts`, which MUST be non-empty and contain unique commitments when present.
A candidate provides a contract only when a selected module declaration declares that commitment as its `primary_contract`, in `implements`, or in `extends`.
For a candidate that uses an installed record, Package Manager MUST use that record's `modules` array.
Otherwise, Package Manager MUST use the module declarations selected by the applicable realization profile.
A dependency's contract list MUST NOT change variant selection.
A candidate for a package name MUST provide every contract listed by any accumulated requirement for that name; a candidate that does not is ineligible.
A candidate whose signed manifest commitment names a manifest schema that Package Manager does not support is ineligible.
An installed record whose retained manifest commitment names such a schema is ineligible in the same way and is not an artifact-integrity failure.
When a root request other than an `update_package` request without a fixed target version has satisfying root candidates and each of them is ineligible only for this reason, the root operation MUST fail with `unsupported-manifest`.
Manifest dependencies are unconditional and apply to every variant.
Package Manager MUST NOT omit a declared dependency because of platform selection or because a module declaration is not selected.
Package producers MAY use separate packages when supported platforms require different dependency sets.

An `exact` requirement is satisfied only by identical package-version text.
A `compatible` requirement names a normal-release minimum version and is satisfied by a normal release at or above that minimum
without changing the left-most non-zero version component.
For example, `1.2.3` accepts versions from `1.2.3` up to but excluding `2.0.0`,
`0.2.3` accepts versions up to but excluding `0.3.0`,
and `0.0.3` accepts only `0.0.3`.
The `0.0.0` minimum accepts only `0.0.0`.
A `compatible` requirement MUST NOT contain a pre-release version.
An `exact` requirement may select a pre-release version.

Package release versions order the releases of one package and do not identify a contract; a schema commitment does.
A release that differs from an earlier release only in its patch component MUST provide exactly the contracts that the earlier release provides.
A release within the range that a `compatible` requirement on an earlier release accepts MUST provide every contract that the earlier release provides and MAY provide additional contracts.
A release outside that range MAY cease to provide a contract.
Releases that provide the same contract are interchangeable for consumers of that contract.
Package Manager does not verify these producer obligations across releases; a dependency that needs a specific contract lists it in `contracts`.

Protected deployment policy MUST supply a resolver-limit set containing positive integer limits for:

- distinct package names in one partial closure;
- dependency depth;
- candidate records considered for one package name; and
- candidate-assignment attempts in one root operation.

A deployment may provision those values as one preset or policy bundle.
The resolved values are protected policy input,
not another named Core profile.
Package Manager MUST reject a protected policy configuration that omits a limit or supplies a non-positive value.
An implementation MUST document the maximum value it supports for each resolver limit.
Package Manager MUST reject a protected policy configuration containing a limit above that maximum before it accepts any root operation.
A package, manifest, catalog, source, or caller MUST NOT select, raise, or disable a resolver limit.

The root package counts toward the partial-closure limit and has dependency depth zero.
The dependency depth of a package name is the greatest number of manifest dependency edges on any path from the root to that name in the partial closure.
Before adding a package name to a partial closure or inspecting a manifest at a greater depth,
Package Manager MUST verify that the corresponding limit permits the operation.
When an added dependency edge increases the depth of a package name already in the partial closure, Package Manager MUST verify the depth limit for that name and for the names it requires.

A candidate consideration occurs when Package Manager examines one record whose version satisfies the accumulated requirements, in the required order, for eligibility, possible assignment, or dependency exploration.
A record that the examination finds ineligible is charged like any other.
The root package name is charged in the same way: examining a root candidate is a candidate consideration, and binding the root is a candidate-assignment attempt.
Each candidate record is charged at most once for that package name in one root operation,
including when a cached result is reused after backtracking.
Package Manager MUST consider candidates in the order defined below
and MUST NOT consider another candidate for that package name after its limit is reached.
The existence of additional unexamined catalog versions does not itself cause failure
when an examined candidate produces a complete closure.

A candidate-assignment attempt occurs whenever Package Manager tentatively binds a package name to a candidate,
including an assignment retained in the final closure and a repeated assignment after backtracking.
The attempt counter spans the complete root operation and MUST NOT decrease during backtracking.

If resolution would exceed any resolver limit before finding a complete closure,
Package Manager MUST terminate the root operation with `dependency-unavailable`.
It MUST NOT install a partial closure or modify installed package state.
Limit exhaustion and all counter values are determined by the installed state, catalog inputs, and protected policy
and MUST NOT depend on implementation-local resource thresholds.

To resolve, install, or update a root package,
Package Manager MUST recursively inspect the selected dependency manifests
and construct the transitive package closure.
One closure MUST select at most one version of each package name.
Package Manager MUST reject a partial closure containing a dependency cycle.
It MUST continue resolution by backtracking under the candidate ordering and resolver limits specified in this section.

A candidate is an installed package record or catalog package whose version satisfies every accumulated requirement for its package name.
A candidate MUST also satisfy the applicable manifest-commitment,
realization-profile, platform-variant, signature, and artifact rules for the requested operation.
Its signature MUST validate under an accepted trust anchor,
and its authenticated signer MUST be authorized for its exact package name.
Package Manager MUST establish a candidate's eligibility when it reaches that candidate in the required order, and MUST exclude a candidate that fails before assigning it or exploring its dependency closure.
A candidate that is not reached is not examined, and its material MUST NOT be required or cause the root operation to fail.
After applying candidate eligibility and protected catalog commitment selection, Package Manager MUST check each dependency candidate reached under the required candidate order and resolver limits against the installed record for its exact package identity before assigning it.
If the manifest commitments differ, the root operation MUST fail with `dependency-unavailable` without changing installed state.
An encountered installed-identity conflict MUST NOT be skipped or resolved by backtracking to another version.
This check does not require inspecting lower candidates after a complete solution is selected.
Conflicts involving the selected root package follow the requested operation's rules, regardless of how the root material was selected.
An installed candidate with matching exact identity and manifest commitment MAY satisfy a dependency without being materialized again.
If Package Manager finds that retained artifact bytes of an installed candidate are absent or do not match the signed digest, the root operation MUST fail with `artifact-integrity-failed` without changing the installed package set.
Such a record MUST NOT be treated as an ineligible candidate.
When Package Manager assigns a candidate whose exact package identity is installed, that record's `resolved_dependencies` entries replace its manifest dependency requirements and become accumulated requirements for exactly the recorded version and manifest commitment.
A version or commitment excluded by such a requirement is not a satisfying candidate and is neither considered nor charged.
A record is excluded by commitment without charge only when its commitment is already known; a record whose commitment is not yet known is examined and charged like any other.
If such a requirement conflicts with another accumulated requirement, the assignment cannot produce a complete closure and resolution backtracks.
If material needed to determine a candidate's eligibility or resolve its dependency closure cannot be located or materialized, the root operation MUST fail with `package-unavailable` without changing the installed package set.
Unavailable material MUST NOT be treated as proof that the candidate is invalid or its dependency closure is unsatisfiable.
This rule does not require materializing lower candidates after a complete solution has been selected under the required ordering.
Unverified catalog metadata MUST NOT exclude a candidate or change the required candidate order.
Protected catalog policy MAY omit a record from the catalog supplied to resolution.
Such an omission does not establish the eligibility of another candidate.

Resolution MUST be deterministic for the same installed state,
catalog inputs, and protected policy.
When an operation supplies a package source,
the verified source manifest fixes the root package's exact version.
When a root package reference omits `version` and no source is supplied,
Package Manager MUST select the highest available normal release under SemVer precedence.
That release is the highest eligible one reached in descending order, and Package Manager MUST NOT select a lower root version because the dependency closure of that release cannot be resolved.
A pre-release root version MUST be selected by an explicit version or source.
When a choice is required,
Package Manager MUST select the unresolved package name that is first in UTF-8 byte order.
It MUST consider that package's satisfying candidate versions in descending SemVer precedence.
It MUST select the first candidate for which the complete transitive closure can be resolved,
backtracking to lower candidates when a candidate's dependencies make the closure unsatisfiable.
If multiple acceptable manifests claim the same package name and version with different manifest commitments,
protected catalog policy MUST select one exact commitment,
or the root operation MUST fail with `dependency-unavailable`.
When the operation has not fixed the source explicitly, equivalent acceptable sources for the same exact package identity and full manifest commitment MUST be selected by ascending bytewise lexicographic order of their complete Logos deterministic-CBOR source-record encoding.
The retained source of an installed record is an acceptable source for this selection only while the protected catalog lists that source record.
Equal advertised package names and versions alone do not establish commitment equality.
Source selection MUST preserve the recorded dependency edges of installed packages.
It does not authorize fallback to an unverified source when required material is unavailable.
If no complete solution exists, the root operation MUST fail with `dependency-unavailable`.

The `resolved_dependencies` array in an installed package record
MUST contain one exact entry for every direct manifest dependency,
in manifest declaration order.
It MUST be empty when the manifest declares no dependencies.
Each entry binds the selected package name and version to its exact manifest commitment.
Catalog changes MUST NOT alter the recorded dependency edges of an installed package.
Different installed closures MAY contain different versions of one package name,
but one closure MUST NOT select more than one.

Package Manager MUST NOT infer a Logos package dependency from a module provider requirement,
build metadata, or a realization backend's internal dependency closure.

Under the LGX profile, each selected dependency is an independently located and validated Logos package.
The root LGX archive does not need to contain its dependency archives.
Package Manager obtains dependency sources through active catalog or deployment policy
and applies the same LGX manifest, signature, variant, and artifact rules to each selected package.
Merely embedding another archive or artifact in the root package does not satisfy a dependency declaration.
When no catalog source is available,
an LGX operation can resolve a dependency only from a satisfying installed package;
otherwise it MUST fail with `dependency-unavailable`.

Requested permissions are declared module data.
Their approval, denial, grant scope, revocation, and enforcement semantics are defined by Capability Authority, Runtime, and security profiles.
Package Manager MUST preserve requested permission declarations as module facts,
but it MUST NOT convert them into runtime authority.
A requested permission declaration is not evidence that the permission has been reviewed, approved, or granted.

`permission` identifies the specification or selected profile that defines the permission.
`constraints` contains one Logos deterministic-CBOR value
that MUST conform to the CDDL owned by that definition.
Package Manager MUST verify that `constraints` is one Logos deterministic-CBOR value
and MUST NOT reject a declaration because its permission definition is unknown to Package Manager.
Capability Authority verifies conformance to that definition's CDDL and rejects an unknown permission or invalid constraints.
A permission without parameters uses the deterministic-CBOR encoding of an empty map.
The defining permission maps the declaration to one or more Capability Authority scopes.
`reason` is explanatory package metadata and MUST NOT change the requested or granted scope.

`requires` in a module declaration uses the Package Manifest provider-requirement shape.
Each entry declares an exact concrete or interface contract and a provider-set cardinality.
It does not select a provider or grant authority.
Package Manager may use these requirements for dependency graph presentation,
install-time diagnostics, or runtime-handoff construction.
Runtime remains responsible for provider selection and validation.

## 12. Runtime Handoff Records

For an installed package, Package Manager can return a record that Runtime consumes.

```cddl
logos.package_manager.runtime_artifact = {
  id: logos.package_manifest.artifact_id,
  local_path: tstr .size (1..4096),
  hash: bstr .size 32,
  hash_suite: "logos.hash-suite.blake3-256",
}

logos.package_manager.runtime_handoff = {
  signer: logos.package_manager.package_signer,
  module: tstr .size (1..64),
  package: logos.package_manager.package_identity,
  artifact: logos.package_manager.runtime_artifact,
  manifest_commitment: logos.package_manager.manifest_commitment,
  ? primary_contract: logos.schema_commitment,
  ? implements: [* logos.schema_commitment],
  ? extends: [* logos.schema_commitment],
  ? requires: [* logos.package_manifest.provider_requirement],
  ? requested_permissions: [* logos.package_manifest.requested_permission],
  ? configuration: logos.module_configuration.configuration_declaration,
}

```

A Runtime handoff MUST carry the selected installed module artifact
and the exact manifest commitment accepted during package-signature verification.
Its package identity and artifact id MUST equal the corresponding installed-record fields.
Package Manager MUST derive the handoff artifact hash from the signed manifest
and MUST NOT emit the handoff if the package is no longer accepted by active signing trust.

When the signed module declaration contains `configuration`, the Runtime handoff MUST contain the corresponding configuration-owned `configuration_declaration`.
Package Manager constructs `schema.document` from the verified schema artifact and copies the declared root and live-reconfiguration support.
It constructs the configuration-owned `schema.schema_commitment` by copying the declared document commitment fields and adding the schema subtree root derived for that root.
It includes `default_value` only when the signed declaration references a verified default artifact.

The handoff MUST contain the schema document and default value rather than their package artifact identifiers, package paths, or installed paths.
Package Manager MUST NOT emit the handoff unless the resolved declaration satisfies LOGOS-MODULE-CONFIGURATION and exactly matches the signed artifact references and declaration fields.
Runtime MUST independently verify both roots in the configuration-schema commitment and every supplied value before use.

A handoff received from the authenticated Package Manager system service
is accepted artifact-integrity evidence for Runtime.
Copying the same field values into another record does not reproduce that provenance.
The handoff is not approval to realize, route to, or expose the module.
Security properties of the realization, including sandbox strength, permission enforcement, dangerous host operations, and audit requirements, are defined by LOGOS-MODULE-LOADER, Capability Authority, Runtime, and security profiles.
Before a runtime host starts or exposes a module, active policy MUST decide whether the package and artifact may be used for the requested placement.
That decision may consume package and artifact identity, requested permissions, and declared provider requirements.
It may also consume isolation requirements, resource bounds, and local deployment policy.
This specification does not define the policy language, consent flow, grant record, or audit record for that decision.

The handoff MUST preserve the module declaration's `primary_contract`,
`implements`, `extends`, `requires`, and `requested_permissions` without adding or widening any declaration.
Its `module` field MUST equal the module declaration's flat runtime module name.
Runtime consumes the handoff fields directly and combines them with Runtime-owned decisions and state.
The handoff record is not the source of runtime truth.
Runtime MUST validate selected providers against the relevant contract expectations before exposing ready invocation paths.
For every local provider realized through Module Loader, Runtime MUST obtain the complete descriptor from the `call_surface` field of an active Module Loader realization record.
It MUST require the descriptor's optional primary contract, implemented-interface set, and extended-contract set to match the handoff exactly.
Package Manager does not construct, modify, or authorize that provider descriptor.

The handoff does not select Runtime execution mode, provider identity, module instance identity,
state assignment, static binding, transport endpoint, remote target, Module Loader realization descriptor, or runtime-local options.
Those values belong to Runtime, the runtime host, or deployment inputs.

Runtime constructs a Module Loader realization request from the authenticated Runtime handoff and its own placement and authorization decisions.
Package Manager does not construct or return a Module Loader-owned realization descriptor.

## 13. Storage Distribution Role

Logos Storage is a package distribution and source layer.
Package Manager MAY retrieve package catalogs, source references, and LGX packages from Logos Storage.
Catalog entries may also identify Nix sources for an implementation supporting the Nix profile.

Acquisition mechanisms and component placement are implementation-defined and do not change Package Manager's validation obligations.
This specification requires neither a separate downloader module nor a common fetch interface implemented by Storage providers.

Protected deployment input MAY supply accepted module facts and local artifacts for the initial Package Manager and Logos Storage providers without a Package Manager source record.
Runtime MUST apply its artifact-acceptance and execution-authorization rules, and a complete system MUST preserve the Module Loader realization requirements in LOGOS-MODULE-SYSTEM-BCP Section 5.1.
Provisioning these inputs does not itself create installed package records or establish Package Manager verification.

Package Manager is responsible for converting Storage-retrieved package material into local installed artifacts before Runtime or Module Loader uses it.
Runtime and Module Loader MUST consume local resolved artifacts, not remote Storage objects.

## 14. Results And Errors

Each Package Manager method returns a closed method-specific success or error variant.
A success variant MUST NOT contain an error, and an error variant MUST contain exactly one package error.

```cddl
logos.package_manager.package_error = {
  code: logos.package_manager.package_error_code,
  ? message: tstr .size (0..512),
}

logos.package_manager.package_error_code =
  "denied" /
  "invalid-request" /
  "unsupported-source" /
  "package-unavailable" /
  "package-not-installed" /
  "package-conflict" /
  "package-in-use" /
  "invalid-package" /
  "incompatible-platform" /
  "dependency-unavailable" /
  "artifact-integrity-failed" /
  "signature-verification-failed" /
  "unsupported-manifest"
```

`invalid-request` identifies a semantically invalid request that MUST NOT be retried unchanged.
`denied` means that the provider cannot establish the authenticated invocation context or authority required for the operation.
An authorization refusal after dispatch MUST use this package error without `message` whether the provider checks authority itself or obtains a refusal through the protected integration.
`unsupported-source` means the source kind or its combination with the selected package-provenance profile is unsupported; the caller may choose another source.
`package-unavailable` means the requested package or source could not be located or materialized.
`package-not-installed` means an update target has no installed record or a handoff target the caller may inspect has no installed record.
`package-conflict` means the installed set already contains the same package identity with another manifest commitment.
`package-in-use` means another installed package's recorded dependency edge prevents removal or replacement.
`invalid-package` covers an absent or invalid manifest, invalid archive or realized-output structure, and invalid package-carried configuration material.
`incompatible-platform` permits selection of another package version or source with a compatible variant.
`dependency-unavailable` means no valid complete dependency closure could be selected
or resolution exhausted a protected resolver limit.
`artifact-integrity-failed` means required artifact bytes were absent, escaped their realization root, or did not match the signed digest.
`signature-verification-failed` means the signature container, signer trust, freshness requirement, signed manifest commitment, or required provenance authentication or trust binding was not accepted.
`unsupported-manifest` means the signed manifest commitment names a manifest schema that this Package Manager does not support; a Package Manager implementing a later revision may accept the package.

When `logos.package-provenance.slsa-v1.2` is selected, an absent required provenance locator or a malformed or structurally nonconforming provenance envelope or Statement MUST produce `invalid-package`.
Failure to retrieve the identified provenance object MUST produce `package-unavailable`.
Failure to obtain an accepted signer-builder pair or satisfy a required subject, build type, source, or other provenance trust binding MUST produce `signature-verification-failed`.
Protected policy or trust configuration failures MUST be rejected as configuration failures rather than package errors.
The first-detected-failure rule in Section 8 applies.

An error message is diagnostic text only.
It MUST NOT expose credentials, protected policy input, private source data, host paths, backend configuration, or information the caller is not authorized to observe.
Package errors are operational results and MUST NOT be interpreted as Runtime authorization decisions.
The ordinary Interface and Transport invocation-error channels report inability to obtain a valid Package Manager response.
Such failures MUST NOT be encoded as another Package Manager error value.

Package Manager MAY use backend-specific cache, root, or garbage-collection mechanics internally.
Those mechanics are not exposed as package operation states by this specification.

## 15. Package Manager Methods

This contract defines these methods:

- `list_packages`;
- `inspect_package`;
- `install_package`;
- `remove_package`;
- `update_package`;
- `list_installed_packages`;
- `watch_installed_packages`;
- `get_runtime_handoff`.

The contract defines `installed_packages_changed` and `operation_progress` events.

```cddl
logos.package_manager.cursor = tstr .size (1..512)
logos.package_manager.progress_key = tstr .size (1..128)
logos.package_manager.progress_phase =
  "resolving" / "fetching" / "verifying" / "installing" / "removing"

logos.package_manager.watch_installed_packages_request = {}

logos.package_manager.watch_installed_packages_response =
  {} /
  { error: logos.package_manager.package_error }

logos.package_manager.installed_packages_changed_event = {}

logos.package_manager.operation_progress_event = {
  progress_key: logos.package_manager.progress_key,
  phase: logos.package_manager.progress_phase,
  ? bytes_completed: uint64,
  ? bytes_total: uint64,
}

logos.package_manager.list_packages_request = {
  ? package: logos.package_manifest.package_name,
  ? cursor: logos.package_manager.cursor,
  ? limit: uint16,
}

logos.package_manager.list_packages_response =
  {
    packages: [* logos.package_manager.package_catalog_entry],
    ? next_cursor: logos.package_manager.cursor,
  } /
  { error: logos.package_manager.package_error }

logos.package_manager.inspect_package_request = {
  ? package: logos.package_manifest.package_name,
  ? version: logos.package_manifest.package_version,
  ? source: logos.package_manager.package_source,
}

logos.package_manager.inspect_package_response =
  { inspection: logos.package_manager.package_inspect_record } /
  { error: logos.package_manager.package_error }

logos.package_manager.install_package_request = {
  package: logos.package_manifest.package_name,
  ? version: logos.package_manifest.package_version,
  ? source: logos.package_manager.package_source,
  ? progress_key: logos.package_manager.progress_key,
}

logos.package_manager.install_package_response =
  { installed: logos.package_manager.installed_package_record } /
  { error: logos.package_manager.package_error }

logos.package_manager.remove_package_request = {
  identity: logos.package_manager.package_identity,
  ? progress_key: logos.package_manager.progress_key,
}

logos.package_manager.remove_package_response =
  {} /
  { error: logos.package_manager.package_error }

logos.package_manager.update_package_request = {
  current: logos.package_manager.package_identity,
  ? target_version: logos.package_manifest.package_version,
  ? source: logos.package_manager.package_source,
  ? progress_key: logos.package_manager.progress_key,
}

logos.package_manager.update_package_response =
  { installed: logos.package_manager.installed_package_record } /
  { error: logos.package_manager.package_error }

logos.package_manager.list_installed_packages_request = {
  ? package: logos.package_manifest.package_name,
  ? cursor: logos.package_manager.cursor,
  ? limit: uint16,
}

logos.package_manager.list_installed_packages_response =
  {
    packages: [* logos.package_manager.installed_package_record],
    ? next_cursor: logos.package_manager.cursor,
  } /
  { error: logos.package_manager.package_error }

logos.package_manager.get_runtime_handoff_request = {
  package: logos.package_manager.package_identity,
  module: tstr .size (1..64),
}

logos.package_manager.get_runtime_handoff_response =
  { handoff: logos.package_manager.runtime_handoff } /
  { error: logos.package_manager.package_error }

```

If `limit` is absent, the default is 100 records.
If present, it MUST be in the inclusive range from 1 through 1000.
Before checking authority, the provider MUST reject a request that does not conform to its request schema with `INVALID_PARAMS`.
It MUST then check the semantic request constraints that depend only on the request, including the list limit and the field combinations for `inspect_package`.
Violation of the list limit or those field combinations MUST return `invalid-request`.
A deployment MUST establish compatible protected invocation integration and observation policy before exposing Package Manager queries.
The integration MUST distinguish an ordinary consumer-bound route from a Runtime-owned system-service binding under LOGOS-MODULE-RUNTIME Section 9.
It MUST authenticate and isolate each invocation's context; request payloads and the provider's own outbound Runtime Control binding do not establish that context.
The generic invocation context identifies the protected invocation origin but does not define Package Manager record-visibility policy.
Compatible protected observation integration remains an additional deployment requirement.
Each cursor is opaque and bound to the original query and either the ordinary route's authenticated consumer module-instance address or the exact Runtime-owned system-service binding.
An invalidated or replaced system-service binding MUST NOT continue its predecessor's cursors.
The protected integration MUST apply the corresponding observation authority before filtering, limiting results, creating a snapshot, or issuing a cursor.
Policy MAY explicitly permit all records to an authorized invoker; method invocation permission alone MUST NOT imply record visibility.
If authenticated invocation context or observation authority for the query cannot be established, the provider MUST return `denied` without consulting cursor state or disclosing records.
The provider MUST return `denied` if the method does not admit the ordinary consumer-bound route or Runtime-owned system-service binding used for the invocation.
The provider MUST determine whether the caller may list records independently of the cursor and of whether any record matches the filter.
After that check succeeds, an unknown cursor or one not bound to the original query and authenticated consumer or exact Runtime-owned system-service binding MUST return `invalid-request`.
For a valid list query, records outside the caller's visibility MUST be omitted; if no matching record is visible, the provider MUST return an empty page without `next_cursor`.
The integration MAY supply trusted context to the provider or enforce these requirements in a protected adapter.
Each response returns at most the applicable limit and MAY return fewer records to remain within the Core Transport message-size ceiling.
A response MUST include `next_cursor` exactly when another currently disclosable record remains in the snapshot after that page.
Cursor continuation MUST preserve the ordering and remaining records of the original snapshot without duplication.
It MUST reapply current observation authority and omit any remaining record the invocation may no longer inspect.
A cursor and result count MUST NOT reveal additional hidden records.
The provider MAY expire a cursor and return `invalid-request` rather than retain the snapshot indefinitely.

`list_packages` returns only exact catalog identities whose source kind the provider implements.
Results are ordered by package-name UTF-8 bytes, descending Semantic Version precedence, and the deterministic-CBOR bytes of the source record.

`list_installed_packages` returns one internally consistent installed-state snapshot.
Results are ordered by package-name UTF-8 bytes, descending Semantic Version precedence, and manifest-commitment bytes.

`get_runtime_handoff` returns one handoff derived from the exact installed package and module.
Without observation authority for the requested package identity, the provider MUST return `denied` before checking installation state, the module declaration, or artifact integrity.
With that authority, it MUST return `package-not-installed` when the identity is absent.
An unknown module is an `invalid-request`.
An absent or mismatched installed module artifact is an `artifact-integrity-failed` error.

`inspect_package` validates and reports package material without installing it.
It MUST NOT change the installed package set.
The request MUST include `package`, `source`, or both.
`version` MUST NOT be present unless `package` is present.
After validating those fields, the provider MUST establish observation authority for the requested package or source before resolution or reporting a package-specific error.
If that authority cannot be established for every supplied package and source, or the resolved package is not visible, it MUST return `denied` without disclosing package or source existence.
When `package` and `source` are both present, the verified source manifest MUST match the package and optional version constraint in the request.
Inspection MUST resolve and validate the complete transitive dependency closure without installing it.
It MAY retain verified package material in an implementation-local cache.

`install_package` MUST resolve and validate the complete transitive dependency closure
before making the root package visible as installed.
It MUST install missing dependencies before their dependents.
An already-installed package satisfies a selected dependency only when
its package name, version, and manifest commitment match the recorded resolution.
The operation MUST NOT report success for the root package unless every selected dependency is installed.
If installation fails after a dependency becomes installed,
that dependency MAY remain installed,
but the root package MUST remain uninstalled.
Automatically installed dependencies are visible through `list_installed_packages`.
Installing an already-installed package identity with the same manifest commitment succeeds with the current installed record and creates no duplicate.
When that request's package signature validates under a currently accepted signer whose `package_signer` differs from the retained one, Package Manager MUST atomically replace the retained `package_signer` with the newly verified signer.
For a request without `source`, that signature is the signature of the source selected under Section 11.
The replacement applies to the package identity named by the request and not to installed dependencies in its closure.
That replacement MUST NOT change the installed manifest, artifacts, or recorded dependency edges.
The replacement is an installed-state change under Section 15.1.
Installing the same package identity with another commitment fails with `package-conflict`.

`remove_package` removes the selected package from the Logos installed package set.
It MUST fail with `package-in-use` when another installed package has the selected exact package and manifest commitment in its recorded dependency closure.
It MUST NOT automatically remove dependencies that become unused.
It MAY leave backend cache or store material reachable through backend-specific garbage-collection policy.
Removing an absent package identity succeeds and MUST NOT affect another identity.
Package removal does not retire Runtime module instances or delete their assigned persistent state.
Instance retirement is a separately authorized Runtime Control operation; physical state disposal remains a separate authorized storage or deployment operation.

`update_package` selects a version strictly greater than `current` under Semantic Version precedence.
When `target_version` is present, it fixes that exact target version.
When `source` is present, its verified manifest MUST identify the same package name and selected target version.
A target fixed by either field that is not strictly greater than `current` is an `invalid-request`.
When neither fixes a target version, Package Manager selects the highest available newer normal release.
If no applicable newer version exists, the operation succeeds with the current installed record and changes nothing.
A newer version that is ineligible because its manifest schema is unsupported is not applicable.

If the selected target identity is already installed with a different manifest commitment, the update MUST fail with `package-conflict` without changing installed state.
Before replacement, Package Manager MUST resolve and validate the selected update's complete transitive dependency closure.
If the selected target identity is already installed with the same manifest commitment, Package Manager MUST verify that its recorded direct dependency edges equal the newly selected edges before installing dependencies or changing installed state.
Different recorded edges MUST fail with `dependency-unavailable` without changing installed state.
It installs missing dependencies under the same dependency-first rules as `install_package`.
It MUST record the update's newly selected direct dependency edges.
It MUST fail with `package-not-installed` when `current` is absent
and with `package-in-use` when another installed package depends on that exact current package and commitment.
If the update fails, the previously installed root package version MUST remain installed.
On success, replacement of the current root record with the updated root record MUST be atomic.
If the selected target identity is already installed with the same manifest commitment and matching dependency edges, the update MUST atomically remove the current root record and return the existing target record without creating a duplicate.

Package Manager MUST serialize installed-state mutations whose affected package identities or dependency closures overlap.
An observer sees either the complete installed state before such a mutation or the complete state after it.
It MUST NOT observe a partially created, removed, or replaced root record.
Operations over disjoint package identities and dependency closures MAY proceed concurrently.
Before reporting success for an installed-state mutation,
Package Manager MUST durably commit the complete resulting state, including the artifact bytes of an installed or updated package,
under the deployment's documented storage failure model.
After restart, Package Manager MUST expose only completely committed installed state and MUST NOT expose a partially created, removed, or replaced root record.

Package Manager MUST account retained snapshot count and storage to the authenticated ordinary consumer or exact protected system-service binding and enforce finite per-origin and aggregate limits.
Its documented retention policy MUST define reclamation and overload behavior.
An origin exceeding its allowance MUST NOT cause another origin's cursor to be invalidated solely to satisfy that excess request.
If aggregate capacity prevents creating or retaining an authorized snapshot, Package Manager MUST fail the invocation with `MODULE_ERROR` and no validation detail.
Current disclosure of a retained snapshot record requires the authenticated policy facts needed to check that record, including after current inventory removal; unavailable authorization MUST prevent disclosure.

### 15.1 Installed-State Change Observation

`watch_installed_packages` observes subsequent installed-state changes visible to its authenticated ordinary module consumer.

The protected invocation context supplies that consumer identity; no consumer field in the method payload is required.
The invocation MUST originate from an ordinary consumer-bound route; an engine system-service invocation MUST NOT be admitted to this method.
The method requires its own provider-access authority, and the consumer also requires authority to subscribe to `installed_packages_changed`.
Neither permission grants visibility of every package record.
The provider retains the admitted invocation while watching and uses its invocation-scoped event destination for each hint.
It MUST NOT publish these hints through ordinary broadcast.

The protected observation integration defined above MUST support current record-visibility checks throughout the retained watch.
Caller identity and a scoped publisher alone do not establish that visibility.
The provider MUST NOT retain a borrowed synchronous authorization callback beyond its valid invocation scope.
If the required authenticated observation context or visibility decision cannot be maintained, the provider MUST end the watch with the `denied` package error without publishing unauthorized hints.
A deployment MAY provide trusted retained policy integration or a protected adapter; this contract adds no generic native permission operation.

At publication admission, the provider MUST establish that at least one committed installed-state change is observable by the watch consumer under current observation policy.
It MUST retain enough affected-record information to authorize a removal after the installed record disappears.
A hint MAY coalesce several changes, but hidden-only changes MUST NOT produce a hint for that observer.
Actual dependency installations that remain committed after a root-operation failure qualify as changes; an idempotent no-op does not.
The hint MUST NOT expose a global installed-set revision or counter.
Later loss of package-inspection authority does not retract an already admitted hint; Runtime still applies event and destination authority at delivery commitment.

The empty event payload marks the observer's installed inventory stale.
The observer re-queries `list_installed_packages` under current authorization.
The watch supplies no initial snapshot, readiness acknowledgement, replay, snapshot/event revision relation, or uninterrupted reconstruction guarantee.
Subscription and watch submission MUST NOT be treated as proof that a provider observation boundary has already been established.
Consumers requiring a refreshed view MUST query it, resynchronize after connection/watch loss, and periodically refresh when continuity or visibility cannot be established.
The provider MUST stop observation and discharge retained invocation ownership when it observes cancellation or destination loss.
Ending the watch affects observation only and MUST NOT cancel installation or removal work initiated by another invocation.
The existing invocation lifetime and admitted-call capacity rules apply.

A watch remains an outstanding ordinary method invocation while observation continues; its final Response ends the watch, and an empty success response is not a registration acknowledgement.
Package Manager MUST bound retained watches, queued observation work and in-flight publications.
Ordinary observation MUST NOT block or consume capacity reserved for required Runtime-owned system-service progress, including runtime handoff retrieval.
An implementation unable to continue a watch within its limits MUST end it through ordinary completion or invocation failure without discarding committed delivery obligations.
Equivalent concurrent watches MAY produce duplicate notifications on the same invocation path.
The provider MUST arrange cancellation observation independently of further state changes or publication attempts.

### 15.2 Operation Progress

`install_package`, `remove_package`, and `update_package` accept an optional caller-selected `progress_key`.
Without that field, the provider MUST NOT publish progress for the invocation.
With it, the provider MAY publish `operation_progress` through that invocation's scoped destination to matching active subscriptions.
The provider MUST NOT broadcast this progress.
The consumer establishes its subscription and correlation state before submitting the operation because an event may arrive before submission returns.
The provider MUST echo the supplied key unchanged; it is correlation data, not an idempotency key, job identity, or authority token.
Consumers distinguish concurrent operations by choosing distinct keys within the initiating invocation path.

Each event reports the actual phase being observed.
`resolving` covers dependency resolution and candidate selection, `fetching` covers obtaining package material from a source, and `verifying` covers signature, hash, and structural verification.
`installing` covers committing artifacts and installed state, and `removing` covers removing them; the phases have no required order.
Counters, when supplied, describe measured bytes for that phase; `bytes_total` MAY be omitted when the total is unknown.
`bytes_completed` MUST NOT exceed a supplied `bytes_total`.
A phase may recur for separate package/dependency work, so counters do not define a monotonic total for the whole operation.
The provider MUST NOT imply a known total or percentage when it cannot establish one.
Progress MUST NOT disclose package, dependency, backend, or policy information outside the initiating consumer's observation authority.
The protected integration MUST authorize progress disclosure at publication admission, with the same retained-context and later-delivery boundaries as Section 15.1.

Progress is optional and advisory; absence of events does not indicate that the operation failed or stopped.
The original method's final Response remains authoritative for its result.
Deferred completion uses LOGOS-MODULE-INTERFACE without a new method kind or durable job protocol.
Cancellation, timeout, connection loss, or loss of progress observation MUST NOT by itself be interpreted as rollback or proof of the installed-state outcome.
Existing transaction, dependency, trust, and installed-state rules continue to govern committed effects.

## 16. Shared Type Ownership

Package-specific records are owned by this specification.
Other specifications obtain package facts through the Package Manager contract or define their own wire projections of these records.
A projection has its own schema subtree root and keeps the meaning defined here.

The Package Manifest supporting schema is owned by the `logos.package_manifest` schema namespace.
Package Manager catalog, inspect, source, installed-artifact, resolved-dependency, error, and handoff records are owned by the `logos.package_manager` schema namespace.

Package Manager records reference canonical Package Manifest declarations when they report signed package facts.
Runtime consumes validated schema commitments, provider requirements, requested permissions, and artifacts from the handoff.
That consumption does not make Package Manifest subtree roots Runtime type roots.

Runtime consumes `logos.package_manager.runtime_handoff` records as Package Manager output.
Runtime supplies Module Loader realization requests after applying placement and authorization decisions.
Capability Authority and security profiles consume signed `logos.package_manifest.requested_permission` values as package-declared inputs to authorization policy.

Runtime, Interface, Transport, Commitment Model, and Hash Profile MUST NOT depend on Package Manager to define contract identity, implemented interfaces, or provider requirements.

This specification does not move additional package-specific fields into the Logos common schema surface defined by LOGOS-MODULE-INTERFACE.

## 17. Boundary With Other Core Specs

LOGOS-MODULE-RUNTIME owns module lifecycle, provider state, routing, readiness,
Runtime Control, and runtime enforcement points.

LOGOS-MODULE-LOADER owns the contract for realizing Runtime-selected artifacts as concrete execution forms.

LOGOS-MODULE-CAPABILITY-AUTHORITY owns authorization decisions, permission grants, denial reasons, grant revocation, and security audit material.

This specification owns package-signing trust input,
signature verification, and package and artifact integrity semantics.
LOGOS-MODULE-SECURITY-CONSIDERATIONS summarizes the integrated threat model.
Selected security and platform profiles own only the additional trust,
permission-mapping, sandbox, or deployment requirements that they explicitly define.

---

## Appendix A. Complete Contract Schema (Normative)

This appendix lists the complete `logos.package_manager` contract schema in one CDDL block.
The CDDL blocks in the preceding sections are excerpts of it, in the same order.
The Package Manifest supporting schema in Section 4 is a separate schema and is not repeated here.
If an excerpt differs from this appendix, this appendix governs.

```cddl
_module = "logos_package_manager"

logos.package_manager.package_signing_profile =
  "logos.package-signing.cose-sign1-slh-dsa-sha2-192s"

logos.package_manager.package_signing_key_id = bstr .size (1..128)

logos.package_manager.package_signer = {
  profile: logos.package_manager.package_signing_profile,
  public_key: bstr .size 48,
}

logos.package_manager.package_signature_claim = {
  profile: logos.package_manager.package_signing_profile,
  manifest_commitment: logos.package_manager.manifest_commitment,
}

logos.package_manager.package_identity = {
  package: logos.package_manifest.package_name,
  version: logos.package_manifest.package_version,
}

logos.package_manager.installed_package_record = {
  signer: logos.package_manager.package_signer,
  identity: logos.package_manager.package_identity,
  source: logos.package_manager.package_source,
  variant: logos.package_manifest.package_variant_id,
  manifest_commitment: logos.package_manager.manifest_commitment,
  modules: [* logos.package_manifest.module_declaration],
  artifacts: [* logos.package_manager.installed_artifact],
  resolved_dependencies: [* logos.package_manager.resolved_package_dependency],
}

logos.package_manager.package_source =
  {
    kind: "lgx",
    storage: tstr .size (1..128),
    object: bstr .size (1..4096),
    ? provenance_object: bstr .size (1..4096),
  } /
  {
    kind: "nix",
    flake_ref: tstr .size (1..4096),
    ? attr: tstr .size (1..255),
    ? locked_ref: tstr .size (1..4096),
  }

logos.package_manager.manifest_commitment = {
  commitment_model: "logos.commitment-model.2026-10",
  schema_root: bstr .size 32,
  schema_subtree_root: bstr .size 32,
  value_root: bstr .size 32,
  hash_profile: "logos.hash-profile.2026-08.choice-index",
  hash_suite: "logos.hash-suite.blake3-256",
}

logos.package_manager.package_catalog_entry = {
  identity: logos.package_manager.package_identity,
  source: logos.package_manager.package_source,
}

logos.package_manager.package_inspect_record = {
  signer: logos.package_manager.package_signer,
  source: logos.package_manager.package_source,
  manifest: logos.package_manifest.manifest,
  manifest_commitment: logos.package_manager.manifest_commitment,
}

logos.package_manager.installed_artifact = {
  id: logos.package_manifest.artifact_id,
  kind: "module-binary" / "resource" / "schema" / "data",
  local_path: tstr .size (1..4096),
  hash: bstr .size 32,
}

logos.package_manager.resolved_package_dependency = {
  identity: logos.package_manager.package_identity,
  manifest_commitment: logos.package_manager.manifest_commitment,
}

logos.package_manager.runtime_artifact = {
  id: logos.package_manifest.artifact_id,
  local_path: tstr .size (1..4096),
  hash: bstr .size 32,
  hash_suite: "logos.hash-suite.blake3-256",
}

logos.package_manager.runtime_handoff = {
  signer: logos.package_manager.package_signer,
  module: tstr .size (1..64),
  package: logos.package_manager.package_identity,
  artifact: logos.package_manager.runtime_artifact,
  manifest_commitment: logos.package_manager.manifest_commitment,
  ? primary_contract: logos.schema_commitment,
  ? implements: [* logos.schema_commitment],
  ? extends: [* logos.schema_commitment],
  ? requires: [* logos.package_manifest.provider_requirement],
  ? requested_permissions: [* logos.package_manifest.requested_permission],
  ? configuration: logos.module_configuration.configuration_declaration,
}

logos.package_manager.package_error = {
  code: logos.package_manager.package_error_code,
  ? message: tstr .size (0..512),
}

logos.package_manager.package_error_code =
  "denied" /
  "invalid-request" /
  "unsupported-source" /
  "package-unavailable" /
  "package-not-installed" /
  "package-conflict" /
  "package-in-use" /
  "invalid-package" /
  "incompatible-platform" /
  "dependency-unavailable" /
  "artifact-integrity-failed" /
  "signature-verification-failed" /
  "unsupported-manifest"

logos.package_manager.cursor = tstr .size (1..512)
logos.package_manager.progress_key = tstr .size (1..128)
logos.package_manager.progress_phase =
  "resolving" / "fetching" / "verifying" / "installing" / "removing"

logos.package_manager.watch_installed_packages_request = {}

logos.package_manager.watch_installed_packages_response =
  {} /
  { error: logos.package_manager.package_error }

logos.package_manager.installed_packages_changed_event = {}

logos.package_manager.operation_progress_event = {
  progress_key: logos.package_manager.progress_key,
  phase: logos.package_manager.progress_phase,
  ? bytes_completed: uint64,
  ? bytes_total: uint64,
}

logos.package_manager.list_packages_request = {
  ? package: logos.package_manifest.package_name,
  ? cursor: logos.package_manager.cursor,
  ? limit: uint16,
}

logos.package_manager.list_packages_response =
  {
    packages: [* logos.package_manager.package_catalog_entry],
    ? next_cursor: logos.package_manager.cursor,
  } /
  { error: logos.package_manager.package_error }

logos.package_manager.inspect_package_request = {
  ? package: logos.package_manifest.package_name,
  ? version: logos.package_manifest.package_version,
  ? source: logos.package_manager.package_source,
}

logos.package_manager.inspect_package_response =
  { inspection: logos.package_manager.package_inspect_record } /
  { error: logos.package_manager.package_error }

logos.package_manager.install_package_request = {
  package: logos.package_manifest.package_name,
  ? version: logos.package_manifest.package_version,
  ? source: logos.package_manager.package_source,
  ? progress_key: logos.package_manager.progress_key,
}

logos.package_manager.install_package_response =
  { installed: logos.package_manager.installed_package_record } /
  { error: logos.package_manager.package_error }

logos.package_manager.remove_package_request = {
  identity: logos.package_manager.package_identity,
  ? progress_key: logos.package_manager.progress_key,
}

logos.package_manager.remove_package_response =
  {} /
  { error: logos.package_manager.package_error }

logos.package_manager.update_package_request = {
  current: logos.package_manager.package_identity,
  ? target_version: logos.package_manifest.package_version,
  ? source: logos.package_manager.package_source,
  ? progress_key: logos.package_manager.progress_key,
}

logos.package_manager.update_package_response =
  { installed: logos.package_manager.installed_package_record } /
  { error: logos.package_manager.package_error }

logos.package_manager.list_installed_packages_request = {
  ? package: logos.package_manifest.package_name,
  ? cursor: logos.package_manager.cursor,
  ? limit: uint16,
}

logos.package_manager.list_installed_packages_response =
  {
    packages: [* logos.package_manager.installed_package_record],
    ? next_cursor: logos.package_manager.cursor,
  } /
  { error: logos.package_manager.package_error }

logos.package_manager.get_runtime_handoff_request = {
  package: logos.package_manager.package_identity,
  module: tstr .size (1..64),
}

logos.package_manager.get_runtime_handoff_response =
  { handoff: logos.package_manager.runtime_handoff } /
  { error: logos.package_manager.package_error }
```

---

## References

### Normative

- [RFC 2119]: Key words for use in RFCs to Indicate Requirement Levels.
  https://www.rfc-editor.org/rfc/rfc2119
- [RFC 8174]: Ambiguity of Uppercase vs Lowercase in RFC 2119 Key Words.
  https://www.rfc-editor.org/rfc/rfc8174
- [RFC 6234]: US Secure Hash Algorithms (SHA and SHA-based HMAC and HKDF).
- [FIPS 205]: Stateless Hash-Based Digital Signature Standard.
- [RFC 8949]: Concise Binary Object Representation (CBOR).
- [RFC 9052]: CBOR Object Signing and Encryption (COSE): Structures and Process.
- [DSSE v1]: Dead Simple Signing Envelope, version 1.
- [DSSE Protocol]: Dead Simple Signing Envelope protocol.
- [in-toto Attestation v1]: in-toto Attestation Framework, version 1.
- [SLSA v1.2]: Supply-chain Levels for Software Artifacts, version 1.2.
- [SLSA Source v1.2]: Supply-chain Levels for Software Artifacts, Source Track, version 1.2.
- LOGOS-MODULE-CONFIGURATION -- Configuration schemas, values and application semantics.
- LOGOS-MODULE-INTERFACE -- Contract schemas, native artifacts and deterministic encoding.
- LOGOS-MODULE-COMMITMENT-MODEL -- Schema and value commitments.
- LOGOS-MODULE-HASH-PROFILE -- Commitment hashing and verification.
- LOGOS-MODULE-RUNTIME -- Module identity, admission, provider discovery and Runtime handoff requirements.
- LOGOS-MODULE-LOADER -- Realization strategy, placement and implementation-binding definitions.
- LOGOS-MODULE-SYSTEM-BCP -- Selected profiles and deployment-convention requirements.

### Informative

- LOGOS-MODULE-CAPABILITY-AUTHORITY -- Ownership of authority decisions, grants and audit material.
- LOGOS-MODULE-SECURITY-CONSIDERATIONS -- Integrated threat model.

[RFC 6234]: https://www.rfc-editor.org/rfc/rfc6234
[FIPS 205]: https://csrc.nist.gov/pubs/fips/205/final
[RFC 8949]: https://www.rfc-editor.org/rfc/rfc8949
[RFC 9052]: https://www.rfc-editor.org/rfc/rfc9052
[DSSE v1]: https://github.com/secure-systems-lab/dsse/blob/master/envelope.md [DSSE Protocol]: https://github.com/secure-systems-lab/dsse/blob/master/protocol.md [in-toto Attestation v1]: https://github.com/in-toto/attestation/blob/main/spec/v1/ [SLSA v1.2]: https://slsa.dev/spec/v1.2/ [SLSA Source v1.2]: https://slsa.dev/spec/v1.2/source-requirements

---

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).
