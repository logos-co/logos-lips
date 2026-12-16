# Proposed amendment: several module instances in one Module Host

2026-12-16. Asked by the owner while designing Logos Basecamp on logosd, with the shell and every UI application as
modules. Specs at `6cac8335`. `l.N` is a line of the named file at that revision
(`git show 6cac8335:docs/logos-core/raw/spec-module-<name>.md`).

The text had three rounds of independent review before it was sent. Its rule for a changed group definition (RUNTIME
§5.3) is a deliberate first step; §8 gives the intended next step (Q7).

## 0. In short

LOADER l.200-201: "In this revision a Module Host serves exactly one module instance. A future revision will allow
deployment configuration to place several module instances in one Module Host, with the same contracts and
authorization between them." This amendment proposes text for that revision, for `process` placement only.

- **What changes.** Runtime may ask Module Loader to realize a hosted instance in `process` placement as a member of a
  **host group**: a name, defined by protected deployment configuration, for one Module Host that several instances
  share. The first member starts the host. Later members are loaded into the running host. The last member's release
  completes when the host has ended.
- **What stays per instance.** Each member keeps its own identity, lifecycle, native context, Runtime Control binding,
  event-publication binding, carrier, state assignment, configuration, provider listener, routes and authority. Calls
  between members are ordinary routes over their own listeners. RUNTIME l.1018-1019 already says that sharing a
  process merges none of these.
- **What is shared, said plainly.** One address space and one set of operating-system privileges. A member can read
  another member's memory, state directory, route material and bindings, and can act as that member. Co-location is
  therefore a trust decision, as in-process loading is today (SECURITY l.115, l.203-205):
  - the group's definition lists which modules (by name and signer) may be members;
  - the execution allow decision for each start must cover the group, and a grant or policy rule written without
    `host_groups` permits no group;
  - the group's controls are fixed when its host starts, and Runtime refuses a member whose policy does not permit
    every facility those controls give;
  - a changed definition applies to hosts started after the change. This is a temporary first step: a new member
    then waits for a new host. Admission into a running host is the intended next step (Q7, §8);
  - system service providers (Capability Authority, Package Manager, Module Loader) and the orchestration module are
    never members.
- **Shared fate.** The end of the host fails every member. When one member's authority ends and it does not stop in
  time, Runtime ends the whole host, so that a member never outlives its authority. The others keep their execution
  intent and are recovered under policy.

**What it is not.**
- Not a new realization strategy or placement value; the answer to NP-02 stands. A host group is one Module Host in
  `process` placement.
- Not a shortcut around routes. No in-process call path between members is proposed.
- Not containment between members. A deployment that needs containment keeps one Module Host per instance.
- Not a package or module choice. The manifest still selects no placement (PM l.361-362), and this amendment adds nothing
  to it.

## 1. What the specs say today

