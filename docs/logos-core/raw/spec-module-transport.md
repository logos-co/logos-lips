# LOGOS-MODULE-TRANSPORT

| Field        | Value                                                         |
|--------------|---------------------------------------------------------------|
| Name         | Logos Module Transport                                        |
| Slug         | 305                                                           |
| Status       | raw                                                           |
| Category     | Standards Track                                               |
| Editor       | ksr <ksr@status.im>                                           |
| Contributors | Jarrad Hope <jarrad@status.im>, Jacek Sieka <jacek@status.im> |

## Abstract

This specification defines the `logos.transport` message envelope and protocol semantics for inter-process and remote Logos module communication.

The message types and their CBOR encodings are fully defined by the CDDL schema in Section 1.
This specification adds only the non-CDDL parts that CDDL cannot express:

1. **Directional message semantics** — which party may send each message and how replies correlate to requests (section 1.4)
2. **Stream binding** — how directional messages are carried over a bidirectional byte stream (sections 2 and 3)
3. **Transport binding** — Unix domain sockets, TLS over TCP and QUIC (sections 8 and 9)

Everything else — message types, field names, value types, error codes —
is defined in the CDDL below.

The CDDL blocks in Section 1 collectively define the `logos.transport` protocol grammar.
This protocol CDDL is not a concrete module schema, interface contract schema, or supporting schema under LOGOS-MODULE-INTERFACE.
It does not participate in Logos schema construction and does not have a Logos schema root.
The `logos.transport.request`, `logos.transport.response`, and `logos.transport.event` declarations are directional Transport messages and do not declare callable module operations.
The envelope references the pinned Logos common definitions `logos.schema_commitment`, `logos.value_commitment`, `logos.error_code`, and `logos.error_detail` for fields shared with module contracts.
The Open Admission proof context references `logos.runtime.admission_reference`, `logos.runtime.export_reference` and `logos.runtime.route_id` from Runtime Types.
It also references `logos.runtime_control.route_access` from Runtime Control.
Those references do not make the envelope a supporting-schema dependency.
The envelope may use RFC 8610 constructs that LOGOS-MODULE-INTERFACE reserves for protocol use or prohibits in Logos schema documents.

This spec is intentionally thin.
The Logos transport protocol is defined as directional Logos deterministic CBOR messages.
A stream transport is one binding of those messages onto a bidirectional,
long-lived byte stream; it is not the only possible binding.
Open Admission over QUIC uses native streams for separate sessions and correlates requests within each stream under Section 7.

This spec is ONLY relevant when modules communicate over sockets (inter-process or remote).
In direct mode (in-process), calls go through C function pointers and this protocol is not used.
See LOGOS-MODULE-INTERFACE for the interface definition format and LOGOS-MODULE-RUNTIME for module admission, lifecycle, routing, and the process model.

This transport does **not** define a different module contract.
It is one runtime realization of the same interface contract defined in LOGOS-MODULE-INTERFACE.
A conforming implementation MUST preserve the same method names, event names, schema-defined payload shapes, and success/error semantics that would apply in direct mode.

## Requirements Language

Uppercase requirement keywords in this specification follow BCP 14 [RFC 2119] [RFC 8174].
Lowercase forms retain their ordinary English meanings.

## 1. Message Envelope

All messages are CBOR-encoded maps.
Each top-level message map carries a required compact message-kind field at integer key `0`.
This field identifies the transport message type.
All other top-level keys defined by this specification are text-string keys.
Under the mandatory deterministic map-key order,
the one-byte encoding of integer key `0` sorts before every text-string key.
A valid message therefore carries key `0` as the first map entry after the definite-length map header.
A receiver MAY select the message kind after parsing only the map header and first key-value pair,
without generically decoding the complete map or making a second pass.
A receiver MUST reject a message whose first map entry is not key `0`.

### 1.1 Primitive Types

```cddl
; -- primitive types used in the envelope --

logos.transport.module-name       = tstr .size (1..64)
logos.transport.method-name       = tstr .size (1..128)
; Exact schema event identifier from the module's CDDL, e.g.
; "storage.started_event".
logos.transport.event-name        = tstr .size (1..128)
logos.transport.call-id           = uint
logos.transport.subscription-id   = uint
logos.transport.authorization-material = bstr

; This block is the owning registry for transport message-kind values.
; Other Logos specifications may cite these values but do not allocate them.
logos.transport.message-kind      = 0..11

logos.transport.message-kind-hello       = 0
logos.transport.message-kind-request     = 1
logos.transport.message-kind-response    = 2
logos.transport.message-kind-subscribe   = 3
logos.transport.message-kind-unsubscribe = 4
logos.transport.message-kind-event       = 5
logos.transport.message-kind-error       = 6
logos.transport.message-kind-cancel      = 7
logos.transport.message-kind-subscription-result = 8
logos.transport.message-kind-subscription-end = 9
logos.transport.message-kind-session-renewal = 10
logos.transport.message-kind-session-renewal-result = 11
```

### 1.2 Message Types

| Kind | Type        | Direction        | Purpose                            |
|------|-------------|------------------|------------------------------------|
| 0    | Hello       | Both             | Peer identification, authorization, and contract binding |
| 1    | Request     | Caller -> Callee | Method invocation                  |
| 2    | Response    | Callee -> Caller | Method result or error             |
| 3    | Subscribe   | Caller -> Callee | Register for event notifications   |
| 4    | Unsubscribe | Caller -> Callee | Cancel event subscription          |
| 5    | Event       | Callee -> Caller | Async event notification           |
| 6    | ProtocolError | Either           | Protocol-level error               |
| 7    | Cancel      | Caller -> Callee | Abort an in-flight request         |
| 8    | SubscriptionResult | Callee -> Caller | Complete Subscribe or Unsubscribe |
| 9    | SubscriptionEnd | Callee -> Caller | End one active subscription |
| 10   | SessionRenewal | Caller -> Callee | Renew authorization for the established remote provider session |
| 11   | SessionRenewalResult | Callee -> Caller | Complete one session renewal exchange |

### 1.3 Message Definitions

`{ * tstr => any }` is used for the `params`, `result`, and `data` fields because the Transport layer carries payloads without knowing their concrete module schemas.
The Transport envelope is protocol CDDL rather than a Logos schema document, so the schema type restrictions in LOGOS-MODULE-INTERFACE Section 1.7 do not apply to it.
Validation against the concrete module schema happens at the module layer after the Transport layer delivers the message.

The message maps below are closed.
A receiver MUST reject an unknown field with ProtocolError `INVALID_PARAMS`.
An incompatible envelope change requires a separately named transport profile and is not negotiated within this protocol.

```cddl
; -- Hello --
; Peer identification, authorization, and contract binding.
; Stream bindings use Hello during connection establishment.

logos.transport.hello = {
    0:              logos.transport.message-kind-hello,
    module:         logos.transport.module-name,
    token:          logos.transport.authorization-material,
    schema:         logos.schema_commitment,
}

; -- Open Admission on a separate provider connection --

logos.transport.open-provider-token = {
    ticket: logos.transport.session-ticket,
    proof: bstr .size 32,
}

logos.transport.open-provider-proof-context = {
    admission: logos.runtime.admission_reference,
    export: logos.runtime.export_reference,
    route: logos.runtime.route_id,
    expected_contract: logos.schema_commitment,
    access: logos.runtime_control.route_access,
    ticket_digest: bstr .size 32,
    provider_channel_binding: bstr .size 32,
}

; -- Request --
; A method call. Params is a CBOR map whose concrete schema is defined
; by the module's .cddl file (see LOGOS-MODULE-INTERFACE section 1.4).
; The method field carries the bare method name defined by
; LOGOS-MODULE-INTERFACE.
; It does not carry the schema namespace or schema root.
; The established provider session supplies the selected provider,
; selected contract, consumer, route, and allowed method roots.
; The transport layer uses a generic map type here; schema validation
; happens at the module layer against the concrete request type.

logos.transport.request = {
    0:          logos.transport.message-kind-request,
    id:         logos.transport.call-id,
    method:     logos.transport.method-name,
    params:     { * tstr => any },
    commitment: logos.value_commitment,
}


; -- Response --
; Reply to a Request. Exactly one of "result" or "error" MUST be present.
; The result map's concrete schema is defined by the module's .cddl file.
; Schema validation happens at the module layer.
;
; CDDL cannot express "exactly one of two optional fields" directly.
; We use two variants in a choice:

logos.transport.response = logos.transport.response-ok / logos.transport.response-err

logos.transport.response-ok = {
    0:          logos.transport.message-kind-response,
    id:         logos.transport.call-id,
    result:     { * tstr => any },
    commitment: logos.value_commitment,
}

logos.transport.response-err = {
    0:     logos.transport.message-kind-response,
    id:    logos.transport.call-id,
    error: logos.transport.error-payload,
}


; -- Subscribe --
; Register interest in a named event.

logos.transport.subscribe = {
    0:     logos.transport.message-kind-subscribe,
    id:    logos.transport.subscription-id,
    event: logos.transport.event-name,
}


; -- Unsubscribe --

logos.transport.unsubscribe = {
    0:  logos.transport.message-kind-unsubscribe,
    id: logos.transport.subscription-id,
}


; -- Subscription Result --
; Complete one Subscribe or Unsubscribe operation.

logos.transport.subscription-operation =
      logos.transport.message-kind-subscribe
    / logos.transport.message-kind-unsubscribe

logos.transport.subscription-result =
      logos.transport.subscription-result-ok
    / logos.transport.subscription-result-err

logos.transport.subscription-result-ok = {
    0:         logos.transport.message-kind-subscription-result,
    id:        logos.transport.subscription-id,
    operation: logos.transport.subscription-operation,
}

logos.transport.subscription-result-err = {
    0:         logos.transport.message-kind-subscription-result,
    id:        logos.transport.subscription-id,
    operation: logos.transport.subscription-operation,
    error:     logos.transport.error-payload,
}


; -- Subscription End --
; End one active subscription while the session continues.

logos.transport.subscription-end = {
    0:     logos.transport.message-kind-subscription-end,
    id:    logos.transport.subscription-id,
    error: logos.transport.error-payload,
}


; -- Event --
; Async event notification to a subscriber. Data is a CBOR map whose
; concrete schema is defined by the module's .cddl file (see
; LOGOS-MODULE-INTERFACE section 1.5). Schema validation at module layer.

logos.transport.event = {
    0:          logos.transport.message-kind-event,
    sub:        logos.transport.subscription-id,
    event:      logos.transport.event-name,
    data:       { * tstr => any },
    commitment: logos.value_commitment,
}


; -- ProtocolError message --
; Protocol-level error not tied to a specific Request.

logos.transport.protocol-error = {
    0:        logos.transport.message-kind-error,
    code:     logos.error_code,
    ? message: tstr .size (0..512),
    ? detail: logos.error_detail,
}


; -- Cancel --
; Abort an in-flight request.

logos.transport.cancel = {
    0:  logos.transport.message-kind-cancel,
    id: logos.transport.call-id,
}


; -- Shared status codes --
; Shared status codes and encoded detail are defined by
; LOGOS-MODULE-INTERFACE Section 5.1.
; Transport defines no additional status-code registry.

logos.transport.error-payload = {
    code:     logos.error_code,
    ? message: tstr .size (0..512),
    ? detail: logos.error_detail,
}

; Defined by LOGOS-MODULE-INTERFACE Section 5.1:
; logos.error_code =
;     0 / 1 / 2 / 3 / 4 / 5 / 6 / 7 / 8 / 9


; -- Established remote provider session renewal --

logos.transport.session-exchange = uint
logos.transport.session-revision = uint
logos.transport.session-ticket = bstr .size 32

logos.transport.session-renewal = {
    0:        logos.transport.message-kind-session-renewal,
    exchange: logos.transport.session-exchange,
    revision: logos.transport.session-revision,
    ticket:   logos.transport.session-ticket,
}

logos.transport.session-renewal-result =
      logos.transport.session-renewal-result-ok
    / logos.transport.session-renewal-result-err

logos.transport.session-renewal-result-ok = {
    0:          logos.transport.message-kind-session-renewal-result,
    exchange:   logos.transport.session-exchange,
    revision:   logos.transport.session-revision,
    expires_at: uint,
}

logos.transport.session-renewal-result-err = {
    0:        logos.transport.message-kind-session-renewal-result,
    exchange: logos.transport.session-exchange,
    revision: logos.transport.session-revision,
    error:    logos.transport.error-payload,
}

; -- Top-level message union --

logos.transport.message = logos.transport.hello
        / logos.transport.request
        / logos.transport.response
        / logos.transport.subscribe
        / logos.transport.unsubscribe
        / logos.transport.subscription-result
        / logos.transport.subscription-end
        / logos.transport.event
        / logos.transport.protocol-error
        / logos.transport.cancel
        / logos.transport.session-renewal
        / logos.transport.session-renewal-result
```

