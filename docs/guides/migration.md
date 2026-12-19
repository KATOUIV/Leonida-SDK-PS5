# Port a legacy Lua or Luau mod

Use [the native directory](directory.md) to check which names have typed source adapters in your profile.

Choose a profile first. The [migration index](../../api/migration.md) and its [JSON form](../../api/migration.json) describe 89 symbolic names and 44 optional framework patterns. The counts below refer to the 89 symbolic names. A workflow fits when the profile lists every suggested step. Verify the actual target and behaviour separately. Game verification is pending.

| Profile | Workflows in profile | Outside profile | Names available to `Native.describe` |
| --- | ---: | ---: | ---: |
| [Motion v1](motion.md) | 35 | 54 | 2 |
| [Canvas v4](canvas-v4.md) | 35 | 54 | 22 |
| [Status v1](status.md) | 49 | 40 | 29 |
| [Controls v1](controls.md) | 49 | 40 | 29 |
| [Analog v1](analog.md) | 50 | 39 | 29 |
| [Canvas v5](canvas-v5.md) | 50 | 39 | 29 |
| [Rider v1](rider.md) | 52 | 37 | 31 |
| [Canvas v6](canvas-v6.md) | 52 | 37 | 31 |
| [Pursuit v1](pursuit.md) | 54 | 35 | 31 |
| [Clock v1](clock.md) | 53 | 36 | 31 |
| [Notices v1](notices.md) | 53 | 36 | 31 |
| [Textures v1](textures.md) | 53 | 36 | 31 |
| [Symbols v1](game-symbols.md) | 53 | 36 | 31 |

Of the 44 framework patterns, 33 have a suggested workflow in Status v1, Controls v1, Analog v1, Canvas v5, Rider v1 and Canvas v6. The scanner recognizes these spellings only with `--framework gta6`. Pursuit v1 includes 35 of the 44 patterns. Its two additional workflows cover clearing a pursuit and limiting future stars in simulation. Restore a previous limit by releasing the lease. Framework patterns are separate from discovery aliases.

Clock v1 covers 34 of the 44 framework patterns. Both `game.clock.add` and the symbolic name `ADD_TO_CLOCK_TIME` point to `World.advance` for manual migration. Neither is a `Native.describe` alias. Convert the intended duration to whole seconds. For example, an hour and 15 minutes becomes `4500`. Request `world.time` and submit once during a tick. See [Hourglass](../../examples/hourglass/main.lua) and the [Clock AI reference](../../llms-clock.txt) for handling conflicts in the local simulator.

Notices v1 inherits the same 39 symbolic workflows, 34 framework patterns and 31 discovery aliases as Clock v1. Its three HUD operations have no symbolic alias. To port a message manually, follow [Beacon](../../examples/beacon/main.lua) and the [Notices reference](../../llms-notices.txt). Use `HUD.notify` for a temporary message or `HUD.prompt` for a persistent hint. After the prompt task succeeds, keep its lease for `HUD.updatePrompt` and release it when the hint is no longer needed. All three operations require `hud.notify` and `graphics.draw` and share the existing drawing budget.

## Start with a read-only report

Run these commands from the SDK root. Replace the last path with a single UTF-8 source file. The tools use Python 3.10+ and never execute mod code.

```sh
python3 tools/sdk.py native GET_ENTITY_SPEED --profile canvas-v4
python3 tools/sdk.py native World.clock --profile canvas-v4
python3 tools/sdk.py native GET_ENTITY_HEALTH --profile status-v1
python3 tools/sdk.py native ADD_TO_CLOCK_TIME --profile clock-v1
python3 tools/sdk.py show HUD.notify --profile notices-v1
python3 tools/sdk.py migrate old.lua --profile canvas-v4
python3 tools/sdk.py migrate init.luau --framework gta6 --profile canvas-v4
```

`native` searches by name fragment, qualified name or typed operation, ignoring case. `migrate` looks for calls with parentheses. It understands an uppercase name alone, a namespace separated by a dot, colon or double colon, and common wrappers such as `natives.GET_ENTITY_SPEED(car)`. The optional framework pass recognizes familiar source spellings such as `game.player.vehicle()`, `ped:heal()` and `ui.window(...)`. Variable names are assumptions. Review the receiver's actual type and ownership yourself.