| Where | Text | How this proposal handles it |
|---|---|---|
| LOADER l.20-23, l.92, l.131-132, l.194, l.385-386 | hosted loading "starts one Module Host", which applies the ABI "for one Runtime-owned module instance"; a Module Host is the envelope "for one hosted module realization" | A Module Host serves one realization, or several as a host group; `realize` creates one or loads into a live one (§3.1) |
| LOADER l.200-201 | quoted above | Replaced (§3.1) |
| LOADER l.280-284, l.674-676 | the state mapping is established before initialization, from protected deployment input | A member's state directory must lie within the controls fixed when the host started; every member can reach it (§3.1, §3.2) |
| LOADER l.331-335 | the private adapter channel keeps "the binding to the module instance" | One channel per member (§3.1) |
| LOADER l.418-420 | a failed realization cleans its partial "execution envelope" | Not a shared one (§3.1) |
| LOADER l.575-581, l.587; RUNTIME l.3705-3706 | force release; "Successful release removes the realization record and establishes absence"; a shared-process realization is not force-released by unloading code that can still run | Pending force requests; the last release waits for the host's end (§3.1) |
| LOADER l.669; TRANSPORT l.1104 | the Module Host serves only the one transferred listener | The listeners transferred for its members, each for its own member (§3.1, §3.4) |
| RUNTIME l.370-371 | the code of a direct dynamic binding stays mapped while its process runs | Extended to members (§3.2) |
| RUNTIME l.559, l.633 | stopping one embedded instance need not end its process; protected supervision may end an isolated envelope | Extended; supervision can still end a shared host, failing every member (§3.2) |
| RUNTIME l.883-913 (§4.2.1) | the boundary must not expose "other consumers' invocation material" (l.896) nor place "unrelated secrets or authority material" in a module's address space (l.897-898); carrier loss starts termination (l.909) | A new paragraph for members (§3.2) |
| RUNTIME l.1018-1019, l.1049-1053 | sharing a process merges no identity; in-process placement is a trust decision; no module may require sharing | The rules this proposal rests on, kept |
| RUNTIME l.1383-1385, l.3413 | instances share no state by default; sharing is authority-bearing; quiescence of every realization that could reach state before it moves | Stated for members (§3.2) |
| RUNTIME l.2217-2234, l.3392 | `execution_selection` reports strategy and placement | Gains `shared_host` (§3.2) |
| RUNTIME l.2491-2503, l.2522-2528 | a realization's installed permission snapshot; reconciling changed settings on a running realization | A member sees its group's controls; narrowing a member stops it (§3.2) |
| RUNTIME l.3606, l.3640-3646 | `host-terminated`; failure independence; direct realizations share their caller's faults | Members are not independent of each other's faults (§3.2) |
| CA l.126-134 | "An absent optional list is unconstrained"; arrays that must be non-empty | An explicit exception for `host_groups` (§3.3) |
| CA l.194-205, l.320-321, l.326-328, l.345-349 | `module_execution_scope`; placement constraints; a start uses the requester's authority; the decision covers execution, placement and permissions | Gains `host_groups` (§3.3) |
| CA l.361-363, l.406-407 | no containment claim against same-address-space code; per-module device restrictions need a consent principal | Extended to members (§3.3) |
| SECURITY l.115, l.203-214, l.243-252, l.320-324, l.389, l.508, l.522 | trust to share an address space; containment claims; attribution at each boundary; in-process compromise | Extended to members (§3.5) |
| BCP l.85, l.86 | permitted upward references from RUNTIME to Package Manager and Loader, by section | Adds RUNTIME §5.3 and §2.2 (§3.6) |
| BCP l.368, l.376, l.385 | the deployment documents its realization mappings, shared-process limitations and approval path | Adds host groups (§3.6) |

## 2. Why it is needed

1. **Graphical host shells where one process cannot embed another's UI.** BCP §7 (l.498-503) pictures every graphical
   host shell as an ordinary module instance realized by Module Loader, and RUNTIME §11 makes every presentation
   surface a facet of an ordinary module. On Linux a shell can composite each view's process as a Wayland client.
   macOS and Windows offer no supported way to show one process's live UI inside another process's window with its
   input, focus, input methods and accessibility intact, short of rendering off screen and forwarding frames and
   input. A single-window shell there must run its views in its own process. Without this amendment the views leave
   the module model: they become resources that the shell interprets under the shell's identity. With it, each view
   stays a module instance with its own identity, grants and lifecycle, and the Capability Authority sees each view as
   the consumer of its routes, with the limit stated in §3.5.
2. **Direct mode in the node's Runtime is the wrong tool.** Direct realization places code in the Runtime's address
   space (LOADER l.662), for code "trusted to share the Runtime's address space" (SECURITY l.522). A graphical toolkit
   and the application code it runs do not belong in a headless Runtime process, which should survive a view's
   crash.
3. **An embedded Runtime in the shell's process is not the answer either.** The shell's process could run a Runtime
   of its own, with the views as direct modules and the node's modules behind remote facades. The specs allow that
   today (RUNTIME l.1011-1019); it is the right shape on a phone. On a desktop next to a node it gives two Runtimes
   with two module lists, two policies and enrolment between them. Production remote routes refuse every method whose
   request or response is marked `_sensitive` (RUNTIME l.2939, TRANSPORT l.1188), so applications that handle secrets
   could not reach their providers. And the views would share an address space with that Runtime and its enrolment
   credentials.
4. **Many small trusted modules.** One process per instance costs memory and start time per instance. A deployment
   with many small modules that it trusts together can group them.
5. **HC-02** asked for two modules in one process. The reply pointed at l.201. This amendment answers that first half.
   The second half, a handler that a consumer registers with a provider, stays HC-02's own open question.

## 3. The proposal

New text is quoted in full. Changed text shows the old and the new sentence. Appendix A of each changed specification
takes the CDDL changes too.

### 3.1 LOADER

**Abstract, l.20-23.**

Old:
> Hosted dynamic loading starts one Module Host in a process, sandbox, or container.
> The Module Host loads the selected dynamic library,
> applies the native ABI for one Runtime-owned module instance,

New:
> Hosted dynamic loading starts a Module Host in a process, sandbox, or container,
> or loads into the running Module Host of a host group.
> The Module Host loads the selected dynamic library,
> applies the native ABI for each Runtime-owned module instance it serves,