`protocol-error.code` and `error-payload.code` MUST be nonzero.
When `message` is present,
it is human-readable diagnostic text with no machine-readable semantics.
Its absence does not change the meaning of `code`.
When either structure contains `detail`,
the receiver MUST validate its length, deterministic encoding, and error-specific root
as required by LOGOS-MODULE-INTERFACE Section 5.1.
A message containing disallowed or invalid detail is invalid.

### 1.4 Directional Message Semantics

The Logos transport protocol is defined as directional Logos deterministic CBOR messages between a caller and a callee.
The caller is the party invoking methods or subscribing to events.
The callee is the party exposing the module interface.

Caller-to-callee messages:

- `Hello`
- `Request`
- `Subscribe`
- `Unsubscribe`
- `Cancel`
- `SessionRenewal`
- `ProtocolError`

Callee-to-caller messages:

- `Hello`
- `Response`
- `SubscriptionResult`
- `SubscriptionEnd`
- `Event`
- `SessionRenewalResult`
- `ProtocolError`

`Request` and `Response` messages are correlated by `id`.
The caller assigns the request `id`; the callee echoes that `id` in exactly one `Response`.

`Subscribe`, `Unsubscribe`, `SubscriptionResult`, and `Event` messages
are correlated by subscription `id`.
The caller assigns the subscription `id`; the callee includes that value in the corresponding `SubscriptionResult` and matching `Event` messages.
`SubscriptionResult.operation` identifies the completed control operation.

These directional semantics are independent of the carrier.
The stream binding defined in this specification carries both directions over one long-lived bidirectional byte stream.
Other bindings, such as an HTTP-style request-oriented binding, would need a separate specification to define how these directional messages are mapped to that carrier.

---

## 2. Stream Binding

For Open Admission over QUIC, the connection and socket rules in Sections 2 through 7 apply to each bidirectional application stream separately.
Section 8.4.3.2 defines how stream termination affects the underlying QUIC connection.

### 2.1 Stream Framing

The stream binding carries directional transport messages over a bidirectional byte stream such as a Unix domain socket or TCP connection.
Messages over a stream binding MUST be length-prefixed.
Each message is preceded by a 4-byte big-endian unsigned integer indicating the byte length of the following CBOR-encoded message:

```
+--------+--------+--------+--------+------- ... -------+
|       length (uint32, big-endian) |  CBOR message      |
+--------+--------+--------+--------+------- ... -------+
```

The 4-byte length prefix can represent frame lengths up to 4,294,967,295 bytes.
This is the framing ceiling, not a recommended operational message size.

Implementations MUST enforce a configured maximum accepted frame size for resource safety.
For the Open Admission profiles in Section 8.4.3, both peers MUST use an 8 KiB frame-body maximum for the first frame in each direction of each session.
For all other frames, the configured maximum accepted frame-body size MUST be at least 16 MiB.
On reading a length prefix greater than the applicable maximum, the receiver MUST NOT allocate or read the declared body.
The receiver MUST send ProtocolError `INVALID_PARAMS` when the connection remains writable and MUST then close the connection.
Every in-flight call on that connection fails locally with `TRANSPORT_ERROR` as defined in Section 3.2.

Logos module interfaces MUST NOT require single Transport messages larger than 16 MiB unless deployment-specific configuration, a Transport binding, or a future protocol extension specifies a larger supported size.
A schema that admits larger values does not raise that limit.
A schema-valid value whose message exceeds the limit fails under the sender rules below even when the same call succeeds in direct mode; that failure reports a resource limit and does not change the meaning of the contract's results.
A contract whose values can exceed the limit should bound them with `.size` or transfer them in parts.

Before writing any part of a frame, the sender MUST ensure that its complete deterministic-CBOR body fits the peer-supported maximum, including the envelope and commitments but excluding the four-byte prefix.
Except where the 8 KiB maximum applies, the sender MUST use 16 MiB unless support for a larger limit is separately established.
An oversized ordinary Request MUST NOT be sent and MUST fail its local invocation with `MODULE_ERROR`.
An oversized successful Response MUST be replaced by a correlated `response-err` carrying `MODULE_ERROR` without validation detail; that size failure alone MUST NOT close the session when the error Response can be sent.
If the failure Response cannot be sent, Section 3.2 governs connection termination.
An oversized Event MUST NOT be committed or partially sent to the affected connection.
Its publication boundary MUST report failure where that boundary permits it; otherwise the sender MUST send ProtocolError `TRANSPORT_ERROR` when writable and close the affected connection.
An already committed Event MUST NOT be silently discarded.
These checks apply per destination and do not make a multicast publication atomic.
Other control or establishment messages must also fit; inability to send them fails the corresponding establishment or connection without inventing a correlated method result.
These stream limits do not impose a new direct-mode payload limit.

### 2.2 Message Ordering

Messages on a single stream connection are processed in order.
However, multiple requests may be in flight simultaneously (multiplexed by `logos.transport.call-id`).
The callee MAY send responses out of order relative to requests (e.g. a
fast synchronous call may return before a slow one started earlier).

### 2.3 Deterministic CBOR

All messages MUST be encoded using Logos deterministic CBOR as specified in LOGOS-MODULE-INTERFACE section 4.4.
The transport layer MUST validate the message envelope:
frame length, deterministic CBOR, payload depth, known message-kind, required envelope fields, envelope field types, message direction, and connection state.
Payload-depth validation MUST apply LOGOS-MODULE-INTERFACE Section 4.5.1 to `params`, `result`, and `data`.
Whole-message depth limits MUST allow at least one additional container level beyond the configured payload-depth limit.
If a received message fails an envelope validation check
and this specification does not define more specific failure behavior,
the receiver MUST NOT dispatch, accept, or deliver the message.
The receiver MUST send ProtocolError `INVALID_PARAMS` when the connection remains writable.
It MUST then close the connection.
For a rejection caused solely by exceeding the payload-depth limit, the ProtocolError MUST omit `detail`.

The receiver MUST enforce the message directions in Section 1.4.
Before the receiving endpoint has completed its part of the Hello exchange, it MUST accept only the Hello or ProtocolError messages permitted by Section 3.1.
A wrong-direction message or an ordinary message processed before that point MUST produce ProtocolError `INVALID_PARAMS` when the connection remains writable, followed by connection closure without dispatch or delivery.
Post-establishment Hello follows Section 3.3.
A well-formed ProtocolError is permitted in either direction during establishment or after establishment; its recipient MUST close the connection without sending another ProtocolError in response.

The transport layer treats schema payload fields (`params`, `result`, and `data`) as opaque CBOR maps after envelope validation.
Payload validation against the target method or event declaration under its defining contract occurs at the schema-aware sending and receiving boundaries.

---

## 3. Connection Lifecycle

### 3.1 Stream Connection Establishment

```
Caller                                  Callee
  |                                        |
  |--- open socket ----------------------->|
  |                                        |
  |--- Hello{module, token, schema} ------>|
  |                                        |
  |<-- Hello{module, token, schema} -------|
  |                                        |
  |    (connection established)            |
  |                                        |
```

1. **Caller opens the carrier connection** at the endpoint selected by the transport profile.
   For a Runtime-established route,
   the caller MUST use the exact endpoint from the invocation descriptor.
   For a shared QUIC provider session under Section 8.4.3.1, the existing Control connection serves that endpoint even if the caller used a different address to reach it.

2. **Caller sends Hello.** Fields:
   - `module`: the callee's selected flat runtime module or endpoint name.
     In this transport specification, "module" includes ordinary modules,
     Logos-defined system modules, runtime-control surfaces, and runtime-host endpoints that expose a Logos interface.
   - `token`: authorization or consumer-binding material defined for this connection
   - `schema`: the selected contract for this provider session.
     Both peers MUST provide the same exact structural schema identity.
     For a runtime-control connection, it identifies the Runtime Control contract.
     For an ordinary module invocation connection, it identifies the ordinary module contract exposed on that connection.
     When the connection is opened for a Runtime-established route,
     this is the route's selected contract.
     If the route selects the provider's primary concrete module contract,
     the field identifies that concrete contract.
     If the route selects an implemented interface contract,
     the field identifies that interface contract rather than the provider's full concrete module contract.
     It does not identify every module provider, facade, or route known behind a runtime.
3. **Callee validates the Hello.**
   After validating framing, deterministic CBOR, the message kind, and the absence of unknown fields,
   the callee MUST perform the following checks in the listed order.
   If more than one check would fail,
   the callee MUST report the outcome of the first failing check.
   - The `module` field MUST be present and well-formed.
     If it is missing or malformed, the callee MUST send ProtocolError `INVALID_PARAMS` when the connection remains writable
     and MUST close the connection without consuming authorization material.
     On a remote listener serving only Runtime Control, a well-formed `module` other than `logos_runtime_control` is treated the same way.
     On a remote listener serving both Runtime Control and ordinary providers, the initial Hello selects Runtime Control if `module` is `logos_runtime_control` and the ordinary provider endpoint otherwise.
     For QUIC, this selection applies only to stream 0.
     Additional streams permitted by Section 8.4.3.1 always use the ordinary provider endpoint.
     The callee MUST NOT reinterpret a failed Hello as a request for the other endpoint.
     On an ordinary protected provider endpoint or a Runtime-owned local system-service endpoint, a well-formed `module` that differs from the provider selected for this connection MUST fail the following ticket check with the non-revealing `NOT_AUTHORISED` outcome required by Section 8.1.
   - The `token` field MUST be present and satisfy the selected endpoint and transport profile.
     A remote intrinsic Runtime Control endpoint uses the consumer-binding rules in LOGOS-MODULE-RUNTIME Section 9.
     For an Open Admission Control Hello, this step checks only that `token` contains exactly one `logos.runtime.export_reference` encoded as Logos deterministic CBOR.
     Export validation and admission evaluation follow the `schema` check.
     An ordinary protected provider route uses the route-ticket validation defined in Section 8.1.
     A Runtime-owned local system-service session uses Section 8.1.2.
     If validation fails,
     the callee MUST send ProtocolError `NOT_AUTHORISED` when the connection remains writable
     and MUST close the connection.
     Ticket validation MUST NOT consume a live ticket.
   - The caller's `schema` MUST equal the selected contract exposed by the callee.
     For a Runtime-established ordinary module route,
     this is the selected contract exposed by that invocation path.
     A provider selected through an implemented interface contract validates against that interface contract for this connection.
     Its primary concrete module contract remains provider metadata exposed by Runtime Control.
     It is not the Transport Hello identity for the interface-selected connection.
     The comparison includes `commitment_model`, `schema_root`,
     `hash_profile`, and `hash_suite`.
     If the callee cannot compute structural schema identity for the selected schema,
     if `schema` is missing or malformed, or if any field differs,
     the callee MUST send ProtocolError `VERSION_MISMATCH` when the connection remains writable
     and MUST close the connection without consuming a live ticket.
     A caller's use of the selected contract does not claim that the caller implements that contract
     and does not grant provider or method authority.
   - For an Open Admission Control Hello, the callee may first check evaluation capacity independently of the requested export.
     It then validates the export and, if valid, requests an admission decision under LOGOS-MODULE-RUNTIME Section 9.3.9.1.
     Once export validation begins, every failure to establish admission produces the same refusal, including policy denial, evaluation failure and capacity exhaustion.
     On refusal, the callee MUST send ProtocolError `NOT_AUTHORISED` when the connection remains writable and close the connection without establishing admission.
   - After all preceding checks succeed,
     the callee MUST atomically redeem authorization material when required by the selected profile.
     A concurrent redemption that has already consumed the ticket produces `NOT_AUTHORISED`.

   If the callee cannot complete a check because evaluation capacity is temporarily unavailable,
   it MUST send ProtocolError `MODULE_ERROR` when the connection remains writable and MUST close the connection;
   ticket consumption follows Section 8.1.
   For an Open Admission Control Hello, this rule applies only to the export-independent capacity check before export validation.

   For an Open Admission Control Hello, both `NOT_AUTHORISED` and `MODULE_ERROR` responses MUST omit `message` and `detail`.