| Report field | How to use it |
| --- | --- |
| `candidates`, `frameworkCandidates` | Counts of recognized call shapes in the two passes, including unknown names. Zero does not mean compatible. |
| `matches[].lines` | One-based locations of the original calls. Repeated occurrences share one review. |
| `in-profile` | The selected profile contains the proposed workflow. Check the original intent, units and return conventions. |
| `outside-profile`, `missing` | At least one operation is absent. Disable or redesign this feature. Missing workflows contribute no permissions. |
| `steps` | An example path with typed signatures, callback phases, permissions and profile limits. Check error codes with `sdk.py show`. |
| `discovery` | True only for exact names recognized by `Native.describe` in this target. It never grants access. |
| `suggestedPermissions` | Union for the suggested steps only. Remove unused ones. Check the finished package and request consent separately. |
| `unknownLines`, `namespaceMismatchLines`, `frameworkUnknownLines` | Inspect the listed locations manually. No automatic substitution is made. |

## Plan a multi-file port

`port` reads the files you list, in order, and compares each complete suggested workflow with every development profile. It never follows imports. Pass one project at a time. The files are numbered from 1 so the output can refer to a location without copying filenames, paths, local identifiers or source text. Preserve the argument order separately.

```sh
python3 tools/sdk.py port old.lua display.lua --profile canvas-v6
python3 tools/sdk.py port init.luau panel.luau --framework gta6 --profile canvas-v6 --package examples/pulse --context
```

Replace the source paths with your files. In the second command, `examples/pulse` stands in for an existing target package. A target must pass preflight on the chosen profile. Omit `--package` to start planning before writing a manifest. Neither form changes files or grants access.

1. Read `files` first. Check each unknown line and namespace mismatch. With framework scanning, inspect `frameworkReview` and the matching `reviewGuidance` entries. These extra review sites are counted separately from call candidates.
2. Follow `workflows[].sites` back to each original file and line. A repeated call has multiple occurrences. `firstProfile` is the first development profile in catalog order that lists every suggested step. `null` means no current target has the whole workflow.
3. Compare `profileCoverage` before applying target package permissions. `firstProfileCoveringGuides` covers the recognized workflows only. Unknown calls, manual reviews and behavioural differences still require inspection. An empty set of guides yields `null`.
4. Address `missing-operations` and `missing-permissions` separately. `undeclared` lists gaps for otherwise available workflows. Leave the feature out or ask the author to review the design before expanding scope. An incomplete workflow contributes no operations or permissions to the selected set.
5. For `review-semantics`, check behaviour, ownership and timing against the original. With `--context`, the `context` object contains the selected signatures, types, permissions, errors and lifecycle helpers. An empty selection produces `null`. A shared step can still appear when another complete workflow requires it.

For example, consider `GET_ENTITY_HEALTH(ped)` and `GET_ENTITY_SPEED(car)` with Pulse as the target on Canvas v6. Pulse declares `player.read` and `graphics.draw`. The plan selects `Player.vitals`, reports the missing `vehicle.read` permission and omits the entire speed workflow from the AI context. Check whether the original character is the local player before adopting the health read.

Clock v1 and Pursuit v1 extend Canvas v6 independently. Notices v1 follows the Clock branch. A port containing both `ADD_TO_CLOCK_TIME` and `CLEAR_PLAYER_WANTED_LEVEL` has `firstProfileCoveringGuides` set to `null`. Choose one feature for the selected profile or maintain separate variants.

### Framework review

With `--framework gta6` the scanner distinguishes a few literal cases from the general index. The same spelling can produce two workflows in a project.