**§1, l.92.**

Old:
> For hosted realization, it creates and supervises one Module Host for the Runtime-owned module instance.

New:
> For hosted realization, it creates and supervises the Module Host that serves the Runtime-owned module instance,
> alone or as a member of a host group (Section 6.1).

**§2, l.131-132.** Change the Module Host term and add three terms.

> - **Module Host:**
>   the Loader-controlled execution envelope that applies the native module ABI for one or more hosted module
>   realizations.
> - **Host group:**
>   a name, defined by protected deployment configuration and scoped to one Runtime and one Loader provider,
>   for one Module Host in `process` placement that several hosted realizations share.
> - **Member:**
>   a hosted realization served by the Module Host of a host group.
> - **Live member:**
>   a member whose realization Module Loader is establishing
>   or whose realization record it retains.

**§3, l.194 and l.200-201.**

Old:
> `hosted_dynamic` starts one Module Host in the selected hosted placement.

New:
> `hosted_dynamic` starts one Module Host in the selected hosted placement,
> or, for a host group, uses the group's live Module Host (Section 6.1).

Old:
> In this revision a Module Host serves exactly one module instance.
> A future revision will allow deployment configuration to place several module instances in one Module Host, with
> the same contracts and authorization between them.

New:
> A Module Host serves one module instance unless Runtime places the realization in a host group.
> The Module Host of a host group serves several module instances under Section 6.1.
> Sharing a Module Host does not merge the identity, lifecycle, state assignment, routes, contracts, or authority of
> its members.

**§4, the capabilities (l.234-243).**

```cddl
logos.module_loader.capabilities = {
  ? direct_static: true,
  ? direct_dynamic: true,
  ? hosted_dynamic: {
    ? process: true,
    ? sandbox: true,
    ? container: true,
    ? host_groups: true,
  },
  ? force_release: true,
}
```

New text after l.260:
> `host_groups` advertises that the Loader can serve several module instances in one Module Host in `process`
> placement under Section 6.1.
> It MUST be present only when `process` and `force_release` are present
> and the Loader can transfer each later member's listener and private handoffs to a Module Host that is already
> running.
> This revision defines host groups for `process` placement only.

**§5.4, after l.335.**

> For a host group, each member has its own channel, bound to that member's realization.

**§6, the realize request (l.340-345).**

```cddl
logos.module_loader.realize_request = {
  module_instance: logos.runtime.module_instance_id,
  descriptor: logos.module_loader.realization_descriptor,
  ? state: logos.module_loader.state_context,
  ? configuration: logos.module_loader.configuration_handoff,
  ? host_group: logos.module_loader.host_group,
}

logos.module_loader.host_group = tstr .size (1..128)
```

New text after l.365:
> `host_group` is valid only with `hosted_dynamic` in `process` placement.
> With another strategy or placement, Module Loader MUST return `invalid-request`.
> When the Loader did not advertise `host_groups`, it MUST return `unsupported-strategy`.
> When its protected deployment input defines no such group, it MUST return `realization-failed`.
> Each of these checks precedes loading artifact-controlled code.
> Runtime assigns `host_group` from protected deployment configuration and active authorization
> (LOGOS-MODULE-RUNTIME Section 5.3).
> It is not a process, sandbox, container, or endpoint reference.
> Runtime MUST NOT derive it from module, package, manifest, or artifact input.

Change l.368 and l.370: "the same descriptor and private handoffs" becomes "the same descriptor, private handoffs and
`host_group`, or its absence".

**§6, l.385-386.**

Old:
> Module Loader creates one Module Host,
> and that Module Host is the process-local ABI caller under Loader control.

New:
> Module Loader creates one Module Host, or for a host group uses the group's live Module Host,
> and that Module Host is the process-local ABI caller under Loader control.

**§6, after l.421.**

> When a member's realization fails before becoming active,
> Module Loader cleans that member's partial context, bindings, and transferred listener reference,
> and ends the Module Host only when it serves no other live member.

**New §6.1 Host Groups.**

