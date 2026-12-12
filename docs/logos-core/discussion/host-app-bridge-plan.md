# Host-App Bridge Generator & Typed Language Wrappers — Design Plan

- **Status:** Draft 3 (unified `direct_static` statically-linked host bridge across desktop and mobile)
- **Scope:**
  - **Stage 1 (`logos-sdk-common`):** Codegen of a pure-C11 consumer bridge module (`lcn-common bridge`) from `1..N` `.lcnbd` binding descriptions, statically compiled/linked directly into the host application and registered via `logos_runtime_register_binding()` (`direct_static`) on **all** platforms (desktop and mobile), exposing both a typed C11 API and a zero-copy leased-CBOR fast-path.
  - **Stage 2 (`logos-sdk-cpp`, `logos-sdk-rust`, `logos-sdk-nim`):** Codegen of idiomatic, type-safe host wrappers in C++20, Rust, and Nim bound directly to the bridge's leased-CBOR fast-path.
- **Pinned spec baseline:** `6cac8335af8cea0e5d4e2f9ccb2e584c5b27a7c2` (`LOGOS_C_MAPPING_REVISION 4u`, `LOGOS_ROUTE_VTABLE_ABI_VERSION 3u`, `LOGOS_RUNTIME_HOST_ABI_VERSION 1u`).

### Confirmed Design Decisions
1. **Stage 2 marshaling over CBOR:** Stage 2 C++/Rust/Nim wrappers bind directly to Stage 1's leased-CBOR entry points (`lcn_bridge_<bridge>_{call,submit,subscribe}_cbor`), reusing each SDK's existing differential-tested `Codec<T>` and `Sensitive<T>` types with zero intermediate C-struct conversion, while Stage 1 still emits the full typed C API in `<bridge>_bridge.h` for C, Swift, Objective-C, and JNI callers.
2. **Multi-contract bridge consolidation:** `lcn-common bridge` accepts `1..N` `--bind` `.lcnbd` contracts per bridge module so a host application only needs one bridge module instance in `app-config.v1`.
3. **Always statically linked + `direct_static` on all platforms (desktop and mobile):** Because a host bridge is generated specifically for the host binary calling it, `<bridge>_bridge.c` and `lcn_bridge_rt.c` are compiled/linked statically into the host binary (or Android JNI `.so`) and always registered via `logos_runtime_register_binding()` (`{ strategy: "direct_static", binding: "<bridge>" }`). Target provider modules remain completely unrestricted (`package`, `hosted_dynamic`, `direct_dynamic`, `direct_static`, or `remote` facades).

---

## 1. Architectural Grounding

### 1.1 Why the Bridge Module Is Always Needed (Even When Target Modules Are `direct`)

Even when a target provider module is loaded in `direct_static` or `direct_dynamic` mode in the same OS process, the host application **cannot** invoke the target module's C symbols directly:

1. **The host never possesses `logos_module_context_t*` (`RUNTIME §13.3`, `INTERFACE §2.7 / §5.2`):**
   Every provider C ABI entry point (`logos_<target>_CALL_<method>(logos_module_context_t* ctx, ...)` and `logos_<target>_MODULE_free(ctx, ptr)`) requires the initialized instance's opaque `logos_module_context_t*`. Under `logos_runtime.h`, the Runtime and Module Loader invoke `logos_<target>_MODULE_init(input, &ctx)` and retain `ctx` privately. Calling `_MODULE_init` directly from the host would instantiate a *second, unmanaged rogue instance* outside Runtime orchestration, configuration, and `state_dir` assignment — and single-instance modules (`storage_module` `G935`, `delivery_module` `G940`, `rln_module` `G928`) explicitly refuse a second instance in the same process.
2. **Provider modules export NO event-subscription C symbols (`INTERFACE §2.5`):**
   Provider modules only *publish* events by invoking the `logos_publish_fn` callback Runtime supplied in `logos_module_init_input_t`. The **only** way to subscribe to events — even in `direct_static` mode — is through a consumer module's materialized `logos_route_handle_t` (`route->vtable->subscribe`).
3. **Bypassing Runtime breaks authority, commitments, call audit, and shutdown quiescence (`BCP §2`, `RUNTIME §8 / §10.2`, `SECURITY §8`):**
   `BCP §2` mandates that every contract caller is a module instance (the host remains outside the participant model). Routing through a consumer bridge module guarantees Capability Authority checks (`open_route` + method/event `access` roots), mandatory BLAKE3 value commitments, call-audit records, and clean shutdown draining before `_MODULE_destroy(ctx)`.
