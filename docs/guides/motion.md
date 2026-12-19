# Motion v1

**Experimental · story mode · game verification pending.** Motion v1 includes [Map v1](map.md) and five more operations, for 82 total. A mod can observe a selected full-body animation on the local player, display progress and discover the available names. It cannot start, seek or stop playback in this profile.

## Inspect Clip Meter

Review [Clip Meter](../../examples/clipmeter/main.luau), [the manifest](../../examples/clipmeter/manifest.json) and [the nine snapshots](../../fixtures/clipmeter.json). Static checks use Python and never run mod code.

```sh
python3 tools/sdk.py inspect examples/clipmeter --profile motion-v1
python3 tools/sdk.py show Animation.current
```

The simulator has **no sandbox**. Personally review every source, its imports and [the runtime](../../runtime/) before executing a mod. With a trusted Luau CLI, run these commands from the SDK root. Replace `luau` with the absolute path to the CLI if needed. Keep outputs outside the package.

```sh
python3 tools/simulate.py examples/clipmeter --profile motion-v1 --trusted --interpreter luau --fixture fixtures/clipmeter.json --out clips.json
python3 tools/render.py clips.json --frame 2 --out pushups.svg
```

Frame 2 shows **Push-ups · LOOP · 75%**. The next frame is at 5% of a new cycle. Frames 4, 6 and 8 are empty after interruption, entering a car and losing read access. Frame 5 uses a synthetic rate of 1.5. Frame 7 shows **Cheer · ONCE · 80%**.

## Observe one tick

Declare `player.read` for `Player.ped` and `animation.read` for `Animation.current`. Drawing also needs `graphics.draw`. Read state in a tick, resolve catalog labels in start or tick, then draw from the cached result. Drop the previous display when state is missing. Do not retain a player reference across character switches.

```lua
local L = require("@leonida/sdk")
local current
L.Events.onTick(function()
    current = nil
    local ped, playerError = L.Player.ped()
    if playerError or not ped then return end
    local state, readError = L.Animation.current(ped, "fullBody")
    if readError or not state then return end
    local item, lookupError = L.Catalog.find("animation", state.clip)
    if lookupError or not item then return end
    current = {label = item.label, progress = state.progress}
end)
```

The experimental target recognizes 40 selected default presets played for the local character. A custom clip from the same collection, a paired performance, an unknown layer or an unrelated story action must not inherit a public preset name. Use only `fullBody`. When no eligible state is known, the result is `nil` without an error. Permission denial is `nil, err` with code `DENIED`. Progress covers one cycle from 0 to 1. The target reports the preset's nominal rate of 1. It does not measure elapsed real time or adjust the value for slow motion.

A simulator tick can supply `snapshot.player.animation` as `false` or a complete record. An omitted sample clears the previous observation. Numeric progress must be in 0–1 and rate in 0.25–2. These values are observations, never playback commands.

```json
{"clip":"fitness.pushups","progress":0.75,"rate":1,"looping":true}
```

## Discover content and operation names

[The public directory](../../spec/motion-catalog.json) contains 40 case-sensitive animation IDs in three groups, `dance.`, `fitness.` and `gesture.`. Call `Catalog.browse("animation")` for 32 items. Continue with `Catalog.browse("animation", nil, first.nextCursor)` for the last eight. A prefix filters the result. Reuse a cursor only with the same kind and prefix in the same generation. Keep at most 128 recent cursors. On `STALE_HANDLE`, start a new query. Changes to a returned object never modify the catalog.

`Native.aliases("Animation.current")` returns `GET_ENTITY_ANIM_CURRENT_TIME` and `IS_ENTITY_PLAYING_ANIM`. `Native.describe(name)` explains the corresponding typed operation and permission. These names are migration hints. There is no invocation by string, and discovery grants no access to the player's state. Unknown names return ordinary absence. The [full simulator](simulator.md) keeps its own synthetic catalog. Select `motion-v1` explicitly to use this directory.