> When `realize` names a host group that has no live Module Host for this Loader provider,
> Module Loader creates one Module Host for the group and realizes the instance in it.
> When the group has a live Module Host, Module Loader realizes the instance in that Module Host.
> A Module Host that has ended is not live.
> A later `realize` for its group creates a new Module Host and never joins the ended one.
>
> The group's definition is protected deployment input to Module Loader and to Runtime
> (LOGOS-MODULE-RUNTIME Section 5.3), and both MUST use the same accepted revision of it.
> A deployment that defines a host group MUST provide protected supervision
> that can end its Module Host at any time, including while a member initializes.
> The definition supplies the isolation, filesystem, network, device, process, and resource controls of the group's Module Host
> when that Module Host is created.
> Module Loader MUST NOT widen or narrow them for a later member.
> A member's artifact, its packaged libraries, and its mapped state directory MUST lie within the access fixed at
> creation; otherwise that member's realization fails with `realization-failed`, and the Module Host and its other
> members are unaffected.
>
> For each member, the Module Host is the process-local ABI caller and applies Section 6 as for a Module Host that
> serves one instance:
> symbol resolution and name check against that member's own artifact, its own initialization input,
> consumer-bound Runtime Control binding, event-publication binding, `state_dir`, and configuration,
> and one distinct live context.
> The Module Host MUST keep each member's bindings, handoffs, carrier, and context associated with that member only,
> and MUST NOT use one member's binding or context for another member's operation.
> For each provider member, Runtime creates a listener under Section 5.3.
> The Module Host serves exactly the listeners transferred for its members, and each listener reaches only its own
> member's context.
>
> Several members may use one implementation binding; each initialization creates a distinct context
> (LOGOS-MODULE-INTERFACE Section 2.8).
> The Module Host MUST NOT unmap code loaded for a member while the Module Host continues to run.
>
> Members share one address space and the operating-system authority of their Module Host.
> The deployment-selected dynamic-linker integration loads every member's native dependencies into that process,
> where a library loaded for one member can satisfy another member's dependency.
> Deployment configuration MUST place in one host group only implementations whose native dependencies can coexist
> in one process.
>
> When loading or initializing a member fails, only that member's realization fails,
> unless Module Loader observes that the Module Host ended or lost its control channel.
> In that case every member's active realization changes to failed under Section 7,
> and Module Loader MUST terminate the Module Host if it still runs.
>
> The release of the last live member of a Module Host completes only when that Module Host has ended.

**§7, after l.496-498.**

> The end of a host group's Module Host changes every member's active realization to failed.
> A member's realization record does not name its host group, its other members, or its Module Host.

**§9, after l.581.**

> Graceful release of a member destroys that member's context only.
> Module Loader MUST NOT stop a Module Host while it serves another live member,
> except under Section 6.1 and the force rule below.
>
> Force release of a member whose Module Host serves another live member
> MUST NOT destroy referenced state or unload code that can still execute,
> and Module Loader MUST NOT terminate that Module Host for that request alone.
> It records the force request as pending and returns the failed realization.
> A repeated force request for that member changes nothing.
> When every live member of a Module Host has a pending force request,
> Module Loader MUST terminate the Module Host.
> A later release request for each member then succeeds when the conditions of this section hold.

**§11, after l.652.**

> Operations for different members of one host group MAY proceed concurrently.
> Module Loader MUST order the creation of a host group's Module Host, each member's loading into it,
> and its end, so that no member is realized in a Module Host that is ending.

**§12, after l.666.**

> A host group's Module Host provides no memory or operating-system boundary between its members.
> Each member's code can observe and use every other member's memory, contexts, bindings, carrier, state directory,
> and operating-system authority, and a thread started by a member's code can keep running after that member's
> release.
> Libraries that the dynamic linker loads for one member, which this section leaves unverified, are inputs to every
> member.
> Placement in a host group MUST be selected only when active policy permits that trust relationship between every
> pair of modules the group's definition admits.

**§12, l.669.**

Old:
> The Module Host MUST serve only the Runtime-created listener conveyed by Module Loader.

New:
> The Module Host MUST serve only the Runtime-created listeners conveyed by Module Loader for the realizations it
> serves.

### 3.2 RUNTIME

**§2.2, after l.371.**

> The same applies to the code of a member of a host group while its Module Host continues to run
> (LOGOS-MODULE-LOADER Section 6.1).

**§3.4, l.559.**

Old:
> Stopping one static or embedded module instance does not require terminating a containing process that also hosts
> Runtime or other module instances.

New:
> Stopping one static, embedded, or host-group member instance does not require terminating a containing process that
> also hosts Runtime or other module instances.

**§3.4, after l.633.**

> This includes the Module Host of a host group; every member's realization then fails.

**§4.2.1, l.897-898.**

Old:
> An invocation boundary that shares an address space with module code
> MUST NOT place unrelated secrets or authority material in that address space.

New:
> An invocation boundary that shares an address space with module code
> MUST NOT place in that address space secrets or authority material
> unrelated to the module instances it serves.

**§4.2.1, after l.898.**