4. **Confined / async-API providers (`_MODULE_async_api`, `INTERFACE §2.6`):**
   Confined modules complete calls asynchronously via `logos_provider_invocation_t` through Runtime route machinery and rely on `RouteLease` (`logos-sdk-common/docs/ROUTE-LEASE.md`) for route expiry, renewal, and subscription carry-over.
5. **Execution-boundary invariance (`INTERFACE` Abstract):**
   Host application code stays **100% identical** whether each target module runs in `direct_static` (mobile), `direct_dynamic`, `hosted_dynamic` (`process` on desktop), `package` (Package Manager), or as a **remote-module facade** over `logos.remote.tls-tcp` (such as public remote blockchain providers).

---

### 1.2 Dual C Surface of the Generated Bridge

The generated C sources define **two distinct C surfaces** inside the host binary while reusing 100% of `<target>_types.h` and `logos_types.h`:

#### Surface A — Toward the Runtime (Standard Consumer-Only Module ABI, `INTERFACE §2.6`, `BCP §2.1`)
Because the bridge exposes no provider contract to other modules, `INTERFACE §2.6` specifies that its module ABI consists solely of the three lifecycle functions:
- `const char* logos_<bridge>_MODULE_name(void)`
- `logos_result_t logos_<bridge>_MODULE_init(const logos_module_init_input_t* input, logos_module_context_t** out_module)`
- `void logos_<bridge>_MODULE_destroy(logos_module_context_t* module)`

`<bridge>_bridge.c` wires these three function pointers directly into `const logos_runtime_native_binding_t lcn_<bridge>_static_binding` for `logos_runtime_register_binding()`. Because registration passes function pointers in-process (`RUNTIME §13.3`), none of these symbols need dynamic `.dynsym` export (`-fvisibility=hidden`).

#### Surface B — Toward the Host Application (`lcn_bridge_<bridge>_*`)
The host-facing C API uses the `lcn_bridge_<bridge>_*` namespace rather than `logos_<target>_CALL_*`:

| Dimension | Standard Provider C ABI (`logos_<mod>_CALL_*`) | Host-Facing Bridge C API (`lcn_bridge_<bridge>_*`) | Reason |
|---|---|---|---|
| **Symbol prefix** | `logos_<mod>_CALL_*` / `logos_<mod>_MODULE_*` | `lcn_bridge_<bridge>_*` | `INTERFACE §1.3` reserves `logos_*` strictly for the module ABI. |
| **First parameter** | `logos_module_context_t* ctx` (Runtime-private) | `lcn_bridge_<bridge>_t* bridge` (`NULL` = default single-Runtime slot; or explicit test slot) | Host never holds `logos_module_context_t*`; bridge slot gates calls with an atomic active-call drain counter so host calls never race `_MODULE_destroy()`. |
| **Response ownership** | `logos_<mod>_MODULE_free(ctx, ptr)` | `logos_response_owner_t* out_owner` + `clear_*` | Matches `INTERFACE Appendix A.5` (`cmap.nim` `lcn_invoke_*` / `lcn_clear_*`): releases route CBOR + decoded C structs uniformly across `direct`, `local`, and `remote` routes and wipes `Sensitive` fields (`G276`). |
| **Events** | *None* | `subscribe_<alias>_<event>` / `subscribe_cbor` + `unsubscribe` | Exposes typed and CBOR event subscriptions with automatic `RouteLease` carry-over across route renewals (`ROUTE-LEASE.md` R6). |
| **Async & cancellation** | Synchronous `_CALL_*` only | Sync `call_*` **and** non-blocking `submit_*` + `async_cancel` / `async_release` | UI threads (Qt, Swift MainActor, Android UI) cannot block; wraps `logos_route_vtable.prepare_call` (`logos_async_call_t`). |
| **Stage 2 fast-path** | N/A | `call_cbor`, `submit_cbor`, `subscribe_cbor` | Zero-copy CBOR entry points consumed directly by C++20, Rust, and Nim Stage 2 wrappers. |

---

## 2. Unified Static Architecture (Desktop & Mobile)

