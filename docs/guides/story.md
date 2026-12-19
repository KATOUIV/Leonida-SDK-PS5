# Story v1 developer profile

**Experimental profile · public beta 0.1.0 · PS5 story mode.** Story v1 adds 15 operations to the 44 in [HUD v1](hud.md). The [profile file](../../spec/story-v1.json) lists all 59 operation names and ten possible permissions. Use this profile to check an existing Story v1 project. For a new PS5 export, start with [Symbols v1](game-symbols.md). Offline results describe the simulator only.

## Check a package

Use one `manifest.json` and one entry file named `main.lua` or `main.luau`. Import only `@leonida/sdk`. Omit `scripts/` and `assets/`. Declare only the permissions you use. Write direct calls as `L.Module.function(...)` so the checker can find them.

Run these commands from the SDK root. They read source without executing it.

```sh
python3 tools/sdk.py check --profile story-v1 examples/waypoint examples/coordinates examples/speedometer
python3 tools/sdk.py find --profile story-v1 Player
python3 tools/sdk.py show --profile story-v1 Player.heal
```

The preflight rejects extra permissions, unsupported direct calls and additional source or asset directories. It cannot determine every argument value, follow aliases or predict runtime state. An accepted package can still fail at runtime. Use `L.SDK.supports` for availability and `L.SDK.has` for grants. Omitting `--profile` selects the broader simulator API.

## What changes from the overlay profile

| Need | Story v1 contract | Required permission |
|---|---|---|
| Observe the player | `Player.ped()` returns the current character reference or nil. Reacquire references after a player change. | `player.read` |
| Read the world | `World.clock()` returns the story clock. `World.waypoint()` returns nil if no marker is set. Its Z coordinate is always 0, a placeholder that gives no ground height. | `world.read` |
| Travel to the marker | Request `Player.teleportToWaypoint()` during tick. Wait for a successful task result. The host checks the destination and includes a vehicle only when the player drives it. | `player.teleport` |
| Restore health | Call `Player.heal()` without a points value to fill current health. Explicit point amounts are unsupported and yield `UNSUPPORTED`. Healing cannot revive a dead character. | `player.health` |
| Protect the player | `Player.invincible()` and `Player.suppressRagdoll()` are independent requests. Retain each granted lease separately. | `player.protect` |
| Repair the current vehicle | Get the current reference with `Player.vehicle()`, then request `Vehicle.repair(vehicle)`. Only the local driver can repair it. A passenger or stale reference can be refused. | `player.read` for the lookup and `vehicle.repair` for the request |
| Slow simulation time | `World.slowMotion(scale)` accepts 0.05 through 1 and returns a task for a lease. Host timers use real time. | `world.time` |
| Observe work and clean up | Use `Task.status`, `Task.result`, `Task.cancel`, `Lease.active`, `Lease.release` and `Events.onStop`. | Baseline |

All 44 overlay operations remain available, including vehicle speed with `vehicle.read`, digital controller input with `input.read` and recording with `graphics.draw`. Controller reads leave gameplay input active. Keep each display list within 48 commands. Use rounded rectangles and one literal UTF-8 line of at most 79 **bytes** per text command. The only accepted text style field is `size`. Layers, opacity and the saved state stack are available. Storage, custom textures, font loading, arbitrary game calls and general controller capture are outside this profile.

## Handle changes across ticks

1. Submit a gameplay request in a tick handler after an explicit player action. Capture both return values. An immediate error means no task was accepted. Avoid sending a new request while the previous task is pending.
2. On subsequent ticks inspect `Task.status(task)`. Once terminal, consume `Task.result(task)` exactly once and check its error. A task may fail after being accepted. If the result is a lease, save it before clearing the pending task.
3. When the option ends, release its active lease. Register `Events.onStop` at startup to cancel outstanding tasks and release held leases. Cancellation can lose a race with completion. Releasing a lease does not reverse a completed trip, repair or heal.

## Simulate a reviewed example

**The desktop interpreter runs with your system privileges.** Inspect the [waypoint source](../../examples/waypoint/main.lua), its manifest, the [SDK runtime](../../runtime/) and the interpreter before running it. Supply `--trusted` only after personally reviewing the code. The simulator has no sandbox. Use static preflight alone for unfamiliar packages.

```sh
python3 tools/simulate.py examples/waypoint --profile story-v1 --trusted --interpreter lua5.4 --fixture fixtures/waypoint.json --out trip.json
```

The [fixture](../../fixtures/waypoint.json) starts with neutral input, then sends L1 + R1 + L3. Check `trip.json` for 59 registered names in `supported`, one successful travel completion and the log message `Arrived`. The simulated destination is (50, 20, 3). The profile's zero marker height never selects the landing surface. Set `world.waypoint` to `false` in a copy of the fixture to exercise the missing-marker case. Expect no travel request.

Use the [simulator guide](simulator.md) for trace fields and the [gameplay model](runtime-gameplay.md) for synthetic world inputs. The [drawing preview](runtime-graphics.md) can render the two overlay examples. Those guides describe the full simulator API. Apply the Story v1 restrictions above when targeting this profile.

## Reversible effect example

[Focus](../../examples/focus/main.luau) requests half speed with L1 + R1 + D-pad Left. It draws a countdown only after the lease is granted. Press again to cancel or release early. Otherwise it restores the prior state after four seconds. The game still receives the buttons. The [fixture](../../fixtures/focus.json) also removes the time permission while a second effect is active.

Only run this preview after reviewing the package, interpreter and runtime. It uses your local interpreter with your account privileges.

```sh
python3 tools/simulate.py examples/focus --profile story-v1 --trusted --interpreter luau --fixture fixtures/focus.json --out focus.json
python3 tools/render.py focus.json --frame 1 --out focus.svg
```

The second frame reads 2.0 seconds. Both the expiry frame and the permission-loss frame should be empty. A host may round the requested speed to whole percentages. Other active overrides may take precedence. Check the actual effect on hardware.