> For a host group (LOGOS-MODULE-LOADER Section 6.1), the routes, invocation material, bindings, and carriers of every
> member are present in one address space.
> That presence alone is not exposure to another member.
> The boundary MUST NOT deliver one member's routes, material, or bindings to another member,
> MUST derive each member's consumer association through a carrier or channel bound to that member,
> and MUST NOT use one member's material for another member's operation.
> These rules bind the boundary.
> They do not contain a member's code, which can read that memory and act as another member.

**§4.2.1, after l.909.**

> For a member of a host group, loss of a carrier bound to that member applies to that member;
> loss of a carrier that serves the whole Module Host applies to every member.
> Initiating termination of one member is a release of that member, subject to Section 10.2.

**§5.3, after l.1053.**

> Hosted realizations in `process` placement may share one Module Host as members of a host group
> (LOGOS-MODULE-LOADER Section 6.1).
> Members share an address space and operating-system authority with each other, as direct realizations share their
> caller's, without sharing the Runtime's.
>
> Protected deployment configuration defines each host group:
> its placement, the controls of its Module Host, and the module names, each with its accepted signer or protected
> bootstrap digest, that may be members.
> Runtime and Module Loader MUST use the same accepted revision of a definition.
> Runtime MUST place an instance in a host group only when that definition admits the instance's module and signer or
> digest, and the authorization for the start covers that group (Section 9).
> When that authorization narrows a requested group to none, Runtime realizes the instance in a Module Host of its own
> if deployment configuration permits one for it, and otherwise denies the start.
> Runtime MUST NOT place an instance in a host group whose controls permit an operating-system facility that active
> policy does not permit for that instance.
> A system service provider and the orchestration module MUST NOT be members of a host group,
> and a member MUST NOT be bound as either.
>
> A changed definition applies to Module Hosts created after the change.
> Until its Module Host ends, a live group admits only what both definitions admit,
> and Runtime MUST stop a member that the changed definition no longer admits (Section 10.2).
> An authorization evaluated before the change MUST NOT authorize a start in a Module Host created after it.
> A future revision will allow a changed definition to admit a module into a live Module Host,
> after a fresh authorization of every present member.
>
> Each member keeps its own state assignment.
> Members can nevertheless reach each other's state directories,
> and the group's definition is the explicit deployment rule of Section 8 that accepts this.
> Before state is transferred from an instance under Section 9.3.17,
> every Module Host in which it was a member MUST have ended.
>
> A module MUST NOT require membership in a host group, and its initialization MUST NOT depend on another member's
> presence.

**§9.3, `execution_selection` (l.2217-2234).** The hosted arm gains one field.

```cddl
        {
            strategy: "hosted_dynamic",
            placement: "process" / "sandbox" / "container",
            ? shared_host: true,
        } /
```

**§9.3.17, after l.3393.**

> `shared_host` is present when Runtime selected a host group for the realization, and only with `process`
> placement.
> It names no group, other member, or Module Host.

**§9.3.4, after l.2503.**

> For a member of a host group, the snapshot is the controls of its group's Module Host, which every member shares.
> Returning them does not disclose another realization's permissions.

**§9.3.4, after l.2528.**

> The controls of a host group's Module Host are fixed (LOGOS-MODULE-LOADER Section 6.1).
> When saved constraints narrow what a member may use below those controls, Runtime MUST stop that member
> under Section 10.2 instead of enforcing them in place.
> Widening a member's saved constraints does not widen those controls.

**§9.3.19, after l.3606.**

> It also applies to a member of a host group whose Module Host Runtime ended because of another member,
> even when Runtime requested release of each member.

**§10.1, after l.3646.**

> A member of a host group shares its Module Host's process.
> Members of one group remain independent realizations for the preceding paragraph,
> except that a fault, hang, or resource exhaustion that ends or stalls their Module Host,
> or an end that Section 10.2 requires or permits, ends or stalls every member.

**§10.2, after l.3706.**

> The same applies to a member of a host group whose Module Host serves another live member;
> terminating that Module Host terminates every member.
>
> Runtime MUST stop a member of a host group when
> its execution authorization has ended,
> active policy no longer permits for it every facility of its group's controls,
> the carrier required to control it is lost (Section 4.2.1),
> or its group's definition no longer admits it (Section 5.3).
> If that member has not been released when its cleanup deadline expires,
> Runtime MUST end its group's Module Host,
> through protected supervision (Section 3.4) or by requesting force release of every live member
> (LOGOS-MODULE-LOADER Section 9).
> Only protected supervision reaches a member whose initialization is still executing.
> For an expired startup or cleanup deadline in other cases, deployment policy states whether Runtime does the same.
> The other members keep their execution intent and its authenticated origin,
> and so does a member stopped because its group's definition no longer admits it,
> whose failure is classified `authority-revoked`.
> Runtime MUST repeat a member's force release that the Loader recorded as pending once another member's release
> completes.