```
+-----------------------------------------------------------------------------------+
| Host Application Binary (Desktop C++/Rust/Nim, iOS App, Android JNI .so)          |
|                                                                                   |
|  +-----------------------------------------------------------------------------+  |
|  | Host Application Code                                                       |  |
|  |   - Stage 2 Wrapper (C++20 / Rust / Nim)  --- calls *_cbor fast-path -----+ |  |
|  |   - Or Direct C / Swift / JNI Host Code   --- calls typed C functions ---+| |  |
|  +--------------------------------------------------------------------------||-+  |
|                                                                             ||    |
|  Statically Linked Bridge (`<bridge>_bridge.c` + `lcn_bridge_rt.c`, C11)    vv    |
|  (`-fvisibility=hidden`, zero dynamic symbol exports, zero extra runtime)         |
|  +-----------------------------------------------------------------------------+  |
|  | - Host C API:       lcn_bridge_<name>_{call,submit,clear,subscribe}_*       |  |
|  | - CBOR Fast-Path:   lcn_bridge_<name>_{call,submit,subscribe}_cbor          |  |
|  | - Drain Gate:       UNINITIALIZED -> READY -> STOPPING (atomic quiescence)  |  |
|  | - RouteLease:       lazy/async open_route, renewal, sub carry-over (R1-R9)  |  |
|  | - C11 Table Codec:  deterministic CBOR + schema validator + G276 wipe       |  |
|  | - Static Binding:   lcn_<name>_static_binding (3 _MODULE_* fn pointers)     |  |
|  +-------------------+-----------------------------------+---------------------+  |
|                      | logos_runtime_register_binding    | runtime_control &      |
|                      v (before logos_runtime_start)      v logos_route_handle_t   |
|  +-----------------------------------------------------------------------------+  |
|  | liblogos_runtime (`RUNTIME §13`)                                            |  |
|  |   - Module Loader + Orchestrator + Capability Authority                     |  |
|  +-------------+------------------+-------------------+------------------------+  |
|                | direct           | local-transport   | logos.remote.tls-tcp      |
|                v                  v                   v                           |
|         [Direct Module]   [Hosted / Package Mod]  [Remote Provider Facade]        |
+-----------------------------------------------------------------------------------+
```

### 2.1 Benefits of Unified Static `direct_static` Bridge Linking

1. **100% identical desktop and mobile host code:**
   - Zero `dlopen` / `dlsym`, zero dynamic vtables, zero `#ifdef` platform branches, zero `RTLD_LOCAL` or duplicate-inode staging hazards, and zero header-vs-shared-library version skew.
2. **Zero extra shared libraries, linker export scripts, or `mobile-audit` exceptions:**
   - Compiled directly into the host executable (or linked as a static archive `lib<bridge>.a` into the host executable / Android JNI `.so`) with `-fvisibility=hidden`.
   - On Android and iOS (`MOBILE.md` §2, `G910`), no extra `.so` or `.framework` is packaged or signed, and `libapp_jni.so` exports zero `logos_*` or `lcn_bridge_*` dynamic symbols — passing `mobile-audit` without any `--allow-export` or `--allow-needed` flags.
3. **Zero artifact hash churn across host rebuilds:**
   - `app-config.v1` simply declares `{ instance: "<bridge>", module: "<bridge>", implementation: { strategy: "direct_static", binding: "<bridge>" } }`. Recompiling the host app never invalidates a BLAKE3 `artifact.hash` in `app-config.cbor` and never requires `artifact_adoption` (`G505`) in persistent `store_dir`.
4. **Unrestricted target module strategies on desktop:**
   - `liblogos_runtime` supports `direct_static` on all desktop and mobile platforms (`HOST-CONFIG.md` §`modules`). On desktop, routes from the `direct_static` bridge automatically use `direct` to in-process modules, `local-transport` to `hosted_dynamic` / `package` modules (`DECISIONS G272`), and `logos.remote.tls-tcp` to remote facades.
5. **Pre-start registration invariant:**
   - Per `RUNTIME §13.3` (`HOST-CONFIG.md` line 1027), `logos_runtime_register_binding()` is called before `logos_runtime_start()`.

---

## 3. Detailed Design — Stage 1 (`logos-sdk-common`: `lcn-common bridge`)

### 3.1 CLI & Generated Files

Extend `lcn-common` (`logos-sdk-common/lcn_common.nim`) with `bridge`:

```sh
lcn-common bridge \
  --bridge:<bridge_module_name> \
  --out:<gen_dir> \
  --bind:[<alias>=]<path/to/target.lcnbd>[@<default_target_module>] \
  [--bind:...] \
  [--emit-runtime] \
  [--emit-needs:<path.json>]
```

- **`--bridge:<name>`:** Runtime module name of the bridge (validated against `INTERFACE §1.3` module-name grammar, e.g., `app_bridge`).
- **`--bind` (1..N bindings):**
  - **Concrete module `.lcnbd`** (`d.module.isSome`, e.g., `storage_module.lcnbd`): `<alias>` defaults to the module stem (`storage`), and `<default_target_module>` defaults to `"storage_module"`.
  - **Interface contract `.lcnbd`** (`d.module.isNone`, e.g., `blockchain_public_rpc.lcnbd`): `<alias>` defaults to the primary namespace stem; host calls accept `const char* target_module` to route dynamically to any provider instance implementing that interface (up to `max_targets` concurrent leased routes per interface binding).