4. **Callee sends Hello response.** Fields:
   - `module`: the callee's selected flat runtime module or endpoint name
   - `token`: response authorization material defined by the selected profile
   - `schema`: the same selected contract accepted from the caller

5. **Caller validates the Hello response.**
   After envelope validation, the caller MUST perform the following module, token, and schema checks in that order and report the first failing check.
   The caller MUST verify that `module` equals the selected name sent in its initial Hello.
   If it differs,
   the caller MUST send ProtocolError `INVALID_PARAMS` when the connection remains writable
   and MUST close the connection.
   It MUST validate `token` according to the selected profile's response rules.
   For an Open Admission Control Hello, the caller validates the `open_admission_result` under LOGOS-MODULE-RUNTIME Section 9.3.9.1.
   If the response token fails those rules, the caller MUST send ProtocolError `NOT_AUTHORISED` when the connection remains writable and MUST close the connection.
   This includes a non-empty response token for a profile that requires it to be empty.
   The caller MUST verify that the callee response includes the same selected contract in `schema`.
   For Runtime-established ordinary module routes,
   this verifies the selected contract for the invocation path.
   It does not validate unrelated contracts implemented by the same backing provider.
   If `schema` differs,
   the caller MUST send ProtocolError `VERSION_MISMATCH` when the connection remains writable
   and MUST close the connection.

6. **Connection is established.** Both parties may now send directional transport messages allowed for their role.

### 3.2 Connection Termination

Either party may close the socket at any time.
On close:

- All in-flight requests receive a synthetic `TRANSPORT_ERROR` response.
- All active subscriptions are cancelled.
- The caller-side handle becomes unusable for ordinary invocation and subscription operations.

The caller-side binding MUST process connection loss as invocation-path termination for its route-handle observer under LOGOS-MODULE-INTERFACE Section 2.5.
The unreleased native handle storage remains valid for terminal-observer registration, response-buffer release and handle release.
This is a local notification and requires no final message from the peer.
It does not change the result classification for outstanding requests.

A synthetic `TRANSPORT_ERROR` does not prove
that the callee did not execute an in-flight request.
The callee may have completed the operation
before the response was lost.

Transport and Runtime MUST NOT automatically replay an ordinary module request after connection loss.
A caller may retry only when the module contract or application semantics make that retry safe.
The retry is a new request on a valid provider session and uses a new transport call identifier.

For a protected remote session,
a renewal exchange MUST NOT continue on another connection and a redeemed route ticket MUST NOT be reused.
The caller obtains a new usable invocation
through route renewal or new route establishment.

Re-establishing a subscription creates a new subscription.
Transport does not replay events missed while the previous session was unavailable
unless the module contract defines an explicit event-recovery mechanism.

### 3.3 Post-Establishment Hello

The Hello exchange is used only during connection establishment.
Renewal of an established remote provider session uses Section 3.5, not a second Hello.
After the connection is established,
each party MUST NOT send another Hello.
A recipient MUST send ProtocolError `INVALID_PARAMS` when the connection remains writable
and MUST close the connection.

### 3.4 Response and Event Correlation

After envelope validation, a Response MUST identify a Request transmitted on that connection for which no terminal Response has yet been received.
A SubscriptionResult MUST match both the identifier and the operation of an outstanding Subscribe or Unsubscribe on that connection.
An Event MUST identify a subscription active according to the received successful SubscriptionResults and MUST name that subscription's selected event.
An Event before successful Subscribe completion or after successful Unsubscribe completion is invalid.
An Event while Unsubscribe is outstanding remains valid until successful completion.
A SubscriptionEnd MUST identify a subscription active according to the received successful SubscriptionResults.
An Event for that identifier after its SubscriptionEnd is invalid.

A message violating these correlation rules, including an unsolicited or duplicate Response or SubscriptionResult, MUST NOT be delivered.
The recipient MUST send ProtocolError `INVALID_PARAMS` when the connection remains writable and MUST close the connection.
A request identifier below the highest transmitted identifier does not by itself establish correlation, because Section 7 permits gaps.

Local timeout, cancellation, or abandonment does not remove the protocol state of a transmitted operation while the connection remains open.
The receiver MUST retain enough information to correlate and validate its eventual result, including the selected response declaration where applicable.
If the local caller no longer awaits a Request's result, the receiver MUST validate and discard its first terminal Response, then retire that outstanding request state.
A later Response for the same identifier is a duplicate.
Sending Cancel does not itself constitute receipt of a terminal Response.

A late matching SubscriptionResult MUST still update protocol subscription state, even if local delivery has been abandoned.
An abandoned local subscription MUST suppress application callbacks, but Events valid under the retained protocol state still require validation before being discarded.
To stop that subscription, the caller MUST complete the Section 5.1 Unsubscribe sequence or close the connection.
Abandonment MUST NOT cause callbacks to access released application state.

Retained correlation state is subject to Section 8.6 limits.
An implementation that cannot retain the state required for an open connection MUST close that connection before discarding the state.
Discarding a late result or Event does not waive any envelope, schema, error-payload, or commitment check.

### 3.5 Established Remote Provider Session Renewal

SessionRenewal and SessionRenewalResult are valid only on the established, authenticated ordinary provider connection defined in Section 8.4 and MUST NOT be dispatched to a module.
For a renewal under LOGOS-MODULE-RUNTIME Section 9.3.16, the caller MUST reserve the fresh ticket for that connection before sending it and MUST NOT retransmit it or use it for Hello, even after refusal or loss of the result.

Each connection starts with exchange number zero and authority revision zero.
The caller sends the current values and MUST keep at most one exchange pending until a valid result arrives or the connection ends, even if the local caller stops waiting.
The callee MUST NOT accept another exchange before committing the preceding result to ordered output.
A result echoes the request's exchange number; success carries the next authority revision and refusal the unchanged revision.
The exchange number advances on every result, including refusal: at ordered output commitment for the callee and at valid receipt for the caller, even if it cannot install the successor.
Neither counter may wrap; if the next exchange would require an unrepresentable increment, the caller MUST NOT start it.
An invalid message, including an overlapping request, wrong counter, or unsolicited or duplicate result, follows Section 2.3: no dispatch or application, ProtocolError `INVALID_PARAMS` when writable, then close that connection.

The callee MUST redeem the ticket once, atomically with replacing the same session's authorization under LOGOS-MODULE-RUNTIME Section 9.3.16, before committing success to ordered output.
The success field `expires_at` is the provider's effective successor authorization expiry in whole milliseconds since the Unix epoch, not the ticket's redemption deadline.
If the callee cannot commit the success result after replacement, it MUST close the connection without rollback or a contradictory refusal.
For a well-formed current exchange refused before replacement, it MUST return one correlated error unless the connection has already become terminal.
The only refusal codes are `NOT_AUTHORISED` for verified authority or ticket failure, `NOT_READY` for readiness loss, and `MODULE_ERROR` for indeterminate authority, capacity exhaustion or internal inability to complete the check.
The caller MUST reject a SessionRenewalResult carrying any other refusal code as an invalid message under Section 2.3.
Refusal alone leaves the predecessor in force at its existing bound; when a result and an independently required terminal diagnostic can both be sent, the result precedes the diagnostic and closure.

Until it installs a valid success under LOGOS-MODULE-RUNTIME Section 9.3.16, the caller MUST NOT admit work beyond the predecessor's verified bound.
If it cannot install the success, it MUST stop admission on that session and close the connection, not revert to the predecessor or apply the result elsewhere.

---

## 4. Request/Response Protocol

### 4.1 Method Calls

```
Caller                                  Callee
  |                                        |
  |--- Request{id:1, method, params, c} --->|
  |                                        |
  |<-- Response{id:1, result, c} -----------|
  |                                        |
```

The caller sends a Request and waits for a Response with the matching `id`.

**Request fields:**
- `id`: caller-assigned according to Section 7
- `method`: the bare method name defined by LOGOS-MODULE-INTERFACE
  (e.g. `"exists"`, `"upload_url"`)
- `params`: a CBOR map matching the method's `_request` schema
- `commitment`: the mandatory payload commitment for `params`

**Response fields:**
- `id`: echoed from the Request
- `result`: a CBOR map matching the method's `_response` schema when the invocation produced a valid contract response
- `commitment`: the mandatory payload commitment for that valid response
- `error`: an `logos.transport.error-payload` when the invocation failed to produce a valid contract response

Exactly one of `result` or `error` MUST be present.
A schema-defined response remains a valid `result`
when it represents an expected domain or application failure.
`response-err.error.code` MUST be nonzero.
An error response MUST NOT contain `commitment`.

The caller MUST generate unique `id` values within a connection.
The callee MUST echo the `id` verbatim.

Every Request, `logos.transport.response-ok`, and Event carries a `logos.value_commitment`.
The commitment covers only the schema-typed `params`, `result`, or `data` value,
not the Transport envelope.
The target method or event's defining contract supplies the schema root, commitment-model revision, hash profile, and hash suite.
The defining schema root is the session's selected contract root except for the well-known `logos.schema` method, whose defining schema root is the pinned Logos common schema root.
The message's method or event declaration identifies the exact request, response, or event-data type.
`schema_subtree_root` MUST equal the subtree root of that type,
and `value_root` MUST be the root of the transmitted value under those exact inputs.
Both roots MUST have the 32-byte digest length required by `logos.hash-suite.blake3-256`.

The schema-aware sending boundary MUST compute the commitment from the validated schema-typed value.
A missing, malformed, or incorrectly sized commitment is an envelope failure under Section 2.3.
After the envelope and identifier checks required by Sections 2.3, 3.4, and 7, the schema-aware receiving boundary MUST apply the following declaration-dependent checks in order.
For Requests, selected-contract method resolution and route access checks under Section 8.1 precede these checks.