### 3.3 CAPABILITY AUTHORITY

**§3, after l.129.**

> `host_groups` is an exception: for containment and authorization,
> an absent `host_groups` list is an empty set and permits no host group.
> A listed group permits realization as a member of that group, or in a Module Host of its own.

**§3, l.133 and l.135-136.** Add `host_groups` to the arrays that MUST be non-empty when present, and to the arrays
that are sets.

**§3.3, `module_execution_scope` (l.194-205).**

```cddl
logos.capability_authority.module_execution_scope = {
    kind: "module-execution",
    runtime: logos.runtime.runtime_instance_id,
    module: logos.runtime.module_name,
    ? instance: logos.runtime.module_instance_id,
    actions: [* ("start" / "stop")],
    ? modes: [* logos.capability_authority.execution_mode],
    ? placements: [* logos.capability_authority.hosted_placement],
    ? host_groups: [* tstr .size (1..128)],
    ? package: tstr .size (1..128),
    ? version: tstr .size (1..128),
    ? artifact: logos.capability_authority.artifact_id,
}
```

**§3.3, after l.321.**

> `host_groups` permits realization as a member of each listed host group
> (LOGOS-MODULE-LOADER Section 6.1, LOGOS-MODULE-RUNTIME Section 5.3)
> and requires `local-transport`; `placements` MUST then be present and contain only `process`.
> Direct execution MUST omit `host_groups`.
> As for every start, the decision is evaluated under the authority of the start's requesting origin.
> An allow decision covering a host group is a decision that the module's code is trusted to share an address space,
> state directories, and operating-system authority with every module that the group's definition admits.

**§3.3, l.347-349.**

Old:
> The decision MUST cover the module execution operation,
> selected hosted placement,
> and required permission scopes.

New:
> The decision MUST cover the module execution operation,
> selected hosted placement and any host group,
> and required permission scopes.

**§3.3, after l.363.**

> Runtime MUST NOT claim containment between members of one host group.

**§3.5, after l.407.**

> Operating-system consent is often granted to a process.
> A profile MUST NOT claim per-module device restrictions between members of one host group.

### 3.4 TRANSPORT

**§8.2, l.1104.**

Old:
> The Module Host MUST serve only that transferred listener and MUST NOT bind or substitute another endpoint.

New:
> The Module Host MUST serve only the listeners transferred for the realizations it serves, each for its own
> realization, and MUST NOT bind or substitute another endpoint.

### 3.5 SECURITY

**§4, after l.214.**

> Members of one Module Host share its memory, state directories, credentials, and operating-system authority.
> Route checks and Capability Authority decisions between members cannot contain a malicious member,
> as they cannot contain code in the Runtime's address space.
> Placement in a host group is therefore the same trust decision as in-process loading, between the members instead
> of with the Runtime.

**§5.1, after l.252.**

> A deployment makes no containment claim, and has no per-module budget, between members of one host group.

**§7, after l.324.**

> Between members of one host group, attribution holds only while those members are honest:
> a member can act with another member's bindings.

**§10, l.389.**

Old:
> - **In-process compromise:** code sharing the Runtime address space can corrupt memory, steal secrets, call host
>   functions, or bypass route enforcement.

New:
> - **In-process compromise:** code sharing the Runtime address space, or a Module Host with other members, can corrupt
>   memory, steal secrets, call host functions, or bypass route enforcement there.

**§13, after l.522.**

> - permit a shared Module Host only for implementations trusted to share an address space with every module that
>   its host group's definition admits, and never for a system service provider or the orchestration module;

### 3.6 BCP

**§1.1, l.85-86.** Add "5.3" to the RUNTIME sections in the Package Manager (the accepted signer) and Module Loader
rows, and "2.2" to the Module Loader row.

**§5.4, l.368.**

Old:
> - Module Loader realization mappings and the concrete process, sandbox, or container mechanisms used;

New:
> - Module Loader realization mappings, the concrete process, sandbox, or container mechanisms used,
>   and any host groups with their definitions, controls, and shared-fate behavior;

**§5.4, l.376.**

Old:
> - startup, application-attempt, drain and cleanup deadline policies, their start points, covered phases, logical
>   failure effects and permitted escalation, including shared-process limitations;

New:
> - startup, application-attempt, drain and cleanup deadline policies, their start points, covered phases, logical
>   failure effects and permitted escalation, including shared-process limitations
>   and how members of a host group are recovered after a shared failure whose cause cannot be attributed to one
>   member;