- **Generated files in `<gen_dir>`:**
  1. `logos_types.h` and `<target>_types.h` (canonical C headers for each bound `.lcnbd`).
  2. `lcn_bridge_rt.h` and `lcn_bridge_rt.c` (when `--emit-runtime` is passed: contract-independent pure-C11 runtime for lifecycle drain gating, `RouteLease` R1–R9, leased-CBOR fast-path, table-driven deterministic CBOR codec/validator, and `G276` memory wiper).
  3. `<bridge>_bridge.h` and `<bridge>_bridge.c` (typed C API, leased-CBOR entry points, static schema/CBOR descriptor tables, `logos_<bridge>_MODULE_{name,init,destroy}`, and `lcn_<bridge>_static_binding`).
  4. Optional `<bridge>_needs.json` (`--emit-needs`: machine-readable `contract_id`, `expected_contract_root`, method `access` subtree roots, and event roots so build-time `app-config.v1` policy generators emit least-privilege `logos_capability_authority` grants automatically, `G955`).

---

### 3.2 Lifecycle State Machine, Multi-Runtime Slot Support & Shutdown Quiescence

Because host UI/worker threads and Runtime lifecycle threads execute concurrently in the same process, `lcn_bridge_rt.c` enforces strict shutdown quiescence:

- **Default slot & explicit multi-Runtime test slots (`lcn_bridge_<bridge>_t*`):**
  - Passing `NULL` targets the bridge's static default slot (zero boilerplate for production desktop and mobile apps running a single `logos_runtime_t`).
  - For desktop test harnesses running multiple `logos_runtime_t` instances, `lcn_bridge_<bridge>_create_slot(const char* binding_name, ...)` allocates an isolated slot + `logos_runtime_native_binding_t` bound via closure/trampoline table (up to a small fixed pool, e.g., 8 concurrent test slots) so parallel Runtime tests never share state.
- **States:** `UNINITIALIZED` → `READY` (at completion of `logos_<bridge>_MODULE_init`) → `STOPPING` (at entry of `logos_<bridge>_MODULE_destroy`) → `UNINITIALIZED`.
- **Entry gate:** Every host entry point (`call_*`, `submit_*`, `subscribe_*`, `unsubscribe`, `*_cbor`) atomically increments `active_ops` **iff** `state == READY`; otherwise it immediately returns `LOGOS_ERR_NOT_READY`.
- **`logos_<bridge>_MODULE_destroy(ctx)` drain sequence:**
  1. Atomically transitions `state` to `STOPPING` (all new host calls immediately return `LOGOS_ERR_NOT_READY`) and invokes any registered `on_ready(false, user_data)` observer.
  2. Cancels all tracked in-flight `logos_async_call_t` handles (`call->vtable->cancel(call)`).
  3. Waits on a condition variable until `active_ops == 0`, `active_async_completions == 0`, and `active_event_deliveries == 0` (using a thread-local re-entrancy marker so calling `unsubscribe` inside a callback never self-deadlocks).
  4. Tears down all `RouteLease` handles (`unsubscribe` / `route->vtable->release`) and `runtime_control`, zeroes state (`G276`), and transitions to `UNINITIALIZED`.
- **Readiness observer:**
  `lcn_bridge_<bridge>_on_ready(bridge, cb, user_data)` fires `cb(true, user_data)` as soon as `_MODULE_init` transitions to `READY` (or immediately if already `READY`) and `cb(false, user_data)` when `_MODULE_destroy` begins.

---

### 3.3 Pure-C11 `RouteLease` Engine (`ROUTE-LEASE.md` R1–R9)

`lcn_bridge_rt.c` implements the normative cross-SDK Route Lease specification (`logos-sdk-common/docs/ROUTE-LEASE.md`):

