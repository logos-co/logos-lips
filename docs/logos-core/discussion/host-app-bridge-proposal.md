# Proposal: a generated bridge module for applications that embed the Runtime

2026-12-28. Specs at `513c8faa`. `RUNTIME l.N` and the like name a line of
`docs/logos-core/raw/spec-module-<name>.md` at that revision (CA is the capability authority's, BCP the system BCP's).
Every quotation is exact.

This is a design for implementations: SDKs, a Runtime, and the applications that embed it. **It asks for no change to
the specifications.** It follows on from `TS-01` (`claude-spec-comments-3.md`), and §9 has four questions that came up
while building and testing it. An early draft of this plan was in this folder until 2026-12-23. This text replaces it.

## 0. In short

An application that embeds a Runtime cannot call modules directly. The Host Embedding API "is not a module contract and
does not give the host a module-instance or consumer identity" (RUNTIME l.4110). "Every consumer is a module instance"
(RUNTIME l.132), so "application code that calls modules or receives their events runs as an admitted module instance"
(RUNTIME l.4283).

So each such application contains a small consumer-only module of its own. We call it the **bridge**: it holds the routes
and makes the calls for the rest of the application.

- **Today everybody writes it by hand,** and also the authority rules that let it work. In our own tutorial the bridge
  class alone is 187 lines of C++. The rules are the harder part: most mistakes in them give no useful error (§4).
- **We propose to generate both** from the contracts that the application uses. One small file says what the bridge
  needs. An SDK makes the module's code from it, and the Runtime's tools make the authority rules.
- **The application gets** typed calls and events for each contract, routes that are renewed without its help, one place
  that says when something was lost, and exactly the permissions that those calls need.

**What it is not**
- Not a call surface for the host. The bridge is an ordinary module instance with its own identity, routes and grants.
- Not a new contract, wire format or ABI. It uses `logos_runtime_register_binding`, Runtime Control and route handles as
  they are.
- Not for a program that talks to a Runtime in another process, and not a general proxy: it knows its contracts when it
  is built.

**State on 2026-12-28**

| Part | State |
|---|---|
| The file and the tool that writes it, `lcn-common bridge` (§3) | Published in `logos-sdk-common` |
| Route leases, which renew a route (§6) | Published in the Nim, Rust and C++ SDKs |
| The tool that makes the rules, `lcn-app-config` (§4, §5) | Built and tested for `logos-core-nim`, not published yet |
| The generated class (§6), C++ first, then Nim, then Rust | Designed, not built |
| The loop for a public provider (§7) | Tried by hand in a proof of concept, not generated yet |

## 1. What the specs say today

| Where | Text | What follows for the bridge |
|---|---|---|
| RUNTIME l.4110, l.4283-4284 | The host has no consumer identity, and the Host Embedding API "does not provide a call surface" | A module instance has to make the application's calls |
| RUNTIME l.108-109, l.553, l.621, l.1010; BCP l.121-130 | A consumer-only module keeps identity, lifecycle, routes and authority. It needs no contract, provider record or dispatch loop | The bridge is one. Nothing has to be invented for it |
| RUNTIME l.375-382, l.4218-4231 | Static binding, registered by the host before startup | The bridge is linked into the application and registered like any other static module |
| RUNTIME l.4226 | "Registration alone MUST NOT create a module instance, initialize a module, or grant authority." | Instance and authority come from the configuration, so somebody has to write them |
| RUNTIME l.1328, l.4211-4213 | The formats of these inputs are the implementation's own | The rules in §4 are given as CA scopes. Their encoding is each Runtime's |
| RUNTIME l.4149-4151 | Startup does not wait for ordinary modules | The bridge itself has to say when it is ready (§6) |
| RUNTIME l.877-879 | "Every route exposes only its one selected exact contract." | One binding for one contract. An interface that a module implements needs a binding of its own |
| RUNTIME l.4291-4300 | A generated runtime facade library puts "one app-facing API" before a fixed set of modules | The bridge gives such an API to an application that uses the Host Embedding API itself (l.4308-4311) |