**§5.4, after l.385.**

> Code that shares a Module Host with the approval presentation can approve in place of the person.
> The approval presentation SHOULD NOT be a member of a host group.
> The deployment documents which code can control it,
> including members of its host group and processes of the same operating-system identity.

## 4. Threats

| Threat | What stops it |
|---|---|
| A member reads another member's secrets, state or route material, or acts with its bindings | Not stopped, and stated (LOADER §12, RUNTIME §4.2.1, SECURITY §4, §7). Grouping needs a definition that admits both modules and a decision that covers the group. |
| A grant written before this revision permits every group | `host_groups` absent permits no group (CA §3). |
| A member outlives its withdrawn authority, its lost carrier or its removal from the definition, ignoring destruction | Runtime ends the whole Module Host after the cleanup deadline (RUNTIME §10.2). |
| A member hangs in initialization, where no release can reach it | The deployment must provide protected supervision that can end the Module Host at any time (LOADER §6.1, RUNTIME §10.2). |
| A member's start races the last other member's release, and the host ends under it | A member being established is live (LOADER §2), so the host does not end. |
| A member gains, through the shared controls, a facility its policy denies, at placement or after a later narrowing | Runtime refuses the placement (RUNTIME §5.3), and stops the member on narrowing (RUNTIME §9.3.4). |
| A later member widens the controls for itself | The controls are fixed when the Module Host is created (LOADER §6.1). |
| A package asks to be placed beside a privileged module | The manifest selects no placement (PM l.361-362). The group comes from protected configuration and authorization, never from package input (LOADER §6). The definition admits modules by name and signer. |
| A system service provider or the orchestration module shares a host with ordinary modules | Forbidden (RUNTIME §5.3). CREDENTIAL-STORE l.457 already says it for the Credential Store. |
| Someone adds a module to a group that present members were not trusted with | A changed definition applies only to Module Hosts created after it; decisions evaluated before it do not authorize starts there (RUNTIME §5.3). |
| A boundary hands one member's ticket to another | Forbidden (RUNTIME §4.2.1). Member code can still read it (stated). |
| One member's crash, hang or exhaustion ends or stalls the others | Stated shared fate (RUNTIME §10.1). Each member is reported failed, and orchestration recovers each under its own policy. |
| One member crashes the host repeatedly and every member's retry budget is spent | The deployment documents its recovery after shared failures (BCP §5.4), for example one member at a time. |
| Force release of one member kills the others | The Module Host ends only when every live member has a pending force request, or under RUNTIME §10.2 (LOADER §9). |
| A released member's thread keeps running with the group's access | Stated (LOADER §12), as for direct loading. |
| One member's unverified library is picked up by another | Stated (LOADER §6.1, §12). |
| A member is realized in a Module Host that is ending or has ended | The ordering rule (LOADER §11). An ended Module Host is never joined (LOADER §6.1). |
| A caller reaches the wrong member through a shared host | Each listener reaches only its own member's context. The per-instance directory, ticket and peer checks are unchanged (TRANSPORT l.1099-1126, l.1104 as changed). |
| One member's operating-system consent (camera, microphone) serves the others | Stated; no per-module device claim between members (CA §3.5). |
| Code sharing the approval presentation's host approves in the user's name | The approval presentation should not be a member; the deployment documents what else can control it (BCP §5.4). |

## 5. One use, end to end: a graphical shell and its views on macOS

1. Deployment configuration defines host group `ui`: `process` placement, a Module Host program that runs the
   toolkit's event loop on the initial thread (a choice LOADER l.107-110 already leaves to deployment
   configuration), controls that give the user's display, and the members it admits: the shell and the views of the
   applications the operator trusts, each by name and signer. A deployment that follows BCP §5.4's recommendation keeps
   its approval, install and password presentation in a module with a Module Host of its own, so no member can
   approve in the user's name; one that does not documents it. The first release of Logos Basecamp on this design
   does not: on macOS and Windows its shell, which holds the approval presentation, shares the `ui` host with trusted
   views, and it documents that.
2. Activation (BCP l.389-394) admits the shell. Runtime realizes it with `host_group: "ui"`. Module Loader starts the
   Module Host, which initializes the shell's context. The shell receives its window through the selected
   presentation profile.
3. The user opens application X. The shell asks Runtime Control to start X's view module. The execution decision is
   the shell's authority to start X with `host_groups: ["ui"]`. Runtime checks that the definition of `ui` admits X
   and its signer, and that X's policy permits every facility of the `ui` controls. It realizes X with
   `host_group: "ui"`. The Module Host loads X's artifact and initializes X's context with X's own bindings.