1. Compare `schema_subtree_root` with the root of the selected request, response, or event-data declaration under the defining contract.
   A mismatch MUST produce ProtocolError `INVALID_PARAMS` when the connection remains writable, followed by session closure, even if the payload also fails that declaration's schema.
2. Validate the complete payload against that declaration.
   A schema-invalid Request MUST produce a correlated `logos.transport.response-err` with `INVALID_PARAMS`, without dispatch; this failure alone MUST NOT terminate the session.
   Any validation detail MUST follow LOGOS-MODULE-INTERFACE Section 5.1.
   A schema-invalid `logos.transport.response-ok` or Event follows the session-closure rule below.
3. For a schema-valid payload, recompute `value_root` under the exact commitment inputs and compare it with the transmitted root.
   A mismatch MUST produce ProtocolError `INVALID_PARAMS` when the connection remains writable, followed by session closure.

The receiver MUST NOT dispatch, accept, or deliver a payload until all applicable checks succeed.
It MUST NOT trust a root merely because the sending module supplied it.
A schema-invalid payload has no valid value commitment under the selected declaration; the receiver MUST NOT substitute a hash of untyped CBOR bytes to classify a value-root mismatch.
Validation and commitment computation MAY be combined, provided the observable failure classification preserves this order.
Resource-limit failures remain subject to Sections 2.3 and 8.6 and MUST NOT be reported as root mismatches without establishing a mismatch.
A caller awaiting a rejected `logos.transport.response-ok` receives `TRANSPORT_ERROR` on session closure.

A `logos.transport.response-ok` or Event whose payload fails its declared response or event schema MUST also be rejected without accepting or delivering that payload.
The schema-aware receiving boundary MUST send ProtocolError `INVALID_PARAMS` when the connection remains writable and MUST close the affected provider session.
This rule applies even when the invalid payload prevents recomputation of its value commitment.
Connection termination follows Section 3.2, including `TRANSPORT_ERROR` for outstanding requests; an invalid Event is never delivered to a subscription handler.

A payload commitment is not a verified-view proof.
Because the complete schema-typed value is already present in the same message,
a Merkle reconstruction path would duplicate information without strengthening verification.
A module contract that intentionally exchanges a partial disclosure
MUST declare the applicable `verified-view` value in its own method or event schema.
Retained call evidence uses the container defined by LOGOS-MODULE-CAPABILITY-AUTHORITY.

### 4.2 Error Responses

```
Caller                                  Callee
  |                                        |
  |--- Request{id:2, method, params, c} --->|
  |                                        |
  |<-- Response{id:2, error:{code, msg}} --|
  |                                        |
```

If the callee cannot produce a valid contract response,
it returns `logos.transport.response-err` with an `error` field
instead of `logos.transport.response-ok` with a `result` field.
An expected domain or application failure defined by the selected response schema MUST be returned in `response-ok.result`
and MUST NOT be converted to `logos.transport.response-err`.
The error code MUST be nonzero.
When `detail` is present,
it MUST satisfy the code-specific rules in LOGOS-MODULE-INTERFACE Section 5.1.

---

## 5. Event Subscriptions

Message definitions: see Section 1.3
(Subscribe kind 3, Unsubscribe kind 4, Event kind 5, and SubscriptionResult kind 8).

### 5.1 Subscription Lifecycle

The caller assigns a `logos.transport.subscription-id` that is unique for the lifetime of the connection.
Successful session renewal preserves active subscriptions, their identifiers, delivery order, and the connection's used-identifier history; renewal alone MUST NOT produce SubscriptionEnd.
A caller MAY subscribe to the same event more than once by using distinct identifiers.
The caller MUST keep at most one subscription-control operation outstanding for one identifier.
After sending Subscribe or Unsubscribe,
the caller MUST wait for its `SubscriptionResult`
before sending another control operation for that identifier.

Unless the connection is terminated, the callee MUST return exactly one `SubscriptionResult` for each syntactically valid Subscribe or Unsubscribe, with the same identifier and matching `operation`.
A successful result contains no `error`.
A failed result contains `error` with a nonzero shared invocation-failure code
and MUST leave the subscription state unchanged.
`SubscriptionResult` carries no payload commitment.

After envelope validation, the callee MUST apply the overlap and identifier checks below before resolving the event name or checking event-subscription access.

For a Subscribe, the callee MUST resolve the event name only under the session's selected contract
and enforce the route's event-subscription access before activation.
An event name outside the selected contract and a selected-contract event outside the route's allowed event-subscription scope MUST both produce a failed `SubscriptionResult` with error code `NOT_AUTHORISED` and leave the subscription state unchanged.
The callee MUST NOT resolve the event name against the backing provider's other contracts.

For this section, a message is committed when the callee accepts it into the connection's ordered output sequence.

If the callee processes a subscription-control operation for an identifier while the preceding operation's result for that identifier has not been committed, it MUST reject the overlap with ProtocolError `INVALID_PARAMS` when the connection remains writable and close the connection.
It MUST NOT send a SubscriptionResult for the overlapping operation.
This check takes precedence over the identifier-misuse checks below.
It depends on the callee's pending operation state, not on knowledge of whether the caller has received a committed result.

Otherwise, a Subscribe reusing an identifier from any earlier syntactically valid Subscribe on the connection MUST produce a failed SubscriptionResult with `INVALID_PARAMS` and leave the active subscription state unchanged.
The identifier remains used even if the earlier Subscribe failed or the subscription has since ended.
An Unsubscribe naming no active subscription MUST likewise produce a failed SubscriptionResult with `INVALID_PARAMS` and leave the active subscription state unchanged.
The callee MUST retain enough identifier history to enforce non-reuse for the connection's lifetime, subject to Section 8.6; it MUST close the connection before discarding history needed for this check.

Successful Subscribe completion is the subscription activation linearization point.
The callee MUST commit `subscription-result-ok`
before committing the first matching Event for that identifier.
An event committed before activation does not belong to the subscription.
After receiving the successful result,
the caller may treat the subscription as active.

Successful Unsubscribe completion is the subscription deactivation linearization point.
Before committing `subscription-result-ok`,
the callee MUST commit every matching Event already accepted for that subscription.
After committing the successful result,
it MUST NOT commit another Event for that identifier.
After receiving the successful result, the caller has received every Event committed before deactivation.
Receipt does not require application handlers to have run.
Handler execution and successful unsubscription return follow LOGOS-MODULE-INTERFACE Section 2.5.

Closing the connection terminates all of its subscriptions
without requiring individual results.
The callee ends one active subscription while the session continues by committing a SubscriptionEnd for its identifier after the last Event it commits for that subscription.
The callee MUST do so, with error code `NOT_AUTHORISED`, when the caller's authority to receive that event ends while the route remains usable; this revision defines no other cause.
The caller MUST reject a SubscriptionEnd carrying any other code as an invalid message under Section 2.3.
A SubscriptionEnd carries no payload commitment, and the identifier remains used.
An Unsubscribe for a subscription that the callee has ended with a SubscriptionEnd MUST produce a successful SubscriptionResult.
The caller's binding reports the end under LOGOS-MODULE-INTERFACE Section 2.5.
Ordering is scoped to one connection.
Transport defines no ordering between a subscription operation on one connection
and an event-triggering action on another connection.

**State synchronization.**

The subscription lifecycle defines a delivery boundary
but does not by itself provide a current-state snapshot.
A contract that promises race-free current-state reconstruction
from a snapshot and subsequent events
MUST define one of these synchronization models:

- Snapshot plus revision.
  The snapshot response and every event used for reconstruction
  carry revisions from one ordered revision domain.
  The contract defines which revisions the snapshot includes,
  how a consumer reconciles events buffered around the snapshot request,
  and how it detects and recovers from a revision gap.
- Ordered snapshot and events.
  The contract defines an observation boundary that orders one complete initial snapshot before subsequent change events for that observation.
  It defines the state point represented by the snapshot.
  A watch method using invocation-scoped events can establish this boundary.
  Subscription activation alone does not establish an initial snapshot.

A contract that does not promise current-state reconstruction
need not define either model.
Transport defines no generic snapshot method, revision field,
retained-event log, or recovery protocol.

### 5.2 Event Delivery

Events are one-way and carry no per-event acknowledgement.
A callee MUST NOT silently discard an Event committed to an active subscription.
Transported delivery MAY use bounded buffering.
Accepting an Event into that buffer commits it under Section 5.1.
When output capacity is exhausted, the callee MUST do one of the following:

- delay commitment of additional Events until capacity is available,
  applying backpressure to the publication boundary; or
- send `logos.transport.protocol-error` with `TRANSPORT_ERROR`
  when the connection remains writable and close the connection.

If the connection is no longer writable, the callee MUST close it.
Connection closure is the observable failure boundary
and terminates every subscription on that connection.

An implementation MUST document which overflow actions may occur for transported event output and the conditions selecting them.
The documentation MUST state any applicable wait or timeout bounds, including the absence of a finite bound where applicable, and that connection closure terminates all subscriptions on that connection.
These implementation choices do not permit silently discarding an Event already committed to an active subscription.

For ordinary publication, the callee sends Event messages to every authorized active connection that has matching subscription IDs.
Invocation-scoped publication restricts eligible subscriptions under LOGOS-MODULE-RUNTIME Section 7.3.1.
Eligibility is checked at each individual commitment; a destination that ends during publication may prevent delivery to some initially eligible subscriptions.
Previously committed Events retain the buffering and failure rules above.
The `sub` field is scoped to the connection that created the subscription.
Neither publication mode adds a Request identifier to an Event or changes its payload commitment.

The `data` field is a CBOR map matching the event's `_event` schema
(see LOGOS-MODULE-INTERFACE section 1.5).
The `commitment` field is mandatory
and binds `data` according to the payload-commitment rules in Section 4.1.

Events are an asynchronous one-way notification mechanism with schema-defined payloads, not a second RPC channel.
They are intended for progress, completion, state-change, and other one-way notifications.
Methods remain request/response.
A callee MUST NOT require an Event message as a reply path for a method invocation.

### 5.3 Long-Running Operations

A method that produces one delayed result uses one Request and its eventual final Response.
The provider may complete native processing synchronously or use deferred completion under LOGOS-MODULE-INTERFACE.
Neither case requires an acknowledgement method, a job identifier or an event subscription merely to return that result.

When intermediate notifications are needed, the caller activates their subscriptions before starting the invocation.
The provider may publish ordinary events or invocation-scoped events according to the contract's disclosure requirements and LOGOS-MODULE-RUNTIME Section 7.3.
An event may arrive before the caller's native submission operation returns.
The contract MUST NOT require a provider-generated identifier available only in the final Response to be the sole means of recognizing an earlier event.
Event correlation does not grant authority.

A contract may instead define a resource whose lifetime spans method invocations, with methods to start, inspect, read or cancel it.
An acknowledgement is then the final Response of the method that creates or starts the resource.
Any later invocation-scoped events require another active invocation, such as a method that watches the resource.
Cancelling that watch ends observation; it does not cancel the resource unless the contract explicitly assigns that effect.
Ordinary event subscriptions remain independent of these invocations.

These are uses of methods and events, not additional contract declaration kinds.
A contract need not implement a generic job protocol, and an event is not a substitute for a method's final Response.

---

## 6. Cancellation

Message definition: see section 1.3 (Cancel kind 7).

A caller may cancel an in-flight request by sending Cancel with the request's `id`.
The terminal-response linearization point is the commitment of a Response to the connection's ordered output sequence.

If the callee processes Cancel before committing a terminal Response,
it MUST commit exactly one Response with error code `CANCELLED`
and MUST NOT subsequently commit another Response for that request.
The callee SHOULD attempt to stop the operation.
A `CANCELLED` Response does not prove that the operation had no effects.

