# Architecture and host contract

**Public beta 0.1.0.** For GTA VI 1.0.2.1 on PS5 in single-player story mode, use the separately supplied Leonida Menu v0.7.1 with Lua4u v13 and [Symbols v1](../guides/game-symbols.md).

This document describes the full SDK design and the responsibilities of a host. Symbols v1 declares a subset of the full API. Host isolation, timing and cleanup require independent verification on the target build.

## What runs offline

The [simulator](../guides/simulator.md) executes a reviewed package against synthetic snapshots. It registers 221 operations across 33 modules. The trace's `supported` list and `L.SDK.supports` describe registration for that run. They cannot certify complete semantics or predict which operations a game host will expose. Permission checks are separate.

| Component | Observable behaviour today |
|---|---|
| [Python driver](../../tools/simulate.py) | Checks a package and fixture, combines local source modules and starts the chosen interpreter. |
| [Portable core](../../runtime/core.lua) | Dispatches lifecycle events, validates SDK calls and manages tasks, leases, timers, storage and handles. |
| [Gameplay dispatch](../../runtime/gameplay.lua) and [world model](../../runtime/sim_world.lua) | Read and update synthetic state. Results follow fixture inputs and model rules. Physics and streaming remain approximations. |
| [Graphics](../../runtime/graphics.lua) | Records a fresh display list and samples routed input. The [SVG preview](../guides/runtime-graphics.md) uses approximate text, labels for game symbols and optional package PNGs. |
| [Scenario runner](../../runtime/simulator.lua) | Applies explicit tick, draw, grants, suspend, resume, reload and stop steps. Emits events, supported names, frames, final store and state. |

One run exercises one package. Reload evaluates the same source with fresh runtime state and retains committed settings. A new invocation starts from the supplied fixture. Tick and draw timing comes from its steps. Use explicit suspend and resume steps to test transitions. Record the fixture and interpreter when reporting a result.

**Execution requires personal review.** The driver requires `--trusted` and a trusted local interpreter. Inspect every package source, local module and the runtime first. An SDK grant controls a call into the model. The interpreter still runs with the caller's operating system privileges. Only use static checks on unknown code.

## Lease ownership checks

A lease records the SDK operation that created it, even when its task completes on a later tick. `Lease.active` and `Lease.release` accept an optional issuing module. Comparison uses the exact case-sensitive module name. On mismatch, return `INVALID_ARGUMENT` before changing ownership or calling cleanup. Omitting the argument retains the general lease behaviour. Automatic cleanup on stop or permission loss applies regardless of this optional check.

## Target host architecture

An author writes a package in Lua 5.4 or Luau. Each uses `local L = require("@leonida/sdk")` and dot calls. A host negotiates the package version, supplies the SDK namespace, publishes snapshots and executes approved operations. Public documents contain no platform-specific addresses, game data, process tools or implementation secrets. The only portability boundary is the versioned behaviour below.

```text
spec/profile.json + spec/modules/*.json
          │ validate and generate
          ├── public catalog, type hints, reference, AI context
          └── contract tests and package preflight

Author package → discovery → grants → one isolated VM per installed mod
                              │
               ┌──────────────┴──────────────┐
               │                             │
         simulation tick                 draw callback
      snapshot → commands             snapshot → draw list
               │                             │
       policy + ownership                 validation
               │                             │
       host execution                  frame compositor
               │
        typed completions → next snapshot
```

### Responsibility boundaries

| Component | Owns | Must never trust |
|---|---|---|
| Public SDK | Types, documented semantics, examples, compatibility tests | A proposed entry as evidence of live support |
| Package manager | Immutable package version, grants, private store identity | An author string or mod ID as proof of ownership |
| Script supervisor | VM lifetime, limits, dependency graph, module cache | A handler returning or performing cleanup |
| Snapshot service | Stable values, generation and sequence | A mod's reference as a live object |
| Action service | Authorization, validation, execution, terminal results | Permission at enqueue as sufficient at commit |
| Renderer | Frame lists, resource retention, clipping, composition | Any script-supplied size, coordinate, text or resource |
| Private platform adapter | Mapping reviewed operations to supported game behaviour | Arbitrary caller-selected functions or memory |

The public package, docs and generators must build on a machine without the game. A host should consume a reviewed export of the catalog, implement a subset and expose support with `L.SDK.supports("Vehicle.speed")`. The host grants permissions separately. Public author tools never contact the host during validation.

## Data and calling convention

