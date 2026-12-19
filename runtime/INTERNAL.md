# Portable runtime interface

The modules in this directory are standalone Lua 5.4 and Luau chunks. They use no file or network services. The [desktop driver](../tools/simulate.py) joins reviewed source files into one script. The desktop interpreter runs with the caller's privileges. Package code must be trusted.

## Order of installation

1. `core.lua` returns `create(config, installers)`. Create one instance per package generation.
2. `graphics.lua` registers graphics and input. Each draw handler gets fresh state.
3. `sim_world.lua` provides the synthetic world when `config.simulated` is true. For a Story v1 or Canvas v1 host, install `story.lua` here instead. It consumes snapshots and the private submit, poll, cancel and release functions. The external adapter remains responsible for confirming the operation and arbitrating owners across packages.
4. `gameplay.lua` registers the reads and commands supplied by the adapter. Missing operations stay unavailable.
5. `simulator.lua` runs the [fixture](../docs/guides/simulator.md) and serializes a trace. `modules.lua` takes the runtime and checked source factories. It returns an entry function with a generation-local cache. Desktop and compact hosts use the same resolver. A package can import siblings at startup without a filesystem or a pattern library.

Canvas sets `canvas=true`. The recorder preflights the full cost of a compound shape before appending rectangles. A compact host also sets `compactHud=true` to apply the translation and uniform scale to each submitted point, dimension, radius and text size. The desktop preview retains the transform for SVG rendering.

The driver takes `registry`, `types` and `limits` from `configuration(read_registry())`. Each registry entry contains ordered parameter type names, phases and required permissions. Also supply `id`, `language`, `manifest`, `grants`, `assets` and a private `store`. A restricted host sets `restricted=true` and supplies only the allowed registry entries. The simulator checks every registration against the full registry. Neither mode provides process isolation.

## Host contract

- Only `R.L` is public. `R.define(name, fn)` wraps operations in phase, argument and permission checks. Return a result or `R.fail(code, message)`. `R.copy` copies plain data while preserving opaque handles. `R.handle`, `R.get` and `R.invalidate` track membership by identity.
- `R.start(entry, ms)` evaluates the package. `R.tick(ms, snapshot)` copies a stable observation, polls pending work and dispatches input, timers and callbacks. `R.draw(ms, width, height)` produces one ordered list. Times are monotonic milliseconds. Use `R.suspend()` and `R.resume()` across missing observations. `R.setGrants(list)` cancels pending actions and releases claims that lost permission.
- Hooks execute in installation order. Tick hooks are `beforeTick` and `tick`. Draw hooks are `beforeDraw`, `drawHandler` and `afterDraw`. Lifecycle hooks are `start`, `suspend`, `resume`, `grants` and `stop`.
- `R.gameplay.reads` maps names to observers. Commands prepare a job with `poll`, optional `cancel` and `timeoutMs`. The core owns the task after acceptance. Commit only from a later poll. `R.lease(key, cleanup)` reserves a claim in a shared owners table. Release it once when ownership ends.
- Provide `config.emit(event)` for bounded diagnostics on a long-running host. The test fallback collects events in memory. `R.stop(reason)` releases owned state. Hosts without protected calls must terminate the generation on VM failure and discard all output independently. A real host must enforce isolation, time and memory limits outside the script.
- See the [gameplay model](../docs/guides/runtime-gameplay.md), [graphics model](../docs/guides/runtime-graphics.md) and [runtime probes](../tests/runtime/).

## Settings v1

The portable codec in `storage.lua` serializes bounded values without executing input. A host may install `config.codec`, a fast JSON string cost callback `config.stringBytes`, and the private callback `config.persistence`. The latter accepts `keys`, `get` and `commit`. Reads return sorted keys or an encoded value. A missing key yields nil. A commit receives a key, an encoded value and its compact JSON size. A nil value deletes a key. The callback returns a boolean result or nil and an error code. Host adapters must enforce identity, grants, per-package budgets and atomic replacement before acknowledging success. Never expose a filesystem path or any of these callbacks to a mod.

The simulator uses a fixture-backed in-memory map with no persistence callback. Both paths settle at most one storage task per tick for Settings v1. A failure clears the pending key without replacing a committed value. Cancellation before settlement never calls the backend.