If the callee commits a terminal Response before processing Cancel,
the Cancel MUST NOT change that Response or cause another Response.

If a Cancel identifier does not identify an in-flight request,
the callee MUST ignore it without emitting a Response or ProtocolError
and MUST leave the connection and request state unchanged.

Transport Event messages identify subscriptions, not requests.
For invocation-scoped publication under LOGOS-MODULE-RUNTIME Section 7.3.1, the provider-side boundary MUST prevent further event commitments through the invocation's destination once it processes Cancel or commits the terminal Response.
This restriction does not retract previously committed Events or cancel the subscription.
It does not affect ordinary publication, another invocation's publication authority or a contract-owned job unless the module contract defines that effect.

The boundary MUST be able to process Cancel without acquiring an ordinary provider-execution slot held by the request being cancelled.
It MUST retain bounded control and output capacity for cancellation or terminate the connection under its existing failure rules.
Committing CANCELLED MUST NOT require provider execution to have stopped.
The implementation chooses its scheduling and numerical capacity limits.

---

## 7. Multiplexing

Multiple requests MAY be in flight on a single socket simultaneously.
Correlation is by `logos.transport.call-id`:

```
Caller                                  Callee
  |                                        |
  |--- Request{id:1, method:"space", c} --->|
  |--- Request{id:2, method:"exists", c} -->|
  |                                        |
  |<-- Response{id:2, result:{...}, c} -----|  (id:2 returns first)
  |<-- Response{id:1, result:{...}, c} -----|
  |                                        |
```

Rules:

- The caller MUST transmit Requests with strictly increasing `id` values on each connection.
  Gaps between consecutive Request `id` values are permitted.
- If no larger `id` is available for a new Request, the caller MUST close the connection without transmitting that Request.
- If a Request's `id` is not greater than the highest Request `id` previously received on the connection,
  the callee MUST NOT dispatch it, MUST send ProtocolError `INVALID_PARAMS` when the connection remains writable, and MUST close the connection.
- The callee need not execute Requests in transmission order.
- The callee MAY respond out of order.
- Cancel identifiers refer to their target Requests and are not part of the Request `id` sequence.
- Event messages for different subscriptions may be interleaved with responses.

---

## 8. Security

### 8.1 Route Authorization Material

Except as specified for a route within one Runtime by LOGOS-MODULE-RUNTIME Section 9.3.16,
route renewal does not by itself replace the authorization decision or expiry of an existing provider session.
Remote session continuation requires the exchange in Section 3.5.
The session MUST end when its bound decision expires or is revoked.
A replacement session requires newly issued authorization material and all establishment checks.

The endpoint and selected profile define the required authorization or consumer-binding material for the initial Hello.
The base envelope permits an empty initial `token` only for a profile that explicitly does not claim protected route authorization.
An empty initial `token` MUST NOT establish a protected local-transport or remote-transport session.
The Hello response token follows the response rules for that endpoint and profile.

The protected ordinary-provider route profile uses a non-empty, opaque, one-time route ticket issued or bound by the Runtime that owns the target provider.
A ticket is redeemed once, either in the first Hello to establish a session or in SessionRenewal under Section 3.5 to renew an established remote session.
It is not a per-call credential and MUST NOT be reused for another exchange or session.

The Runtime that owns the target provider MUST validate the ticket without consuming it.
After all Hello checks succeed and before returning a Hello response or dispatching an ordinary module message,
that Runtime MUST atomically redeem the ticket at the provider endpoint as part of establishing the session.
Validation MUST bind the session to:

- the verified consumer reference;
- under Mutual Runtime Enrollment, the authenticated source Runtime that owns the consumer;
- under Open Admission, the live admission and its exact export;
- the selected provider;
- the selected contract and route access;
- the target endpoint and Runtime route;
- the authority decision;
- expiry and revocation state.

Only one concurrent redemption of the same ticket may succeed.
During establishment, a missing, empty, malformed, invalid, expired, revoked, replayed or incorrectly bound ticket fails the token check under Section 3.1.
No usable session is created and no ordinary module message is dispatched.
A Hello failure before successful ticket redemption MUST NOT consume a live ticket.
Failure after successful redemption MUST NOT restore the ticket.
A caller establishing another provider session MUST obtain a new ticket.
An expired or revoked ticket record MUST be deleted,
and a replayed ticket remains consumed.
A ticket whose stored selected-contract constraint does not match the selected provider session is incorrectly bound and produces `NOT_AUTHORISED`.
When that constraint matches but the Hello `schema` differs,
the failure is the `VERSION_MISMATCH` defined in Section 3.1.

After successful redemption,
the Runtime that owns the target provider MUST enforce the route's method-call,
event-publication, and event-subscription access
at the provider endpoint for the life of the session.
For every Request, that boundary MUST resolve the bare `method` name
under the session's selected contract
and enforce the corresponding method declaration root before calling any provider method code.
It MUST NOT resolve against the backing provider's other contracts.
A name outside the selected contract produces `METHOD_NOT_FOUND` without calling provider method code.
A selected-contract method outside the route's allowed method scope produces `NOT_AUTHORISED`
without calling provider method code.

The provider-side boundary handles an authorized `logos.schema` Request
as selected-contract introspection under LOGOS-MODULE-INTERFACE.
It MUST NOT forward that request to `logos_<module-C>_MODULE_dispatch()`
or a schema-derived per-method C function.
It MUST NOT return the provider's complete call-surface descriptor or disclose a contract document outside the selected contract's required construction input.
Returning a required interface document does not select that interface contract for the session or widen route access.
When route authority expires or is revoked, that Runtime MUST stop admitting new operations and terminate affected subscriptions and the protected session.
In-flight work remains subject to the applicable policy in LOGOS-MODULE-RUNTIME Section 9.3.
A new Request processed during termination MUST receive a correlated `logos.transport.response-err` with `NOT_AUTHORISED`, without dispatch.
A Subscribe or Unsubscribe processed during termination MUST receive a failed SubscriptionResult with `NOT_AUTHORISED` and MUST NOT change subscription state.
Termination MUST NOT wait for another Request or require processing every unread Request.
After any permitted bounded completion of in-flight work, the Runtime MUST send ProtocolError `NOT_AUTHORISED` when the session's stream remains writable and close the session.
The diagnostic MUST NOT disclose the underlying authorization condition beyond the permitted observation scope.
Sending the error MUST be bounded by the implementation's Transport output and timeout limits; failure to send it MUST NOT delay termination indefinitely.
When the route ends through a loss of route readiness, including `route-timeout`, the same termination rules apply with `NOT_READY` in place of `NOT_AUTHORISED`.
No peer acknowledgement is required.
The recipient MUST follow Section 3.2, so requests without a terminal Response still fail with `TRANSPORT_ERROR`; the session error does not prove that those operations had no effects.
A known authorization failure governs subsequent new local operations under LOGOS-MODULE-RUNTIME Section 7.5.

The Hello response MUST NOT echo the one-time route ticket.
The response `token` is empty unless the selected profile defines distinct session-bound response material.

Capability Authority decisions and grant references are not route tickets.
Capability Authority does not issue the final provider-session credential or participate in ordinary module data flow.
The baseline ticket encoding, proof of possession, issuer validation, and lifetime are defined by the profile below.
Another selected security profile MUST define equivalent behavior and a maximum authorization-material size.
Operating-system peer credentials and TLS authentication may strengthen the ordinary provider profile,
but they do not replace route-ticket validation for an ordinary provider session.
Remote Runtime Control connections use the consumer-bound rule defined by LOGOS-MODULE-RUNTIME instead.

LOGOS-MODULE-TRANSPORT defines no provider-enumeration request on an ordinary module endpoint.
Without a valid route ticket bound to one selected provider and contract,
a missing provider, hidden provider, disabled export, invalid route,
and denied provider session MUST produce the same `NOT_AUTHORISED` result and no usable session.
The diagnostic MUST NOT reveal which condition occurred.

Section 8.1.2 defines the separate authorization bindings for Runtime-owned local system-service sessions.
Ordinary consumer-route requirements in this section do not create a consumer or route for those sessions.

#### 8.1.1 Random 256-Bit Route-Ticket Profile

`logos.route-ticket.random-256` is mandatory for ordinary provider sessions over `logos.local.unix-stream` and the remote profiles in Section 8.4.
The ticket is an opaque string of exactly 32 bytes, not a CBOR or COSE object, a Capability Authority decision or a self-contained authorization claim.
A ticket of any other length is malformed.
For local transport and Mutual Runtime Enrollment, the initial provider Hello carries the ticket directly in `token`.
For Open Admission, the initial provider Hello carries the ticket as specified in Section 8.4.3.
SessionRenewal carries the ticket directly in `ticket` for all remote profiles.

The Runtime that owns the target provider is the ticket issuer.
After it has fixed the route constraints and accepted the required allow decision,
it generates 32 uniformly random bytes with a cryptographically secure random generator meeting the requirements of RFC 4086.
If the resulting ticket collides with an unexpired ticket issued by that Runtime,
the Runtime MUST discard it and generate another.

The ticket digest is `logos.hash-suite.blake3-256` applied directly to the 32 ticket bytes, without a CBOR wrapper or a commitment `hash-input` record.
The issuer stores the ticket digest with the complete route constraints listed in Section 8.1.
It MUST protect that record as Runtime authority state
and MUST NOT persist the raw ticket as the lookup key.
The raw ticket may exist transiently only where needed to return the invocation descriptor, establish or renew the session, and redeem the ticket.
A SessionRenewalResult MUST NOT echo the ticket.
It MUST NOT appear in logs, audit records, route observations, or error messages.

The ticket MUST expire no later than the route
and no later than 60 seconds after issuance.
The issuer evaluates this short lifetime with its own monotonic clock,
so cross-host clock skew does not apply.
Expiry or loss before redemption requires route renewal or new route establishment;
the same ticket is never reissued.

The provider-side Runtime computes the ticket digest and looks up the matching live record without consuming it.
It MUST verify every stored route constraint against the authenticated connection and selected provider session.
For Mutual Runtime Enrollment, the authenticated source Runtime MUST match the route consumer's `runtime_instance_id` stored in the record.
For Open Admission, the target Runtime MUST verify the session's binding to the live admission and export identified by the ticket record.
Possession of the ticket alone is insufficient for either remote admission profile.
For `logos.local.unix-stream`, the target Runtime associates the redeemed session with the consumer stored in the ticket record
and MUST NOT accept a caller-supplied replacement consumer identity.

The Runtime MUST atomically consume the record as part of committing session establishment after the Hello checks or replacing session authority after the Section 3.5 checks.
At that same atomic step, Runtime MUST verify that the provider-access decision bound to the ticket remains valid and covers the session's exact route and access.
For Open Admission, it MUST also recheck the live admission and its exact export.
The record becomes consumed before the Runtime returns a successful Hello or SessionRenewalResult or admits module work under the resulting authorization.
If the record is no longer live at that atomic step,
the Runtime MUST report `NOT_AUTHORISED` under the rules for the exchange and MUST NOT establish or extend the session.
The Runtime MUST delete consumed, expired, and revoked ticket records.
After successful redemption, the session remains bound to its authenticated connection and verified route constraints; the raw ticket has no further protocol role.

The ticket itself requires no signing key, MAC key, separate cryptographic nonce, COSE object or algorithm negotiation.
The ticket digest also enters the Open Admission proof for a separate provider connection under Section 8.4.3.
The issuer and verifier are the same Runtime,
which already retains state for atomic one-time redemption and revocation.
A self-contained signed ticket would not remove that state requirement.