- Name operations as `Module.functionName` in metadata and `L.Vehicle.speed(vehicle)` in code. The function list is closed. Lookup is case-sensitive.
- UTF-8 strings are data, never formatting directives. Reject malformed UTF-8, embedded NUL, missing required fields, unknown record fields, sparse lists and non-finite numbers. Lists start at one. Portable integers are exact numbers in the range −(2^53−1) through 2^53−1. Enum members are exact strings. No implicit conversions.
- Plain records and lists cross the boundary by value. Optional parameters are trailing and may be omitted or nil. Treat snapshots as immutable. Input records are copied before a call returns. No mutation of them can change a pending request.
- Types ending in `Ref` and the handles `Lease`, `Subscription` and `Task<T>` are opaque host values. They are never represented by script-supplied integers. Type hints describe shapes for editing. A table constructed to look like a handle has no authority.
- All public functions use `value, err`. Success returns `value, nil`. Successful `void` returns `nil, nil`. An optional result such as `Player.vehicle()` can return `nil, nil` for ordinary absence. Failure yields `nil, Error`. Check the error before interpreting false, zero or nil. An unknown operation need not exist in the namespace. Use `SDK.supports` before accessing an optional module.
- `Error` has a stable uppercase `code`, short UTF-8 `message`, qualified `operation` and boolean `retryable`. Retryable means conditions might change, never permission to repeat a mutation blindly. No raw internal diagnostics in this record. The profile lists implicit failures, the function rows list additional ones.
- `Task<T>` means the immediate result is an opaque request. The typed result of `Task.result` is T. The second error return remains meaningful at both stages. A lease represents a reversible state change. A successful one-shot effect remains after a stop.

## State machine

| State | Allowed transitions | Commit point |
|---|---|---|
| Discovered | Rejected, ready | Schema, source tree, version and identity accepted offline |
| Ready | Starting, stopped | Host verifies story eligibility and grants |
| Starting | Running, faulted | Evaluate entry, then start callbacks. Discard provisional resources on failure |
| Running | Suspended, stopping, faulted | Each valid callback batch can be admitted separately |
| Suspended | Running, stopping | Input and mutation gates closed, no catch-up writes |
| Faulted | Stopping | Discard current batch and display list, record one public diagnostic |
| Stopping | Stopped | Fence previous generation, cancel uncommitted tasks and drain cleanup |
| Stopped | Starting after fresh validation, removed | All previous handles invalid |

Do not start a package merely because its directory appeared. On hot reload, preflight the replacement first. A failed preflight leaves the current generation untouched. Once replacement starts, stop the old generation, await the release fence, create a new VM, evaluate the new entry and run start handlers. A failed start leaves the mod stopped and preserves the last committed settings. No two generations can own the same output. A version upgrade of the platform adapter is outside script reload.

**Story eligibility.** A temporary pause, missing player or loading transition suspends dispatch, drops input edges, releases controller focus, clears the display list and cancels uncommitted gameplay work. Revalidate owned resources and snapshots before resuming. Never replay a press held through suspension. Loss of story eligibility stops all mods and requires a fresh manual start. The action service must close admission first, including during startup.

## Scheduler and clocks

One VM runs at most one callback at a time. Tick and draw frequencies are independent. Treat a tick as a fresh observation, not a promise of one tick per video frame. `Tick.sequence` strictly increases within one generation and may skip numbers. `time` is elapsed monotonic session time in milliseconds. `delta` is seconds of active time since the previous callback in that phase, zero on first dispatch or resume. Time scale in the game never adjusts these clocks. Timers measure active time and freeze during suspension.

1. Evaluate entry and local imports in start. Registration is allowed during entry and start handlers, except `onStart` which must be registered before entry completes. Then seal the event list. Timers may still be added in tick.
2. On each tick, publish one snapshot with terminal results, eligibility, controller states and edges. Deliver due timers ordered by deadline then registration, followed by tick handlers in registration order. A timer created inside a tick is never due within that same tick. Repeated deadlines coalesce, preserving cadence.
3. Reads in the same phase see the same snapshot. Within a tick, command effects are observable no earlier than the next snapshot. Recheck state and grants at execution. Host-wide arbitration follows activation order and then per-mod submission sequence. A pending action does not reserve unrelated resources.
4. Compose each mod's draw handlers in registration order into one isolated list. Use the most recent complete snapshot, no synchronous game calls. Publish the entire list atomically. A frame deadline miss may replay only the last complete valid list while still eligible. Discard on stop, suspension or generation mismatch. The private platform adapter never calls script code on a rendering thread.
5. On shutdown, close admission, fence old work, call stop handlers in reverse order when safe, reclaim remaining resources and discard module state. A fault may skip callbacks. Cleanup must still finish without script cooperation.