| Spelling | What to check |
|---|---|
| `m.toggle(nil, ...)` | No bound button. Keep local state, queue UI changes for a tick and restore owned effects on disable. The toggle itself adds no input permission. |
| `local t = m.toggle(...)` followed by `t.onEnable(...)`, `t.onDisable(...)`, `t.isOn()` or `t.set(...)` | Review transition handlers and the state displayed in the interface. Use `bindingLine` to locate the candidate binding. |
| `game.Control.NAME` | Check controller bindings against the actual layout. The report omits the member name. |
| `ped:setInvincible(false)`, `ped:setCanRagdoll(true)`, `game.world.setTimeScale(1)` or `game.world.setTimeScale(1.0)` | Check whether this ends an effect. Only release an existing lease owned by the mod. A release cannot reset another mod's effect. |

These are lexical hints. A simple reassignment clears a remembered toggle binding. The scan does not resolve nested scopes, aliases, parameter shadowing or computed values. Review each location before rewriting. A UI callback can set pending state for a later tick. Gameplay changes belong on that tick.

For a trip to the active waypoint, check `Player.teleportToWaypoint` separately. A script that calculates a custom destination or terrain height requires a separate design. The plan continues to flag a missing general teleport or ground query even when the waypoint task is available.

## Example rewrite

Consider a speed display that obtains a vehicle and calls `GET_ENTITY_SPEED(car)`. Canvas v4 supports the current occupied vehicle. The original source may have selected an unrelated car, in which case this rewrite would change its behaviour. For a dashboard, declare `player.read` and `vehicle.read`. Add `graphics.draw` only if painting a label. Read speed in metres per second and multiply by 3.6 to display kilometres per hour.

```lua
local L = require("@leonida/sdk")
local kmh
L.Events.onTick(function()
    kmh = nil
    local car, vehicleError = L.Player.vehicle()
    if vehicleError or not car then return end
    local speed, speedError = L.Vehicle.speed(car)
    if speedError or speed == nil then return end
    kmh = speed * 3.6
end)
```

See the [complete speedometer](../../examples/speedometer/main.luau) for drawing and cleanup. For a task, inspect its result after completion. For a temporary effect, retain the returned lease and release it when the mod turns the effect off. Do not copy arguments or pass symbolic strings as operations.

## Read health in Status v1

Check which character the old script measures. If it reads the local player, `GET_ENTITY_HEALTH` and `GET_ENTITY_MAX_HEALTH` both lead to `L.Player.vitals()` with `player.read`. Read `health` and `maxHealth` from the same result. Handle the error first, then an absent result. Zero can be a valid health reading. [Pulse](../../examples/pulse/main.luau) displays a gap when the reading is missing.

The profile covers the local character and their currently occupied vehicle. A script that monitors other characters needs a different design. For a held entity reference, `Entity.exists` returns false after the reference expires. A missing driver result means the local player could not be confirmed as the driver. It does not prove that the seat is empty.

## Discovery from a script

In a start or tick callback on Canvas v4, Status v1, Controls v1, Analog v1, Canvas v5, Rider v1, Canvas v6, Pursuit v1, Clock v1 or Notices v1, `L.Native.describe("GET_ENTITY_SPEED")` returns public metadata for `Vehicle.speed`. Its capability is `vehicle.read`. Obtaining the current car also requires `player.read`. `L.Native.aliases("World.clock")` returns three sorted names for one clock record. Use exact uppercase spelling without the namespace. Unknown names yield `nil` and the reverse lookup returns an empty list. Motion v1 keeps only the two animation aliases. Use `L.SDK.supports("Native.describe")` before accessing that module on another profile.

## Limits

Each regular source file can be up to 1 MiB. Use `migrate` for one file and `port` for up to 32 distinct files. Each pass accepts up to 8192 candidate calls across the supplied files. Extra framework review sites have a separate limit of 8192. Symbolic identifiers are limited to 96 ASCII characters. Comments, strings, interpolation bodies, numeric identifiers and dynamic dispatch are outside the search. The scanner does not follow imports, resolve local aliases, evaluate arguments or infer callback order. A local helper with a matching name can be a false positive. The report lists only recognized spellings and line numbers for unknown sites. Keep private source local.

A report is a starting point for a manual port. No mod is rewritten, approved, executed or deployed. Follow [package preflight](inspect.md) and review all source before using the [simulator](simulator.md).