#### 8.1.2 Runtime-Owned Local System-Service Sessions

A Runtime-owned system-service binding under LOGOS-MODULE-RUNTIME Section 9 MAY use `logos.local.unix-stream` with the ticket algorithm in Section 8.1.1 and the substitutions defined here.
This case is limited to the Runtime engine invoking a bound local service; it MUST NOT authorize an ordinary module route or a remote session.
The session uses the same framing, message directions, module and contract selection, Hello validation order, payload validation, correlation, and resource limits as other provider sessions.

The provider-side admission context MUST obtain the expected credential kind from protected setup bound to the actual listener or accepted session, independently of the received token.
An ordinary route acceptor MUST NOT redeem a system-service ticket, and a system-service acceptor MUST NOT redeem an ordinary route ticket, even for the same provider and contract.
Selecting the kind by searching alternative ticket stores MUST NOT be permitted.
A dedicated endpoint or a protected realization handoff MAY establish this context; an ordinary caller MUST NOT be able to select or replace it.

The target Runtime issues the ticket only after bootstrap or active policy has authorized the system-service binding.
Instead of a module consumer, ordinary route, and provider-access decision, the ticket record MUST bind the issuing Runtime, system-service binding, exact local provider realization, endpoint, selected contract, permitted methods and events, and binding validity and revocation state.
The record MUST identify its system-service purpose explicitly.
The random generation, collision rejection, 32-byte token, BLAKE3-256 lookup digest, secret handling, monotonic lifetime, validation before consumption, single redemption, and record deletion rules of Section 8.1.1 apply unchanged.
The ticket MUST expire no later than the binding and no later than 60 seconds after issuance.
After expiry or loss, Runtime may issue a new ticket only while that exact binding remains authorized; it MUST NOT renew an ordinary module route or reissue the same ticket.

Runtime MUST deliver the ticket only to its protected engine invocation context through authenticated setup.
Sharing an operating-system identity does not by itself authorize another process or module to obtain it.
The caller MUST complete Section 8.2 peer verification before disclosing the ticket.
The target MUST validate every stored binding against the actual session, selected module, exact contract, and current provider realization before atomically redeeming the ticket.
Redemption and admission MUST be ordered with binding invalidation and replacement so a superseded or unauthorized binding cannot establish or use a session.
Invalid, stale, expired, replayed, or wrong-purpose material MUST produce ProtocolError `NOT_AUTHORISED` and no usable session.
The remaining Hello checks and error precedence follow Section 3.1; the response token MUST be empty.

The provider-side boundary MUST enforce the binding's allowed method and event scope throughout the session.
An event or method outside that scope MUST NOT be delivered or dispatched.
Method and subscription access failures use the ordinary `NOT_AUTHORISED` outcomes without widening the binding.
Binding expiry or revocation follows Section 8.1's admission-stop, bounded notification, and session-termination rules, with the system-service binding replacing the ordinary route.
No module consumer, ordinary route, or general engine authority is created by redemption.

### 8.2 Protected Unix-Stream Profile

A shared operating-system user identity is not an isolation boundary between processes of that identity.
Private directory mode bits and matching user or group credentials alone do not prevent a same-identity process from replacing a socket pathname or impersonating its endpoint.
A deployment claiming protection from such processes MUST establish endpoint and credential protection that prevents that substitution and unauthorized credential access, or fail the placement.
A bare process identifier alone MUST NOT establish that protection.
The protected binding must identify the actual trusted endpoint with the required lifetime and race protections, including when listener creation and serving occur in different processes.

Except for Windows applicability under Section 8.2.1, `logos.local.unix-stream` is the mandatory protected local-transport profile for systems that support Unix-domain stream sockets.
It uses the stream framing in Section 2 and the route-ticket profile in Section 8.1.1.

For an ordinary module route, the invocation descriptor carries the exact socket path and one 32-byte route ticket.
For a Runtime-owned system-service session, protected setup supplies the exact path and ticket under Section 8.1.2.
Runtime MUST create a per-instance directory accessible only to Runtime and explicitly launched or authorized consumers.
The directory mode MUST be `0700` on POSIX filesystems.
Runtime MUST reject a pre-existing endpoint path and MUST NOT follow, remove, or replace a symbolic link or another filesystem object at that path.
Under the expected Runtime operating-system identity,
Runtime MUST create and bind the Unix socket and place it in the listening state before transferring its open descriptor through the selected realization mechanism.
The Module Host MUST serve only that transferred listener and MUST NOT bind or substitute another endpoint.
Before accepting the endpoint or marking the provider ready,
Runtime MUST validate the exact transferred listener and its directory, path type, symbolic-link absence, ownership, and listening state.
Failure to transfer the listener securely through a selected placement MUST fail that placement and MUST NOT cause an isolation downgrade.

The protected Runtime context supplying the route descriptor or system-service setup MUST establish the expected Runtime operating-system identity for the caller.
The caller MUST connect to that exact path and verify the connected peer as that identity through `SO_PEERCRED`, `getpeereid()`, or an equivalent operating-system mechanism.
This verification MUST succeed before the caller sends its first Hello or otherwise discloses the route ticket.
On mismatch, the caller MUST close the connection without disclosing or consuming the ticket and report `TRANSPORT_ERROR`.
Runtime MUST fail the affected route or system-service session establishment, and the ticket MUST NOT be accepted after that failure.
An implementation that cannot perform an equivalent peer-identity check does not conform to this profile.

After successful peer verification, the caller MUST place the ticket in its first Hello.
The selected contract in that Hello MUST equal the route's expected contract or the contract of the system-service binding, as applicable.
The target Runtime MUST redeem the ticket before returning a Hello response or dispatching module code.
The response token is empty.
One connection carries one provider session, and connection loss ends that session.

For an ordinary module route, the ticket is the local proof that the caller received the invocation descriptor through an authorized Runtime path.
Runtime MUST disclose an ordinary route ticket only for delivery to that route's consumer through an authenticated invocation context.
System-service ticket delivery follows Section 8.1.2.
Possession by another process is credential compromise;
the short lifetime, single redemption, protected directory, non-logging rule, and revocation behavior limit that residual risk.
This profile defines no fallback to an empty token or an unprotected local session.

#### 8.2.1 Windows Applicability

On Windows, support for AF_UNIX alone does not establish support for `logos.local.unix-stream`.
A Windows implementation MAY support this profile only when it can satisfy the filesystem protection, listener transfer, and peer-verification requirements for the selected placement.
An unsupported placement MUST fail without an unprotected fallback or isolation downgrade.

Runtime MUST protect the endpoint directory, pathname ancestors, and socket with effective access controls that prevent unauthorized endpoint substitution.
Discretionary access-control lists MUST be non-null and MUST NOT acquire permissive entries through inheritance.
Endpoint-use permission alone MUST NOT grant consumers permission to delete, rename, replace, or change security on the endpoint or its containing directory.
Validation MUST recognize the expected `IO_REPARSE_TAG_AF_UNIX` socket object while rejecting symbolic links, junctions, and other redirection or substitution of the selected path.

Runtime MUST transfer only the already-bound listening socket through restricted inheritance or a target-specific Winsock socket-sharing mechanism supported for that socket and placement.
The protected handoff MUST authenticate the target process and expose no unrelated inheritable handles or reusable sharing material.
The Module Host MUST NOT replace a failed handoff by binding another listener.

Before connection, the caller's protected invocation context MUST establish an independently authenticated reference to the process object that the selected operating-system mechanism identifies for the intended listener.
When using `SIO_AF_UNIX_GETPEERPID`, it MUST retain a handle to that expected process object continuously from before connection through peer verification, preventing identifier reuse.
The observed peer identifier MUST match that process object, whose operating-system identity MUST satisfy the expected Runtime identity.
Opening a process solely from an identifier learned from the connection MUST NOT establish the expected reference.
The handle MUST remain within protected context or carry only the rights required for identity and liveness verification.
If that context cannot supply the reference, the process has ended, or verification fails, the caller MUST close before Hello or ticket disclosure and report the Section 8.2 peer-verification failure.

A Windows implementation MUST establish the peer-query attribution and listener-sharing behavior of its supported operating-system versions and placements before claiming support.
It MUST NOT accept either the listener creator or accepting process opportunistically when the required attribution is unknown.
The local descriptor schema is unchanged; the authenticated process reference belongs to protected implementation-local setup, not caller-supplied descriptor data.

### 8.3 CBOR Validation

All incoming CBOR MUST be validated before processing:

- Reject malformed CBOR with `INVALID_PARAMS`
- Reject a length prefix exceeding the size limit before body allocation, send `INVALID_PARAMS` when the connection remains writable, and close the connection as defined in Section 2.1
- Reject non-deterministic CBOR anywhere in the message, including `params`, `result`, and `data` (unsorted keys, non-shortest integers), with `INVALID_PARAMS`
- Reject unknown or unallocated message-kind values with `INVALID_PARAMS`
- Validate required envelope fields and envelope field types

For a Hello, required-field and field-type failures are evaluated in the field order defined in Section 3.1.
The framing, deterministic-CBOR, message-kind, and unknown-field checks above take precedence over those field checks.
The unknown-field check applies to the top-level Hello map; an unknown key inside `schema` or a wrongly typed `token` is a failure of that field's check.

Envelope validation under Section 2.3 does not include validation of `params`, `result`, or `data` against their declarations.
Those payload maps MUST be validated against the target method or event declaration under its defining contract at the schema-aware receiving boundary.
Schema validation at any of those boundaries describes payload shape only.
It MUST occur after the target method and its allowed declaration root are established,
and it MUST NOT authorize a Request or widen the session's route access.
Schema text received through `logos.schema` is subject to the dynamic-schema limits
and resolver restrictions in LOGOS-MODULE-INTERFACE Section 5.3.

### 8.4 Remote Runtime Transport Profiles

These profiles require the caller to establish the carrier to the provider-side listener.
Reachability through NAT, rendezvous, or a relay is deployment-specific unless a separately specified profile defines it.
An intermediary MUST NOT replace required target Runtime authentication or provider-session channel binding.

After input validation and local authorization, the caller MUST classify remote connection failures before Transport Hello as follows for `connect_remote` and `materialize_route`:

| Locally established cause | Local result |
| ------------------------- | ------------ |
| The invocation descriptor selects an unsupported profile or negotiation fails to meet the selected profile's version, ALPN, key exchange, cipher suite or signature scheme requirements. | `VERSION_MISMATCH` |
| The required trust binding, peer identity, certificate validation or proof of private-key possession fails. | `NOT_AUTHORISED` |
| The carrier is unreachable, times out or fails without a more specific established cause. | `TRANSPORT_ERROR` |

Unless a more specific cause is established locally, the caller MUST classify a TLS `handshake_failure` alert received during negotiation as `VERSION_MISMATCH`.
These are local results, not ProtocolError messages.
The caller MUST NOT infer a remote policy or authentication decision from connection loss alone.

Both peers MUST negotiate the TLS 1.3 hybrid key exchange group `X25519MLKEM768` (`0x11EC`) [RFC 10024] on every production remote connection.
This applies to Runtime Control and provider sessions over both TLS/TCP and QUIC under either admission profile.
A peer that cannot verify negotiation of this group MUST terminate the connection before sending or accepting any Logos message and MUST NOT retry with a different group.

For production remote connections, both peers MUST support `TLS_AES_256_GCM_SHA384` and `TLS_CHACHA20_POLY1305_SHA256`.
They MUST negotiate one of these two cipher suites before sending or accepting any Logos message.
QUIC version 1 Initial and Retry packets retain the separate protection defined in [RFC 9001] Section 5.