1. **Lazy route establishment:** `_MODULE_init` retains `runtime_control` and never blocks on `open_route` during initialization, avoiding startup-ordering deadlocks with target modules.
2. **100% non-blocking `submit_*` / `submit_cbor` (even on cold route open):** When `submit_*` hits a cold or expired lease, `lcn_bridge_rt` invokes `runtime_control->vtable->prepare_call(..., "open_route", ...)` (`LOGOS_RUNTIME_CONTROL_VTABLE_ABI_VERSION 3u`) asynchronously, chaining `materialize_route` → `route->vtable->prepare_call` in the completion callback so **calling from a UI thread never blocks**.
3. **Proactive renewal & end observation (`R2`–`R4`):** Tracks `expires_at` on a monotonic clock, renews ahead of expiry (`lead_ms`), and attaches `observe_end` + `observe_subscription_end` (marking the lease generation stale atomically without synchronously re-entering Runtime inside the callback frame, `INTERFACE §2.8`).
4. **Safe single retry (`R5`):** Retries route re-open **at most once** only when a call fails before execution (`LOGOS_ERR_NOT_READY` or stale-generation `LOGOS_ERR_NOT_AUTHORISED`), never on `LOGOS_ERR_TIMEOUT` or `LOGOS_ERR_TRANSPORT`.
5. **Subscription carry-over (`R6`):** Maintains stable `logos_subscription_id_t` bridge IDs across route renewals, automatically re-subscribing on the renewed `logos_route_handle_t` before releasing the retiring handle, and invoking `on_end` on unrecoverable loss.

---

### 3.4 Generated C Surfaces (`<bridge>_bridge.h`)

#### A. Static Registration & Leased-CBOR Fast-Path (Consumed by Stage 2 Wrappers)
```c
/* Pass directly to logos_runtime_register_binding(rt, &lcn_<bridge>_static_binding, &err) */
extern const logos_runtime_native_binding_t lcn_<bridge>_static_binding;

typedef struct lcn_bridge_<bridge> lcn_bridge_<bridge>_t; /* NULL = default slot */

bool lcn_bridge_<bridge>_is_ready(const lcn_bridge_<bridge>_t* bridge);

typedef void (*lcn_bridge_ready_fn)(bool ready, void* user_data);
void lcn_bridge_<bridge>_on_ready(
    lcn_bridge_<bridge>_t* bridge,
    lcn_bridge_ready_fn cb,
    void* user_data
);

/* Synchronous zero-copy CBOR call: response bytes remain owned by *out_owner
 * (backed directly by route->vtable->release_response) until Stage 2 decodes & clears it. */
logos_result_t lcn_bridge_<bridge>_call_cbor(
    lcn_bridge_<bridge>_t* bridge,
    uint32_t target_index,
    const char* target_module_override, /* NULL = default module for concrete binding */
    const char* method_name,
    const uint8_t* params_cbor,
    size_t params_cbor_len,
    const uint8_t** out_response_cbor,
    size_t* out_response_cbor_len,
    logos_response_owner_t* out_owner
);

/* Non-blocking async CBOR call (wraps logos_route_vtable.prepare_call + async RouteLease) */
logos_result_t lcn_bridge_<bridge>_submit_cbor(
    lcn_bridge_<bridge>_t* bridge,
    uint32_t target_index,
    const char* target_module_override,
    const char* method_name,
    const uint8_t* params_cbor,
    size_t params_cbor_len,
    const logos_async_options_t* options,
    logos_async_complete_fn complete,
    void* user_data,
    lcn_bridge_async_call_t** out_call
);

void lcn_bridge_async_cancel(lcn_bridge_async_call_t* call);
void lcn_bridge_async_release(lcn_bridge_async_call_t* call);

/* Raw CBOR event subscription with RouteLease carry-over */
logos_result_t lcn_bridge_<bridge>_subscribe_cbor(
    lcn_bridge_<bridge>_t* bridge,
    uint32_t target_index,
    const char* target_module_override,
    const char* event_name,
    logos_event_handler_t on_event,
    logos_subscription_end_handler_t on_end,
    void* user_data,
    logos_subscription_id_t* out_subscription_id
);

logos_result_t lcn_bridge_<bridge>_unsubscribe(
    lcn_bridge_<bridge>_t* bridge,
    logos_subscription_id_t subscription_id
);
```

#### B. Typed C API (Consumed Directly by Plain C, Swift, Objective-C, and JNI Hosts)
Layered over `lcn_bridge_rt`'s compact table-driven C11 deterministic CBOR codec (`G59` depth-1024 heap work stack, selection-plan choice dispatch, precomputed map-key order, bump-arena response allocation, and `G276` sensitive memory wiping), reusing `<target>_types.h` and `cmap.nim` `helperDeclarations` parameter conventions:
- `lcn_bridge_<bridge>_call_<alias>_<method>(bridge, [target_module,] &owner, in_..., out_...)`
- `lcn_bridge_<bridge>_clear_<alias>_<method>(&owner, out_...)`
- `lcn_bridge_<bridge>_submit_<alias>_<method>(bridge, [target_module,] opts, typed_cb, user_data, in_..., &call)` (encodes `in_...` synchronously before returning so caller stack inputs need not outlive `submit_*`)
- `lcn_bridge_<bridge>_subscribe_<alias>_<event>(bridge, [target_module,] typed_event_cb, on_end, user_data, &sub_id)`