## 2. Parts and terms

```
  contracts (.cddl) --> descriptions --> lcn-common bridge --> app_bridge.bridge
                                                                  |        |
                                     an SDK's generator  <--------+        +------>  the Runtime's rules tool
                                              |                                              |
                                   the bridge module's code                      authority rules, module entry
                                              |                                              |
                                              +-------> the application, with its Runtime <--+
```

- **Bridge:** the consumer-only module inside the application. One for each process.
- **Binding:** one contract that the application uses, under a name of the application's choice, its **alias**.
- **Reach:** how far away a binding's provider may be.
  - `local`: in the application's own Runtime.
  - `facade`: on another Runtime under Mutual Runtime Enrollment, behind a remote facade of the application's Runtime.
  - `open-admission`: on a public Runtime that admits the application without enrolling it.

## 3. One file says what the bridge needs

```sh
lcn-common bridge --module:app_bridge --out:gen \
  --bind:counter=gen/counter_module.lcnbd \
  --bind:tally=gen/tally_module.lcnbd,methods=record_batch
```

It writes `app_bridge.bridge`, a small deterministic-CBOR value with a format name, a version and a published CDDL. For
each binding it holds the alias, the contract's commitment, the reach, and the declaration roots of the methods and
events. A binding takes the whole contract unless `methods=` or `events=` narrows it.

**Why a file, and why only one.** The code asks for a route with a list of methods and events (`route_access`), and the
authority policy allows a list. Written twice, the two drift apart, and one method more in the request than in the rules
is enough for a refusal. Made from one list, they cannot differ.

**What it leaves out.** It holds no path, instance id, Runtime id or address. Those belong to one deployment, and the
file belongs to a build.

**Marked methods.** A remote route that permits a method marked `_sensitive` must be refused unless the target can
establish support for its handling (RUNTIME l.3149-3152). No evidence for that is defined yet (`VF-03`). So a binding
with reach `facade` or `open-admission` leaves those methods out, and the tool prints their names. Asking for one by name
is an error.

## 4. The authority rules, for a provider in the same Runtime

For a binding with contract C, methods M, events E and provider P:

| | Subject | Action | Scope |
|---|---|---|---|
| 1 | bridge | Runtime Control calls | `establish_route`, `renew_route`, `close_route`, and those the application names |
| 2 | bridge | `establish-route`, `renew-route` | C on P, with methods M, publish events E and subscribe events E |
| 3 | bridge | `call` | C on P, with methods M alone |
| 4 | bridge | `subscribe-event` | C on P, with subscribe events E alone |
| 5 | bridge | `discover` | C, with no provider named |
| 6 | **P** | `publish-event` | C, with publish events E |
| 7 | bridge | **denied:** every Runtime Control event | The bridge has no use for them, and they tell about every module |

An empty list is written as an empty list. An absent one would allow everything (CA l.156).

We took away one part at a time and ran the result against a real Capability Authority. **Most of these mistakes look like
something else:**

| Mistake | What the application sees |
|---|---|
| 2, 3 and 4 written as one scope | The route opens. Then every call and every subscription is `NOT_AUTHORISED`: a call's scope names one method and has no event list, and each list has to be a subset of the broader one (CA l.153, l.326) |
| One method fewer in 2 than in the request | The route is refused |
| `renew-route` missing in 2 | The route opens, and its first renewal is refused |
| **6 missing** | The route opens, subscribing succeeds, the provider's own publication succeeds, and **no event ever arrives. Neither side sees an error** (question 2) |
| Publish events missing in 2 and in the request | The same silence |
| 5 missing, and P does not exist yet | `NOT_AUTHORISED`, like a real refusal. With 5 it is `NOT_READY` (RUNTIME l.3296-3299), so the application knows that waiting helps |