Each Runtime authenticated by a production remote profile MUST use an ML-DSA-65 end-entity public key and the TLS `CertificateVerify` signature scheme `mldsa65` (`0x0905`) [TLS-MLDSA].
This applies to both Runtimes under Mutual Runtime Enrollment and only to the target Runtime under Open Admission.
Direct trust in the end-entity certificate does not replace proof of private-key possession.

Every signature relied on to validate a certificate path or authenticate signed revocation evidence MUST use ML-DSA-65 [FIPS 204].
ML-DSA-65 public keys and signatures in X.509 certificates and certificate revocation lists follow [RFC 9881].
The trust anchor is a protected input to path validation; its self-signature is not part of the path.

Remote addresses explicitly select a profile under LOGOS-MODULE-RUNTIME Section 9.3.8.
A peer MUST reject a transport and profile mismatch.
An implementation MUST NOT silently substitute another profile or use an unauthenticated carrier.

If a route permits a method whose request or response is marked `_sensitive`,
the peers MUST refuse the remote provider session unless they can establish that every participant on the selected invocation path supports the handling requirements of LOGOS-MODULE-INTERFACE Section 1.4.1.
Each peer MUST verify that the evidence of support covers the actual invocation path before establishing the session.
Transport profile selection, peer authentication and unverified claims of conformance do not establish that support.

On an established remote provider session, the callee MUST process SessionRenewal as specified in Section 3.5.
Both peers MUST bind renewal to the same connection, channel binding and, where applicable, stream.
Renewal requires the same enrolled peer under Mutual Runtime Enrollment or the same live admission and export under Open Admission.

Production remote profiles MUST bind every accepted provider session
to the authenticated TLS or QUIC connection on which it is established.
Before ordinary module dispatch, Runtime MUST verify all of the following:

- the authenticated target Runtime identity matches the Runtime named by the invocation;
- under Mutual Runtime Enrollment, the authenticated source Runtime identity matches the route consumer's `runtime_instance_id`;
- under Open Admission, the route consumer matches the session's live admission reference and the route uses the admitted export;
- the selected remote profile matches the invocation endpoint;
- the accepted schema commitment, including its hash profile and hash suite,
  matches the selected contract; and
- the redeemed ticket matches the route, provider, endpoint, and authenticated connection.

Either peer MUST reject the affected session if any required binding cannot be verified.
Failure to authenticate the connection terminates all sessions on it.
A peer MUST NOT recover from either failure by selecting another remote profile,
an earlier TLS version, an unaccepted hash suite, or an unauthenticated carrier.

A peer MUST NOT establish trust solely from credentials presented during connection establishment.
Before accepting the connection, each verifier MUST obtain the trust anchor and applicable enrollment or target trust binding through explicit policy or authorized provisioning.

Each verifier MUST enforce the certificate validity and revocation requirements of Section 8.4.1 from connection establishment until closure.
This applies to Runtime Control and provider connections.
The certificate deadline is the earliest `notAfter` among the peer's leaf and any intermediate certificates in the validated path.
This includes a directly trusted leaf but excludes a separate trust anchor.
Authentication ends at that deadline, even if a replacement certificate uses the same key.
The verifier can refresh required revocation evidence without reconnecting if there is no gap in coverage.
Neither renewal nor clock rollback extends certificate validity or the freshness of existing evidence.

When a protected trust update takes effect, each verifier MUST recheck the affected connections.
The enrollment or target trust binding for the peer identity and profile must remain active and accept the authenticated leaf public key and the trust anchor used for that connection.
A revision change alone does not invalidate a connection that still satisfies those conditions.

If peer authentication ceases to be valid or required time or status cannot be established,
the verifier MUST immediately stop admitting operations and committing Events on the connection and close it and its dependent sessions.

Loss of a TLS or QUIC connection ends every session it carries.
A redeemed ticket MUST NOT be reused to reconnect.

If QUIC delivers an application stream that the selected profile does not permit,
the receiver MUST terminate that stream without processing Logos messages or consuming a ticket.
This does not override connection errors required by [RFC 9000].

When sending a ProtocolError over QUIC, the sender MUST write it on the affected stream and finish the sending direction before initiating any required connection closure.
This ordering does not guarantee delivery or require waiting for acknowledgement.
QUIC application error codes carry no Logos result.
A receiver MUST NOT interpret them as a ProtocolError or an operation outcome.

#### 8.4.1 TLS Over TCP

`logos.remote.tls-tcp` is mandatory to implement
for production remote transport.
It uses a `tls-tcp` Runtime address
and the stream framing defined in Section 2.
This profile MUST NOT send, negotiate, or require ALPN.

Both peers MUST use TLS 1.3 as specified by [RFC 8446]
and MUST reject negotiation of an earlier TLS version.
The connection MUST use mutual TLS authentication.
Each peer MUST validate the other peer's credential, trust anchor,
and Runtime enrollment before sending or accepting a Transport Hello.
The caller MUST authenticate the target Runtime identity
named by the remote invocation.

For each peer, the verifier MUST select the current active enrollment
for the expected Runtime identity
and `logos.remote.tls-tcp`.
It MUST validate the peer's certificate chain to the trust anchor identified by that enrollment
and require the leaf certificate's DER `SubjectPublicKeyInfo`
to equal one of the enrollment's `subject_public_keys` values.
For an inbound caller whose Runtime identity is not known before TLS authentication,
the accepted public key MUST match exactly one active enrollment under this profile.
No match, multiple Runtime identity matches, a stale or conflicting enrollment,
or a revoked enrollment MUST fail authentication and close the connection.

TLS certificate validation authenticates the enrolled Runtime.

Certificate path validation MUST follow RFC 5280 Section 6.1 under the active enrollment's trust anchor and protected certificate policy.
The verifier MUST check the presented end-entity certificate's validity period using accepted current time, including when that certificate is itself the directly provisioned anchor.
The direct-anchor case requires equality with the provisioned certificate's complete DER encoding; an SPKI match alone does not establish that case.
Support for the direct-anchor case is optional; an implementation that does not support it MUST refuse to provision an end-entity certificate as an anchor.
If end-entity Key Usage is present, it MUST permit digital signatures.
If Extended Key Usage is present, it MUST include `serverAuth` for a TLS server or `clientAuth` for a TLS client, as applicable.
An absent Extended Key Usage imposes no additional purpose restriction; `anyExtendedKeyUsage` alone does not satisfy this profile's explicit-role rule.
TLS proof of private-key possession and the enrollment SPKI match remain mandatory.
Protected policy MUST define accepted current revocation evidence for every non-anchor certificate and reject revoked or unknown required status; active protected enrollment status suffices for the exact directly trusted leaf.
No online revocation protocol is mandated.
Authentication MUST fail if the required time or status cannot be established.

Runtime identity comes from enrollment, not a DNS name or endpoint address.
The baseline does not require DNS-name matching; a deployment may select additional documented name checks without replacing enrollment or key matching.
When `server_name` is supplied, the TLS client MUST send it as RFC 6066 `host_name` SNI and require a DNS name valid for that extension, not an IP literal.
SNI guides credential selection and does not replace peer authentication.
It does not validate the provider, contract, method, request, or response claims made by that Runtime.
Those claims remain bound and checked through the route ticket,
selected provider, schema and method roots, and any required commitment evidence.

After the authenticated TLS handshake,
both peers MUST obtain the `tls-exporter` channel-binding value defined by RFC 9266.
That construction uses the registered `EXPORTER-Channel-Binding` label,
a zero-length context, and a 32-byte output.
The output is channel-binding data, not a secret application key.
It MUST NOT be persisted as enrollment state or reused on another connection.

The provider-side Runtime MUST atomically bind successful ticket redemption
and the resulting provider session to that channel-binding value.
The caller MUST bind its local route session to the same value.
One authenticated connection carries one provider session; renewal replaces authorization on its existing channel binding and does not create another binding.
The connection MUST close when that provider session ends.
Loss of the TLS connection destroys the channel binding,
and the consumed route ticket cannot establish another binding.
The channel-binding value does not authenticate the long-lived Runtime identity
and does not replace certificate and enrollment validation.

This profile does not use TLS session resumption or TLS early data.
The full mutual-authentication handshake MUST complete
before either peer sends Logos Transport application data.

#### 8.4.2 QUIC

`logos.remote.quic` is an optional production profile.
It uses QUIC version 1 as specified by [RFC 9000],
with the TLS integration specified by [RFC 9001].
It applies the same mutual Runtime authentication, enrollment, route-ticket,
and authorization requirements as `logos.remote.tls-tcp`.
For QUIC, each peer selects the active `logos.remote.quic` enrollment
and applies the certificate-chain and public-key matching rules from Section 8.4.1.
It also uses the same RFC 9266 `tls-exporter` value
and provider-session binding defined in Section 8.4.1.

The endpoint address MUST use transport `quic`.
The connection MUST negotiate ALPN [RFC 7301] value `logos.remote.quic`.
Each connection carries one Runtime Control or ordinary provider session on its first client-initiated bidirectional stream (stream 0).
Provider session renewal uses that same stream.
The profile does not use additional Logos application streams or QUIC datagrams.

This profile does not use TLS session resumption
or carry Logos application data in QUIC 0-RTT packets.
The TLS handshake MUST complete
before Runtime processes the Transport Hello or any ordinary module message.

QUIC migration is permitted only after successful QUIC path validation.
Migration MUST preserve the authenticated Runtime identity, the selected provider,
and the existing route and session binding.
Runtime MUST close the session if those bindings cannot be preserved.

#### 8.4.3 Open Admission Transport Profiles

`logos.remote.open.tls-tcp` uses TLS 1.3 [RFC 8446] over TCP.
`logos.remote.open.quic` uses QUIC version 1 [RFC 9000] with TLS 1.3 [RFC 9001].
Both profiles use the stream framing defined in Section 2.
Each connection MUST negotiate the explicitly selected profile identifier as its ALPN value [RFC 7301].
Missing or mismatched ALPN terminates the connection before any Logos message exchange.
Neither profile uses TLS session resumption or early data.

The caller authenticates the target Runtime using the protected trust binding for that identity and profile under LOGOS-MODULE-RUNTIME Section 9.3.7.1.
The server certificate, public key, proof of possession, validity, revocation and SNI checks of Section 8.4.1 apply with that binding in place of enrollment.
The target Runtime MUST NOT request a TLS client certificate and the source Runtime MUST NOT send one.
Neither profile authenticates a source Runtime identity.
Both peers MUST complete the handshake before sending or accepting Logos messages.

Both peers obtain the connection's `tls-exporter` channel binding as defined in Section 8.4.1.
The Runtime Control Hello follows LOGOS-MODULE-RUNTIME Section 9.3.9.1.

##### 8.4.3.1 Control And Provider Sessions

Each Open Admission Control association has its own connection.
The caller opens a provider session only when needed for an authorized route.
Each session starts with its own Hello, and provider session renewal uses the same stream as that session.

For TLS/TCP, each provider session uses a separate connection.
For QUIC, the Control association uses the first client-initiated bidirectional stream (stream 0) on its connection.
The admission result under LOGOS-MODULE-RUNTIME Section 9.3.9.1 determines how each QUIC provider session is established.
If `share_control_connection` is `true`, each provider session uses a new client-initiated bidirectional stream on the Control connection.
Otherwise each QUIC provider session uses stream 0 of a separate connection.
The Open Admission QUIC profile uses no other application streams or datagrams.

