# Exercise gameplay offline

The developer simulator provides a deterministic, single-mod world for the [0.1.0 gameplay design](../design/gameplay.md). The world is an in-memory model, with synthetic assets, flat ground, a controllable clock and explicit fixture updates. **No game process, renderer, audio device, save file or controller participates.** This guide describes simulation behaviour only.

The [public operation declarations](../../spec/modules/gameplay.json) specify the intended game-facing behaviour. The [runtime probe](../../tests/runtime/gameplay.lua) exercises all 135 gameplay operation names, including negative paths. A passing probe covers the cases in that file. It cannot certify all possible inputs, performance, real game behaviour or compatibility with another host.

## Start with a trace

Read [the simulator guide and trust warning](simulator.md) and review all source you plan to run. The local interpreter executes with your own privileges. Use only a trusted interpreter and trusted packages. The following commands assume local interpreter names on your PATH.

```sh
python3 tools/runtime_tests.py lua gameplay --interpreter lua5.4
python3 tools/runtime_tests.py luau gameplay --interpreter luau
python3 tools/simulate.py examples/waypoint --trusted --interpreter lua5.4 --fixture fixtures/waypoint.json --out trip.json
```

Open the output JSON. A successful trip has a request, a later `gameplay` event with `data.operation` equal to `Player.teleportToWaypoint` and the confirmed `data.position`, then a successful completion. A failed operation has a completion with an error code. Rejection before a task is accepted returns an error to the script immediately. A request on its own proves no movement. Frames hold drawing commands independently of gameplay events.

Try the following fixture with the reviewed waypoint example. The example uses L1 + R1 + L3. The first neutral input arms the press. The marker height is only a hint.

```json
{
  "steps": [
    {"op":"start"},
    {"op":"tick","time":0,"snapshot":{
      "player":{"id":"a","vehicle":"v1","seat":0,"position":{"x":0,"y":0,"z":1}},
      "vehicles":{"v1":{"speed":10}},
      "world":{"groundZ":2,"waypoint":{"x":50,"y":20,"z":80}}
    }},
    {"op":"tick","time":20,"snapshot":{"input":{"buttons":{"l1":true,"r1":true,"l3":true}}}},
    {"op":"tick","time":40,"snapshot":{"world":{"loaded":false}}},
    {"op":"tick","time":60,"snapshot":{"world":{"loaded":true}}},
    {"op":"stop"}
  ]
}
```

At 40 ms the job is pending and no one has moved. At 60 ms the driver and vehicle land at (50, 20, 3) with zero residual speed. Replace the last tick time with 2520 to hit the deadline exactly. The task times out before commit. Alternatively, change the marker or remove the vehicle during loading. The old request must not move the replacement target.

## Fixture fields

Gameplay fields inside `tick.snapshot` are **patches**. Omitted gameplay fields retain the previous value. Input edges follow their own rules. A fresh runtime starts with no character, no vehicles, no map pin, a clear sky and a noon clock. Supply `player` explicitly when testing actor commands. Fixture data is trusted test input. The Python preflight checks the overall envelope but does not check every gameplay field.

| Field | Simulation meaning |
| --- | --- |
| `player.id` | String identity for a borrowed character. A different ID replaces the character, invalidates the old handles and ends character-specific effects. Use `player: false` to remove it. |
| `player.position`, `player.heading` | World point in metres and heading in degrees. While seated they update the vehicle's pose. Default on-foot position is (0, 0, 1). |
| `player.vehicle`, `player.seat` | A string key in `vehicles` and a zero-based seat. Default driver 0. Use `vehicle: false` to exit. Vehicles are patched before the player. |
| `player.health`, `player.maxHealth`, `player.armour`, `player.maxArmour` | Authoritative character points. Defaults 100, 100, 0 and 100. Direct updates are fixture setup and bypass protection. |
| `player.damage`, `player.ragdollMs` | One incoming damage or fall event, affected by invincibility and ragdoll suppression. These inputs are processed before new commands commit. |
| `player.control`, `player.wanted`, `player.maxWanted` | Boolean character control and nonnegative star levels. Defaults true, 0 and 5. Use the runner's suspend step to suspend all callback dispatch. |
| `player.inventory` | Replacement map from synthetic item IDs to nonnegative quantities. Loaned quantities are tracked separately. |
| `vehicles.<key>` | Borrowed car record. Set the value to false to retire it. Recreating the same key creates a new generation. |
| Vehicle fields | Optional `model`, `position`, `heading`, `speed` in m/s, `gear`, booleans `running` and `driveable`, and `body`, `engine`, `fuel` in [0,1]. Speed describes observed motion. Borrowed cars change position only on explicit updates or accepted moves. |
| `world.waypoint` | A complete point or false. A missing marker returns nil without error from the read API. Travel without a marker returns `NOT_FOUND`. |
| `world.groundZ`, `world.loaded`, `world.water`, `world.blocked` | The single horizontal plane defaults to height 0, loaded, dry and clear. Unloaded space delays streaming jobs. Water prevents dry landings. Blocked space rejects clearance checks and closes routes. |
| `world.clock`, `world.weather` | A complete 24-hour record such as `{"hour":9,"minute":15,"second":0}` and a public weather enum string. An explicit patch supersedes the corresponding clock or weather lease. |