---

## 4. Detailed Design — Stage 2 (Typed Wrappers over the CBOR Fast-Path)

Each language SDK's generator reads `--bridge:<bridge_name>` and the `1..N` `--bind` `.lcnbd` files, binds directly to `<bridge>_bridge.h`'s `lcn_<bridge>_static_binding` and `*_cbor` fast-path functions, and reuses the SDK's existing generated value types and differential-tested `Codec<T>` encoders/decoders.

*(Ergonomic single-binding shortcut: when only one `--bind` contract is configured without an explicit alias override, Stage 2 exposes methods both on `host.<alias>()` and directly on `host` or via `operator->` / `Deref`.)*

### 4.1 C++20 Wrapper (`logos-sdk-cpp`: `logos-cpp-gen host-bridge`)

- **CLI:**
  ```sh
  logos-cpp-gen host-bridge --bridge:<bridge_name> \
    --bind:[<alias>=]<target.lcnbd> [--bind:...] --out:<dir>
  ```
- **Output:** Header-only `<bridge>_host.hpp` (`-fno-exceptions` compatible per `G616`; reuses `<target>.hpp` types, `logos::sdk::Codec<T>`, `logos::sdk::Result<T>`, `logos::sdk::Failure`, and `logos::sdk::Sensitive<T>`).
- **API (`namespace logos::host::<bridge>`):**
  - `const logos_runtime_native_binding_t& static_binding() noexcept` — returns `lcn_<bridge>_static_binding`.
  - `class BridgeHost` (default-constructible for default slot, or constructible from `lcn_bridge_<bridge>_t*`):
    - `bool is_ready() const noexcept`, `void on_ready(ReadyFn&& cb) const`
    - `host.<alias>()` (or `host.<alias>(std::string_view target_module)` for interface contracts):
      - **Sync:** `Result<Resp> <method>(const ReqArgs&...) const noexcept` (encodes via `logos::sdk::encode`, calls `call_cbor`, decodes via `logos::sdk::decode`, clears `logos_response_owner_t`, wipes sensitive buffers on all paths per `G276`).
      - **Async (callback):** `Result<AsyncCallHandle> submit_<method>(const ReqArgs&..., Callback&& cb, AsyncOptions opts = {}) const`
      - **Async (C++20 `co_await`):** `auto async_<method>(const ReqArgs&..., AsyncOptions opts = {}) const` — custom awaitable whose destructor cancels `lcn_bridge_async_call_t` if the coroutine frame is destroyed early.
      - **Events (RAII):** `Result<Subscription> subscribe_<event>(EventFn&& on_event, EndFn&& on_end = {}) const` — move-only `Subscription` unsubscribes automatically in `~Subscription()`.

---

### 4.2 Rust Wrapper (`logos-sdk-rust`: `logos-sdk-gen host-bridge`)

- **CLI:**
  ```sh
  logos-sdk-gen host-bridge --bridge <bridge_name> \
    --bind [<alias>=]<target.lcnbd> [--bind ...] --out <dir>
  ```