Both peers MUST enforce this mapping when establishing each session.
Loss of the Control stream or its connection, including through an idle timeout, ends admission and dependent access under LOGOS-MODULE-RUNTIME Section 9.3.9.2.

Provider traffic on a separate connection does not keep the Control connection active.
While a provider session depends on the association, the source Runtime SHOULD use transport keepalives when needed to avoid an idle timeout on the Control connection.
For QUIC, this can use `PING` as described in [RFC 9000] Section 10.1.2.
Keepalives do not extend any authorization deadline.

##### 8.4.3.2 QUIC Stream Isolation And Migration

Each stream has independent framing, Hello state, request and subscription identifiers, renewal counters and ordered output.
An identifier on one stream cannot correlate a message on another.
The provider session is bound to the authenticated connection and the actual QUIC stream ID, not to either value alone.

End of input, reset or loss of the ability to send on a stream ends its session under Section 3.2.
Closing a session closes both directions of its stream.
A provider stream failure alone MUST NOT terminate Control or another provider session on a shared connection.
The peers close a dedicated connection when its session ends and a shared connection when its Control association ends.

The limits in Section 8.6 cover pending and established streams, both per connection and in aggregate.
Each peer MUST manage flow control, buffering and scheduling so that a stalled provider stream cannot block Control progress.

Active migration is enabled by default.
If the target Runtime disables active migration, it MUST send the `disable_active_migration` transport parameter defined in [RFC 9000] Section 18.2.
The source Runtime MUST NOT initiate active migration if its own policy disables it or the target sends that parameter.
Disabling active migration does not prohibit NAT rebinding.
Continued use of a new path requires successful path validation under [RFC 9000] and preservation of the authenticated target, admission, route and stream bindings.
Migration does not change the selected export or extend any authorization deadline.

##### 8.4.3.3 Provider Binding On A Shared QUIC Connection

The session mapping in Section 8.4.3.1 determines the required provider Hello token, not the token's contents or length.
Under Open Admission, only a provider stream on the live Control connection uses the 32-byte route ticket directly as its initial Hello `token`.
The caller's protected transport owner opens the stream for the authorized route and retains exclusive control of its use.

The target Runtime MUST verify that the ticket's admission belongs to the exact QUIC connection carrying the Hello.
It obtains the connection and stream ID from the transport, not from caller-supplied fields.
At atomic ticket redemption under Section 8.1.1, the target Runtime binds the provider session to that connection, fresh stream, admission and authorized route.

A binding mismatch fails the token check under Section 3.1 without consuming the ticket.
The successful provider Hello response has an empty `token`.

##### 8.4.3.4 Provider Binding On A Separate Connection

On a separate Open Admission provider connection, the initial Hello `token` contains exactly one `logos.transport.open-provider-token` encoded as Logos deterministic CBOR.
The successful provider Hello response has an empty `token`.

Each peer independently constructs `logos.transport.open-provider-proof-context` for the proof.
The context is not sent in the Hello.
The caller uses the verified admission result and the ready route returned with the ticket.
The target Runtime uses the live admission and the route constraints bound to the ticket, not the incoming Hello `schema`.

Both peers preserve `admission` and `export` from the admission result and `route`, `expected_contract` and `access` from the route record, including optional field presence.
`ticket_digest` is the digest of the raw ticket under Section 8.1.1.
`provider_channel_binding` is the `tls-exporter` channel binding of the new provider connection under Section 8.4.3.

Including the route constraints in the proof lets the peers detect disagreement about the authorized route even when the ticket matches.
Each peer applies `logos.hash-suite.blake3-256` directly to the Logos deterministic-CBOR encoding of the complete proof context, without a commitment `hash-input` record.
Its protected transport owner derives `proof` using the regular TLS 1.3 exporter of the live Control connection under [RFC 8446] Section 7.5 with these inputs:

- Label: the private-use ASCII string `EXPERIMENTAL-Logos-Open-Provider-v1` without a terminating NUL [RFC 5705].
- Context: the 32 digest bytes.
- Output length: 32 bytes.

Neither the context digest nor the provider channel binding is a secret key.
If either peer cannot derive the proof, it MUST fail establishment without falling back to a bare ticket.
The caller sends the exporter output unchanged in `proof`.
The target Runtime MUST compare all 32 proof bytes in constant time against its independently derived output during the Section 3.1 token check.
A malformed token, missing live association or proof mismatch fails that check without consuming the ticket.

At atomic redemption under Section 8.1.1, the target Runtime MUST verify that the same admission and route remain valid and bind the session to the verified provider connection.

### 8.5 Implementation-Local Test Hooks

An implementation MAY provide test hooks that inject or observe framed Logos Transport messages without opening a Core remote endpoint.
Such hooks are implementation-local diagnostics,
not transport profiles, Runtime addresses, listener addresses, discovery records, or negotiation choices.
They MUST NOT be advertised to peers or selected as a fallback.
They MUST NOT be used with production credentials, production authority material, live route tickets, or production application data.
A conformance claim MUST NOT depend on another implementation recognizing or supporting an implementation-local test hook.

### 8.6 Resource Limits

Implementations MUST enforce and document finite limits on connections (including incomplete Hello exchanges), outstanding calls, subscriptions, retained correlation and identifier-history state, and bytes retained for Transport input and output.
The limits MUST include pending renewal correlation, ticket-disposition state and result output; renewal does not require retention of past results.
These limits MUST bound aggregate use across admitted connections.
The documentation MUST identify each limit's scope and behavior on exhaustion.
Numerical limits and scheduling policies are implementation or deployment choices, subject to Sections 2.1 and 2.3.

Resource admission MUST occur before acquiring the bounded resources.
Resource reservations MUST remain held while the corresponding work or storage remains live, including after cancellation or connection closure.
If capacity is unavailable, the implementation MUST either delay admission while retaining bounded state, reject the affected operation using the failure form and error-code semantics for that protocol phase, or refuse or close the affected connection.
Delayed admission MUST observe applicable deadlines and cancellation and connection-closure requirements.
Event backpressure remains subject to Section 5.2.
Resource exhaustion MUST NOT silently discard an accepted Request or a committed Event.
More specific validation and failure rules in this specification take precedence.
Connection closure MUST follow Section 3.2.

Resource bounds do not imply a common retryable overload response or a maximum control-message latency.
An implementation MUST NOT promise that Cancel can overtake a frame already committed to the same ordered stream.

---

## 9. Transport Selection

This specification defines stream bindings for local transport mode and remote transport mode:

### 9.1 Unix Domain Sockets (Local Transport Mode)

`logos.local.unix-stream` is the mandatory protected local-transport profile for systems that support Unix-domain stream sockets, subject to the Windows applicability requirements in Section 8.2.1.
It is defined in Section 8.2.
The endpoint path is the exact value supplied through the protected context required by Section 8.2.
Its filesystem spelling is not an interoperability identifier.
The caller MUST NOT derive or substitute another path from the module name.

### 9.2 Remote Transport Mode

Production remote transport uses one of the profiles in Section 8.4.
Every conforming remote-transport implementation supports `logos.remote.tls-tcp`.
Support for `logos.remote.quic`, `logos.remote.open.tls-tcp` and `logos.remote.open.quic` is optional.

All four profiles carry the same Logos Transport message types.
The carrier does not change module contracts, authority decisions, or route access.

### 9.3 Future Request-Oriented Bindings

HTTP-style or other request-oriented bindings are not defined by this specification.
Such bindings would need a separate interoperability specification that maps the directional message semantics from section 1.4 onto the carrier,
including authorization and contract-binding metadata, request/response correlation, cancellation,
subscriptions, event delivery, and error handling without assuming a long-lived bidirectional stream session.

---

## 10. Protocol Evolution

This protocol has no revision field, revision negotiation, or compatible-version range.
The message maps and framing defined by this specification are the protocol.
Peers MUST reject unknown fields and unknown or unallocated message-kind values with ProtocolError `INVALID_PARAMS` when possible and then close.
An incompatible change requires a separately named transport profile whose specification defines its complete framing and message maps.
The two protocols MUST NOT share a connection unless that new profile defines an unambiguous out-of-band selection mechanism.

### 10.1 Commitment Hash-Suite Interoperability

Commitment-aware Hello validation compares `commitment_model`, `schema_root`,
`hash_profile`, and `hash_suite`.
This protocol uses `logos.hash-profile.2026-08.choice-index` with `logos.hash-suite.blake3-256`.
A peer MUST reject another hash profile or hash suite with ProtocolError `VERSION_MISMATCH` and close.
There is no hash-suite negotiation.

---

## References

### Normative

- [RFC 2119] -- Key words for use in RFCs to Indicate Requirement Levels.
  https://www.rfc-editor.org/rfc/rfc2119
- [RFC 8174] -- Ambiguity of Uppercase vs Lowercase in RFC 2119 Key Words.
  https://www.rfc-editor.org/rfc/rfc8174
- [RFC 7301] -- Transport Layer Security Application-Layer Protocol Negotiation Extension.
  https://www.rfc-editor.org/rfc/rfc7301
- [RFC 5705] -- Keying Material Exporters for Transport Layer Security (TLS).
  https://www.rfc-editor.org/rfc/rfc5705
- [RFC 8446] -- The Transport Layer Security (TLS) Protocol Version 1.3.
  https://www.rfc-editor.org/rfc/rfc8446
- [RFC 10024] -- Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3.
  https://www.rfc-editor.org/rfc/rfc10024
- [TLS-MLDSA] -- Use of ML-DSA in TLS 1.3, draft-ietf-tls-mldsa-06, Section 3 (work in progress).
  https://www.ietf.org/archive/id/draft-ietf-tls-mldsa-06.txt
- [FIPS 204] -- Module-Lattice-Based Digital Signature Standard.
  https://doi.org/10.6028/NIST.FIPS.204
- [RFC 9881] -- Internet X.509 Public Key Infrastructure -- Algorithm Identifiers for the Module-Lattice-Based Digital Signature Algorithm (ML-DSA).
  https://www.rfc-editor.org/rfc/rfc9881
- [RFC 9266] -- Channel Bindings for TLS 1.3.
  https://www.rfc-editor.org/rfc/rfc9266
- [RFC 4086] -- Randomness Requirements for Security.
  https://www.rfc-editor.org/rfc/rfc4086
- [RFC 5280] -- Internet X.509 Public Key Infrastructure Certificate and CRL Profile.
  https://www.rfc-editor.org/rfc/rfc5280
- [RFC 8949] -- CBOR: Concise Binary Object Representation.
  https://www.rfc-editor.org/rfc/rfc8949
- [RFC 8610] -- CDDL: Concise Data Definition Language.
  https://www.rfc-editor.org/rfc/rfc8610
- [RFC 9000] -- QUIC: A UDP-Based Multiplexed and Secure Transport.
  https://www.rfc-editor.org/rfc/rfc9000
- [RFC 9001] -- Using TLS to Secure QUIC.
  https://www.rfc-editor.org/rfc/rfc9001
- LOGOS-MODULE-INTERFACE -- Module interface definition specification.
- LOGOS-MODULE-RUNTIME -- Module admission, lifecycle, and routing specification.
- LOGOS-MODULE-CAPABILITY-AUTHORITY -- Call-evidence container and disclosure requirements.
- LOGOS-MODULE-HASH-PROFILE -- Payload commitments and the hash suite parameters used for ticket and proof context digests (Section 6.1).

- [RFC 6066] -- Transport Layer Security (TLS) Extensions: Extension Definitions.
  https://www.rfc-editor.org/rfc/rfc6066

### Informative

- [COSS] -- Consensus-Oriented Specification System.
  https://rfc.vac.dev/spec/1/

---

## Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).