4. X establishes a route to its backend, which runs in a Module Host of its own in `sandbox` placement. The
   Capability Authority sees X as the consumer.
5. X hands its surface to the shell through the presentation profile (RUNTIME l.3755-3756, BCP l.524-526). The shell
   shows it in its window.
6. The user closes X. The shell asks Runtime to stop X. Module Loader destroys X's context. The Module Host keeps
   running for the shell.
7. If X's code crashes the process, Runtime reports the shell and every view `error` with `host-terminated`, and
   orchestration recovers them under policy.
8. If X's execution authority is revoked and X ignores destruction, Runtime ends the `ui` host after the cleanup
   deadline. X reports `authority-revoked`; the shell and the other views report `host-terminated` and are recovered.
9. The operator trusts a new application Y for `ui`. The changed definition applies to the next `ui` Module Host, so Y
   opens after the shell and its views have been restarted. That restart is a temporary first step; with §8,
   Runtime re-authorizes the shell and the present views under the changed definition and then starts Y in the
   running host.

## 6. Open questions for the spec owner

- **Q1. Where the group is named.** In `realize_request`, as proposed, rather than only in the Loader's deployment
  configuration. Sharing changes what the execution decision must cover (CA l.345-349), so Runtime must know the group
  before it asks the Capability Authority, and the Loader must know which instances go together. The descriptor is
  ruled out: it describes what to realize, and LOADER l.110 and l.224-227 keep deployment choices out of it.
- **Q2. Force release in a shared host.** Pending force requests, as proposed, or a group-level release operation. A
  group operation would give the Module Host a lifecycle of its own, which LOADER l.98 denies it.
- **Q3. Observation.** Is a `shared_host` boolean in `execution_selection` (§3.2) the right way to let an operator see
  why several instances failed together? It names nothing (RUNTIME l.3400) and needs no new authority.
- **Q4. Mutual trust.** Is a group definition that admits modules by name and signer, plus a decision that covers
  the group, enough? Or should policy name the pairs of modules that may share?
- **Q5. Scope.** This revision proposes `process` placement only. Groups in `sandbox` and `container` placement would
  need rules for fixed filesystem controls against per-member state directories and artifacts. Is that worth a later
  revision?
- **Q6. Contract roots.** The Loader, Capability Authority and Runtime Control contract roots move. The additions are
  optional fields and, with the CA exception above, absence keeps today's behaviour. They are not contract extensions
  (COMMITMENT l.966-976): an added field changes a declaration. So Runtime and both providers move together.
- **Q7. Admitting a new member into a running host.** As a deliberate first step, this revision applies a changed
  definition only to Module Hosts created after it (RUNTIME §5.3). For a graphical shell that means a newly trusted
  application opens only after the shell and its views restart. That is acceptable only temporarily. The intended
  next step is §8: admission into the running host after a fresh authorization of every present member.
  Would the spec owner rather take §8 in this revision, or in the next one, as proposed?

## 7. Not in this amendment

- **The Module Host program.** No new text names it. LOADER l.107-110 already lets deployment configuration choose
  it: it selects "process supervision" and "platform-specific process settings", and l.135-137
  define deployment configuration as what "selects concrete realization mechanisms". The choice comes from protected
  configuration, never from the package. A deployment documents its programs under BCP l.368.
- **A module's declaration that it cannot share a process,** such as an `exclusive_host` manifest field. Safety
  does not need it: a module enters a group only when the definition and the decision both admit it, and RUNTIME
  l.1053 already requires a module that cannot share to fail initialization. It would move the manifest's roots and
  reach Runtime only through the handoff record. It stays with NP-14.
- **A presentation sentence in RUNTIME §11.** l.3755-3756 already leave concrete handoffs to the presentation profile,
  and BCP l.524-526 says they grant nothing.

## 8. The intended next step: admission into a running host

The restart rule of RUNTIME §5.3 is a first step only. This is the text intended to replace its changed-definition
paragraph:

> A change of a definition's controls applies only to Module Hosts created after the change.
> Any other change also applies to a live Module Host.
> Before Runtime places a module that only the changed definition admits in a live Module Host,
> it MUST obtain an authorization evaluated after the change for every present member,
> and MUST stop a member for which it obtains none (Section 10.2).
> Runtime MUST stop a member that the changed definition no longer admits (Section 10.2).
> An authorization evaluated before the change MUST NOT authorize a start in that group.

With it, the "future revision" sentence of RUNTIME §5.3 goes, and Q7, the threat row on adding a module, the §0 bullet
and step 9 of §5 change with it.