Points use `{"x":0,"y":0,"z":1}`. All session times are integer milliseconds. A missing player returns ordinary absence for optional local observations. An absent vehicle is different from a stale vehicle handle. Reacquire references after a switch, suspension or reload.

## What the simulator models

| Modules | What to exercise | Simplifications |
| --- | --- | --- |
| Player, Ped, Vehicle | Seated or on-foot observations, seat ownership, health, armour, pursuit caps, temporary overrides, repairs, vehicle creation, entry and exit | No combat, pursuit AI, seat transitions or tyre simulation. The model confirms seat records and body and engine condition. Control restrictions occupy a lease without filtering physical input. |
| Entity, Object, Physics | Typed identity, casts, ownership, stale references, attachment cycles, visibility, velocity, impulses, gravity and timed forces | Simple radii approximate body size. The model integrates free owned bodies at tick intervals. There is no rigid body solver. Attachment offsets rotate with the parent and Euler angles add componentwise. |
| World | Clock rollover, clock holds, weather blending, simulation speed, grounded travel, ray hits and nearby queries | One plane and spherical query targets. No terrain mesh, interiors, streaming engine, trailers or post-landing rescue. A teleport confirms the model position during the committing poll. |
| Animation, AI | Playback channels, clip progress and interruption, directives, following, arrival and cancellation | Synthetic one-second clip cycles. Walking, patrol and driving use linear steps. No skeleton, blending visuals, traffic avoidance or navigation mesh. |
| Camera | Projection, inverse ray, fixed views, follow, interpolation and path completion | A perspective calculation with an initial 16:9 aspect and a fixed default camera. The latest draw supplies viewport aspect. A blocked fixture substitutes for obstruction testing. |
| Audio, Particle, Blip, HUD | Attributed effect requests, channels, caps, fades, updates and release | They produce event data and simulated lifetime records. They do not produce sound, pixels, map icons or hardware effects. A synthetic one-shot voice counts for one second. |
| Inventory | Separate loan balances, equip and consume operations, protected stock and expiry | Two synthetic items only. Consuming a snack changes the loan count without biological or combat effects. |
| Route | Planning, distance, duration estimates, progress, arrival and rerouting | Straight legs via the requested stops. The estimates use 1.5 m/s walking and 12 m/s driving. Progress projects onto the current leg. Pass within 5 m of each stop in order. |

Timed requests use the session clock and settle starting on the tick after submission. Task cancellation, permission loss, quota checks and revocation are handled by the shared runtime. Leases release ownership immediately. A release from a tick callback preserves observed values through that snapshot and applies restoration before the next tick. A single committed event, such as a heal, is not replayed or undone by stopping its author.

Gameplay changes emit `gameplay` with an operation name, optional position and optional effect metadata. Marker, sound, prompt and particle leases can also produce `effectEnded`. An effect ID correlates presentation events within a generation. It is never a script handle. Inspect the trace and the next public observation together. Some visual state, such as door position or applied wheel style, has no public getter.

## Synthetic catalogue

Ask `L.Catalog.find(kind, id)` before using a name. The offline entries are intentionally fictional. They have no correspondence to game assets.

| Kind | IDs | Details |
| --- | --- | --- |
| Vehicle | `sim.car`, `sim.bike` | Four seats or two. The car supports door indices 0–3. The `wheels` slot accepts `sim.classic` and `sim.sport`. |
| Ped and object | `sim.ped`, `sim.box` | A character and a prop. Dynamic boxes have a mass of 10 kg. |
| Animation and outfit | `sim.wave`, `sim.jacket` | Full or upper body. The jacket fits the `torso` slot. No facial animation or named attachment sockets. |
| Audio and particle | `sim.chime`, `sim.spark` | Logical cue and tintable effect. |
| Item | `sim.tool`, `sim.snack` | Equip the tool or consume units from a snack loan. |

A vehicle created by a fixture is borrowed even when its model matches an owned spawn. Do not expect `Vehicle.engine`, `Entity.remove` or other ownership-sensitive commands to work on it. Repair is allowed while the player is its confirmed driver. Use a model spawn to test ownership explicitly.

## Negative cases worth repeating

- Remove `vehicle.read` while a speedometer is displayed. The next frame should omit the vehicle telemetry. Remove `vehicle.spawn` while a temporary car is occupied. Authority is withdrawn without deleting the occupied car.
- Keep a ground query pending, then suspend or cancel. On resume, submit new work and verify that the old request did not retain capacity or replay the move.
- Request two weather overrides in one tick. Only the first receives a lease. Replace it with a fixture weather update and verify that stale cleanup cannot overwrite the fixture.
- Capture a pending spawn, mutate its input record and then inspect the resulting position. The host must use the copied point. Remove the entity and query the old reference. `Entity.exists` returns false while its pose read fails with `STALE_HANDLE`.
- Trigger a route, an audio loop and an attached particle, then stop or switch characters. Inspect terminal events and cleanup. No actual game state exists to recover in this simulator.

## Adapter boundary

The public [dispatcher](../../runtime/gameplay.lua) installs only operations exposed by an adapter. The [simulation adapter](../../runtime/sim_world.lua) is enabled by the trusted developer runner. With no adapter installed, gameplay operations are unadvertised. Each game host must independently implement and verify its own snapshots, confirmation, revocation, conflict arbitration and resource limits. The developer simulator is neither a sandbox nor evidence of live support.