## Requests, cancellation and ownership

Use one logical request identity per generation and submission sequence. Only a completion matching the owner, generation, request and operation can settle a pending task. Delivery retries never repeat a committed action. Recheck permissions, entity identity, state, quotas and ownership at commit. Treat a character or occupied-vehicle change as invalidating an outstanding operation that depends on the previous identity.

```text
accepted → pending → succeeded(value) ──┐
                  ├→ failed(error) ─────┼→ consumed or expired
                  └→ cancelled ─────────┘
```

`Task.status` is observational. `Task.result` while pending returns `NOT_READY` without consuming. Otherwise it returns the typed result or terminal error and consumes once. A second consumer sees `STALE_HANDLE`. Cancellation is a request, never a promise to undo a committed action. Every terminal transition is final. Retain the newest 64 unread terminal tasks per mod, evict oldest first and release any undelivered owned resources. Timed-out work must not commit later. If a platform already accepted an irreversible operation, report that distinction and suppress all remaining dependent steps. Never claim a rollback that did not happen.

A lease owns an effect keyed by public resource identity and property. The first accepted writer wins until release or revocation. A competing write fails with `CONFLICT` unless a module explicitly documents composition. Record prior state at acquisition. Restore only if the object is still the same generation and the lease is still the effective owner. Never restore over a newer external state. On explicit release, deactivate the lease first, serialize restoration before accepting a new writer, and allow repeated cleanup. A cleanup failure quarantines the affected property until the host can reconcile state. Inform the author using a public diagnostic.

## Sandbox design targets

These requirements apply to a future game host. Static validation and the simulator provide no runtime isolation. The simulator checks some quotas and the Python driver limits wall time and captured output. A successful preview provides no measurement of the per-phase hardware budgets below.

- Separate state, globals, module cache, resource accounting and error boundaries per mod. Offer a curated, versioned subset of base, string, table, math and UTF-8 functions. No general file, network, debug, OS, foreign library, dynamic evaluation, arbitrary import or uncontrolled thread APIs. Accept text source only. Validate package content before execution. Never interpret stored data as code.
- Enforce capability declarations and current grants on reads, enqueue and commit. Starting with partial grants is allowed. Revoke dependent input, leases, queued changes and display lists promptly. All requests cross a typed, bounded interface. The application cannot access the host's internal references.
- Charge memory for VM state, queued messages, compiled chunks, retained results, decoded assets and display lists. Track external resources separately, including shared caches. Reject excessive work before large allocation. A bytecode instruction limit alone cannot bound long-running library operations. Require interruption checks, bounded host functions and supervision outside the VM.
- The general SDK design targets 8 MiB of VM memory, 32 active tasks, 64 leases, 64 subscriptions including 32 timers and 32 submitted commands per tick per mod. Start, tick, draw and stop budgets are 50, 4, 3 and 10 ms **per phase batch**. Enforce both CPU and wall deadlines. Validate these targets on hardware before marking support. A named host profile can override these targets. [Canvas v2](../guides/canvas-v2.md) allows up to 16 MiB per script. Drawing calls that cross the local command budget return `LIMIT`. Exhausting VM memory can end that script. Shared display capacity is checked separately when composing complete lists.
- A synchronous validation error rejects only that call. A script exception or phase overrun faults the generation. Discard unfinished commands. Attribute errors to the package-relative source, line, operation and phase without exposing private paths. Rate-limit logs to 10 accepted entries per rolling second of at most 512 bytes each. Do not write personal data or secrets.
- Across mods, bound total workload independently. Defer lower-priority draws rather than blocking gameplay. A host may refuse a new activation if it cannot reserve a safe budget. Record the reason. No promise of a particular frame rate or host capacity.

## Acceptance gates for a host

| Gate | Required evidence |
|---|---|
| Shapes | Parser, schemas, declaration syntax and valid/invalid packages pass on a clean machine |
| Simulated behaviour | Tick/draw separation, deterministic input, timeout, cancellation, duplicate completion, quota refusal and cleanup |
| Integration | Compatible profile, functioning host checks, ordinary gameplay, denial, stop, reload and conflicting writers |
| Live | Per-operation observations and release/recovery on each supported build, with a second review before public claims |
| Release | Compatibility diff, migration notes, owner-selected license, public-file review and explicit release approval |

An operation may be proposed in the catalog while omitted by a deployed host. Publish support per profile and operation. Never infer support from a matching name or a successful simulated test.