Rule 6 is for the provider and not for the bridge, which is why it is easy to forget. It must name the *route's*
contract. If P's own contract is a later one that extends C, a rule for P's contract allows nothing on this route.

**The tool** also makes the bridge's entry in the module list and the scope that the orchestration module needs to start
it. The output names the version of the Runtime that the rules were made for. A Runtime of another version then refuses
the configuration at once, instead of loading rules that may allow nothing there.

## 5. A provider on another Runtime

### 5.1 Behind a facade (`facade`)

The application's code is the same as for a local provider. The rules are not:

- **In the application's Runtime:** rules 1 to 5 and 7. In our Runtime, rules 2 to 4 name the provider by the facade's
  module. In addition, `remote-use` for **two** addresses: the target's Runtime Control, and the listener that the provider is
  exported through, when the two differ (CA l.488; RUNTIME l.3274-3276).
- **In the provider's Runtime:** rules 1 to 5 and 7 for this application's bridge, and rule 6 for the provider. Another
  operator owns that policy, so the tool prints the rules to ask for.

With the second address missing, the route opens and the handle is then refused with `NOT_AUTHORISED`. The person sees
"it works until I use it". An address must also match exactly, optional fields included (CA l.489): `localhost` is not
`127.0.0.1`. **So nobody types an address.** The provider's operator runs the tool on that Runtime's configuration and
sends the resulting file, along with the certificate that enrollment needs anyway. The application's rules are made
from it.

### 5.2 A public provider (`open-admission`)

The application's Runtime needs one `remote-use` scope for the bridge, with the target Runtime, its Control address and
the export. That scope "already covers contact with the invocation listener" (CA l.487). Everything else is the public
provider's policy. The tool does not make these rules yet.

## 6. The class that the application uses

A sketch, in C++. The other SDKs give the same in their own form.

```cpp
class AppBridge {
public:
    static Result<std::unique_ptr<AppBridge>> create(BridgeCallbacks callbacks = {});  // before the Runtime starts
    const logos_runtime_native_binding_t& binding() const noexcept;  // for logos_runtime_register_binding

    Result<void> wait_ready(std::chrono::milliseconds timeout);
    void wake() noexcept;                      // the app came to the front, or the network changed

    client::CounterModuleClient counter() const;   // the SDK's typed client, one for each binding
    client::TallyModuleClient tally() const;
};
```

**Rules it follows**

- **It adds no route logic.** Each binding uses the SDK's own route lease, which renews the route in place: the handle
  and the subscriptions stay.
- **Ready means usable.** `wait_ready` ends when every binding has a route *and* a handle, because a handle can be
  refused after its route opened (§5.1). `NOT_READY` is tried again until the timeout. `NOT_AUTHORISED` ends the wait at
  once, with the binding's alias.
- **It renews by itself, and says when it cannot.** An application that only listens makes no call that could fail. And
  when a handle ends, its subscriptions get no end notification of their own (INTERFACE l.1477). Without a word from the
  bridge, such an application would just go quiet.
- **One callback tells the application what it lost:** `on_state(alias, state)`.
  - `ready` carries a count. A higher count means that everything the application held for this binding is dead: ask for
    the client again, read the state again, subscribe again. This covers a restart of the bridge too.
  - `ready` with the same count and the mark `events_may_be_missing` means that the lease opened a new route and moved
    the subscriptions to it. Clients and subscriptions still work, but events in between are lost, so read the state
    again.
  - `failing` means that a renewal or a new route failed. What the application holds may still work.
- **One slow provider does not stop the others.** Each binding is renewed on a thread of its own, since a renewal can
  block.
- **End of life:** the application creates the bridge before the Runtime, and destroys it after
  `logos_runtime_wait_for_shutdown`, because registered code "MUST remain callable until successful Runtime destruction"
  (RUNTIME l.4235).

**On phones** the bridge is one static library, like every other module. The few C functions that Swift or Kotlin calls
are in the same library.

## 7. A public provider: connecting again