- **Output:** `<bridge>_host.rs` (safe `Send + Sync` Rust, zero `unsafe` in caller code, reuses `logos-sdk-gen` contract types, deterministic CBOR codec, `Failure`, and `Sensitive<T>`; Stage 1 `.c` files compile seamlessly via a 5-line `cc::Build` in the host crate's `build.rs`).
- **API:**
  - `pub fn static_binding() -> &'static logos_runtime_native_binding_t`
  - `pub struct <Bridge>Host` (`Default + Clone + Send + Sync`):
    - `pub fn is_ready(&self) -> bool`, `pub fn on_ready(&self, ...)`
    - `pub fn <alias>(&self) -> <Alias>Proxy<'_>` / `pub fn <alias>_on<'a>(&'a self, target_module: &'a str) -> <Alias>Proxy<'a>`:
      - **Sync:** `pub fn <method>(&self, ...) -> Result<Resp, Failure>`
      - **Async (executor-agnostic `std::future::Future`):** `pub async fn <method>_async(&self, ..., opts: AsyncOptions) -> Result<Resp, Failure>` — `Drop` on an unfinished `Future` calls `lcn_bridge_async_cancel` + `lcn_bridge_async_release` automatically.
      - **Events (`Drop` RAII):** `pub fn subscribe_<event>(&self, on_event: impl Fn(Result<EventPayload, Failure>) + Send + Sync + 'static) -> Result<Subscription, Failure>` — wraps `extern "C"` callback in `std::panic::catch_unwind` so a handler panic never unwinds across the C ABI.

---

### 4.3 Nim Wrapper (`logos-sdk-nim`: `lcn-gen host-bridge`)

- **CLI:**
  ```sh
  lcn-gen host-bridge --bridge:<bridge_name> \
    --bind:[<alias>=]<target.lcnbd> [--bind:...] --out:<dir>
  ```
- **Output:** `<bridge>_host.nim` (embeds `{.compile: "<bridge>_bridge.c".}` and `{.compile: "lcn_bridge_rt.c".}` directly so Nim hosts need zero extra build steps!) + optional Chronos async adapter `<bridge>_host_chronos.nim` (`--mm:orc` and `--mm:refc`, passing `lcn-common lint-callbacks`).
- **API:**
  - `proc staticBinding*(): ptr LogosRuntimeNativeBinding`
  - `type <Bridge>Host*` (`init<Bridge>Host()`):
    - `proc isReady*(h: <Bridge>Host): bool`, `proc onReady*(h: <Bridge>Host, ...)`
    - `proc <alias>*(h: <Bridge>Host): <Alias>Proxy` / `proc <alias>*(h: <Bridge>Host, targetModule: string): <Alias>Proxy`:
      - **Sync:** `proc <method>*(...): Result[Resp, InvocationFailure]` (`{.gcsafe, raises: [].}`)
      - **Async (callback, zero Chronos requirement):** `proc submit<Method>*(..., cb: ..., opts = ...): Result[BridgeAsyncCall, InvocationFailure]`
      - **Async (Chronos `Future`, `<bridge>_host_chronos.nim`):** `proc <method>Async*(...): Future[Result[Resp, InvocationFailure]]` — marshals completion from Runtime worker threads onto the caller's Chronos `AsyncEvent` loop safely and wires Chronos cancellation to `lcn_bridge_async_cancel`.
      - **Events (RAII / explicit `unsubscribe`):** `proc subscribe<Event>*(..., onEvent: ...): Result[BridgeSubscription, InvocationFailure]` — foreign-thread-safe `{.cdecl.}` trampolines passing `lcn-common lint-callbacks`, freeing shared closure state only after `lcn_bridge_rt` confirms callback drain.

---

## 5. End-to-End Workflow (Identical on Desktop & Mobile)

### 5.1 Build Time
```sh
# 1. Generate Stage 1 pure-C11 bridge sources + CA policy needs
lcn-common bridge \
  --bridge:app_bridge \
  --out:gen/bridge \
  --bind:storage.lcnbd \
  --bind:delivery.lcnbd \
  --bind:rpc=blockchain_public_rpc.lcnbd \
  --emit-runtime \
  --emit-needs:gen/bridge/app_bridge_needs.json

# 2. Generate Stage 2 wrapper for the host app's language (e.g. C++20)
logos-cpp-gen host-bridge \
  --bridge:app_bridge \
  --out:gen/bridge \
  --bind:storage.lcnbd \
  --bind:delivery.lcnbd \
  --bind:rpc=blockchain_public_rpc.lcnbd

# 3. Compile gen/bridge/lcn_bridge_rt.c and gen/bridge/app_bridge_bridge.c directly
#    into the host executable (or Android JNI library) with -fvisibility=hidden.
```

### 5.2 Host App Runtime Usage (C++20 Example — Identical on Linux, macOS, Windows, iOS, Android)
```cpp
#include <logos_runtime.h>
#include "gen/bridge/app_bridge_host.hpp"

int main() {
    logos_runtime_t* rt = nullptr;
    logos_runtime_create(&cfg, &rt, &err);

    // Register the statically-linked bridge module (plus any other direct_static modules on mobile)
    logos_runtime_register_binding(rt, &logos::host::app_bridge::static_binding(), &err);

    // On desktop, cfg can still load target modules via Package Manager, hosted_dynamic, or remote!
    logos_runtime_start(rt, &err);

    logos::host::app_bridge::BridgeHost bridge;

    // Subscribe to events (carried across RouteLease renewals automatically)
    auto sub = bridge.delivery().subscribe_message_received(
        [](const delivery::MessageEvent& ev) { /* post to UI thread */ });

    // Sync or non-blocking async calls over the leased-CBOR fast-path
    auto cid = bridge.storage().put_bytes(payload);
    auto tip = co_await bridge.rpc("lez_public_rpc_1").async_get_tip_height();

    // Clean shutdown: _MODULE_destroy drains all in-flight host calls & callbacks
    logos_runtime_request_shutdown(rt, &err);
    logos_runtime_wait_for_shutdown(rt, 0, &err);
    logos_runtime_destroy(rt);
}
```

---

## 6. Phased Implementation Plan & Effort Estimates

### Stage 1 — `logos-sdk-common` (`lcn-common bridge`) (~10–13 engineering days)

| Step | Deliverable | Verification & Planted Controls | Est. |
|---|---|---|---|
| **S1.1** | **Pure-C11 table-driven deterministic CBOR codec, validator & `G276` wiper (`lcn_bridge_rt_cbor.{h,c}` + table emitter in `logos_sdk_common/codegen/bridgec.nim`)** | 231 pinned CBOR oracle vectors; 100k differential schema runs vs Nim validator; ASan/UBSan + `marked_call` / `marked_input` sensitive-memory wipe checks; depth-1024 heap-stack test (`G59`). | 4–5 d |
| **S1.2** | **Pure-C11 lifecycle drain gate, `RouteLease` engine & leased-CBOR fast-path (`lcn_bridge_rt.{h,c}`)** implementing `ROUTE-LEASE.md` R1–R9 (sync + non-blocking async `prepare_call` cold open, renewal, subscription carry-over, dynamic target-provider map, multi-Runtime test slots) | C11 port of `standin` lease conformance suite: cold open, proactive renewal ahead of `expires_at`, early `observe_end` recovery, subscription carry-over, R5 non-retry on `TIMEOUT`/`TRANSPORT`, and TSan 1,000-iteration concurrent host-call vs `_MODULE_destroy` race check. | 4–5 d |
| **S1.3** | **`lcn-common bridge` CLI, `<bridge>_bridge.{h,c}` emitter (`lcn_<bridge>_static_binding` + leased-CBOR + typed C API), and `--emit-needs`** | Compile under `-std=c11 -Wall -Wextra -Werror -Wpedantic -fvisibility=hidden` (GCC & Clang) and C++20; `schemaResponses` & `accessRoots` byte-for-byte parity vs `describe.nim`; verify Android JNI `.so` linking static bridge passes `mobile-audit` with zero leaked `logos_*` / `lcn_bridge_*` dynamic exports and zero `dlopen`/`dlsym`. | 1.5–2 d |
| **S1.4** | **End-to-end `liblogos_runtime` integration check** from a statically-linked C host bridge calling target providers realized in `direct_static`, `hosted_dynamic` (`process`), and `logos.remote.tls-tcp` | Same host binary calls all 3 provider realizations seamlessly; zero ASan/TSan/LSan leaks. | 1 d |

### Stage 2 — Typed Language Wrappers over Leased-CBOR Fast-Path (~6–8 engineering days, parallelizable)

| Step | Deliverable | Verification & Planted Controls | Est. |
|---|---|---|---|
| **S2.1 (`logos-sdk-cpp`)** | **`logos-cpp-gen host-bridge`** emitting `<bridge>_host.hpp` (`static_binding()`, sync `Result<T>`, callback + C++20 `co_await` async with destructor cancel, RAII `Subscription`, `-fno-exceptions` support) | Full compiler matrix (GCC 13–15, Clang 18/21, C++20/23, exceptions on & off); early coroutine-drop cancellation planted control; `G276` `Sensitive<T>` erasure check; TSan shutdown race check. | 2–2.5 d |
| **S2.2 (`logos-sdk-rust`)** | **`logos-sdk-gen host-bridge`** emitting `<bridge>_host.rs` (`static_binding()`, sync `Result<T, Failure>`, executor-agnostic `Future` with `Drop` cancel, `Drop` `Subscription`, `catch_unwind` callback guard) | Cargo test + ASan/TSan on FFI glue; `Future` drop mid-flight cancels underlying `logos_async_call_t`; panic-in-event-handler planted control verifies `catch_unwind` prevents UB across `extern "C"`. | 2–2.5 d |
| **S2.3 (`logos-sdk-nim`)** | **`lcn-gen host-bridge`** emitting `<bridge>_host.nim` (`{.compile.}` auto-compilation of `.c` files) + optional Chronos async adapter (`--mm:orc` & `--mm:refc`, foreign-thread-safe callback trampolines) | Tested under `--mm:orc`, `--mm:refc`, `-d:asan`, `-d:tsan`; `lcn-common lint-callbacks` passes with zero violations; Chronos foreign-thread wakeup + `Future` cancellation test. | 2–3 d |