An Open Admission ends at a fixed time. Renewal cannot extend it (RUNTIME l.2994), and "A fresh admission does not
restore prior routes, handles or subscriptions." (RUNTIME l.3001). So for such a binding the bridge also has to connect
again, on every deadline:

- **It leaves shortly before the end,** at a slightly random moment, and connects again. In a proof of concept on a phone,
  the gap was 2.2 to 2.3 seconds, five times in a row. Events in the gap are lost.
- **After a loss** it waits 2 seconds, then 4, 8 and so on up to 60. `wake()` tries at once.
- **After a refusal** it waits longer, but it does not give up, because "the provider is full" and "you may not" can
  have the same code (`VF-02`).
- **Every wait has a random part,** so that all clients of a provider do not come back in the same second after its
  restart.
- **A client from before the loss stays dead.** The accessor of such a binding returns a result, `NOT_READY` while there
  is no connection, and the application asks for it at each use.
- **An idle application is not kept connected.** While it holds a subscription or has called recently, the bridge keeps
  the admission in use. Otherwise it lets the admission end, and connects again at the next use. That leaves places at a
  public provider free.

## 8. Security

- **The bridge does not contain the application.** It shares the process with the Runtime, so "In-process placement is a
  trust and containment decision" (RUNTIME l.1059) applies to the whole application. Its rules do not protect the
  application's own Runtime from hostile code in that process.
- **What the narrow rules do give:** at another Runtime they limit what this application can reach, whatever happens in
  its process. In its own Runtime they keep an honest application from using more than it was built for.
- **One identity for the whole application.** Every call has the bridge's instance as its consumer. Audit records cannot
  tell the parts of the application apart. An application that runs parts it does not trust, such as plugins, needs a
  module for each of them, outside its own process.
- **Rule 7 matters most at the other side.** The application's own deny does not reach the provider's Runtime. Without
  rule 7 in that Runtime's policy, an allow for Runtime Control that names methods only can leave its events open, and
  the bridge could watch every module there.
- **The generated file is not an authority.** It says what the code will ask for. The operator of each Runtime decides.

## 9. Questions for the spec owner

1. **Is this the intended shape for an application that embeds a Runtime?** Appendix A.1 says that its code "runs as an
   admitted module instance" (RUNTIME l.4283). We read that as a consumer-only module which the application links and
   registers itself, and it is the only shape we found that conforms (`TS-01`). If that is right, one informative sentence
   in RUNTIME §13 would help, since the author of an application starts reading there and not in the appendix.
2. **Should a subscriber learn that no event can reach it?** Delivery needs the publisher's authority too (RUNTIME
   l.1162; CA l.291). When only that is missing, the subscription is accepted, publishing returns `LOGOS_OK` (INTERFACE
   l.3374), and Runtime "records it as an implementation diagnostic and drops the event for that route" (RUNTIME
   l.1159). For lost *consumer* authority the specs say more: the subscription ends with `NOT_AUTHORISED` (RUNTIME
   l.961). Three ways we see:
   - (a) the text stays, and an implementation's diagnostics are the answer;
   - (b) an authorised observer of Runtime Control can see it;
   - (c) the subscription is refused, or ends, when the publisher may not publish that event on the route. This one
     tells the consumer something about the provider's policy.
3. **Three open findings decide parts of this design** (`claude-spec-comments-5.md`):
   - `VF-01`, an Open Admission cannot be replaced before it ends. With a successor in time, most of §7 goes away.
   - `VF-02`, the code for "full". With a clear one, the bridge could stop after a real refusal.
   - `VF-03`, evidence for marked methods. Until there is some, these methods work for local providers only.
4. **When only the target's Control address is allowed, may `establish_route` succeed?** RUNTIME l.3283 requires each
   returned route to be "independently authorized and ready", and l.3274-3276 has the source Runtime check the
   invocation address before contact. We return the route and refuse its handle. A refusal of `establish_route` would
   show the mistake where it is. `VF-11` asks a related question.
