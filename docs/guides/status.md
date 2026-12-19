# Status v1

Use the [experimental status-v1 profile](../../spec/status-v1.json) for a local health display, a wanted meter or a dashboard that needs to know who is driving. It adds 11 reads to [Canvas v4](canvas-v4.md) for a total of 99 operations. It keeps the same limits, including 16 MiB per script and 72 shared drawing commands. Live verification is pending.

## Read the current tick

Declare only the permissions you use. Each read works during tick and draw. Check the second return value for a structured error. Readings are copies. A tick replaces the previous sample, so clear old values when the new sample is missing.

| Permission | Operations | Result |
| --- | --- | --- |
| `player.read` | `Player.vitals()` | Health, maximum health and `alive` for the local character. |
| `player.read` | `Player.pursuit()` | Current wanted level and the current maximum. |
| `ped.read` | `Ped.vitals(ped)`, `Ped.vehicle(ped)`, `Ped.entity(ped)` | Local character health, currently occupied vehicle or common reference. Get the character with `Player.ped()` first. |
| `vehicle.read` | `Vehicle.driver(car)` | Local character when confirmed as the driver. Nil for a passenger or unconfirmed driver. |
| `entity.read` | `Entity.exists(ref)`, `Entity.same(a,b)`, `Entity.kind(ref)` | Test the lifetime, compare two live references or read `ped` or `vehicle`. |
| `entity.read` | `Entity.asPed(ref)`, `Entity.asVehicle(ref)` | Recover the typed reference. A different family returns nil without error. |

Health is a whole number between zero and a positive `maxHealth`. Zero means `alive = false`. Each of `level` and `maximum` is a whole number from zero to six. A change to the cap can leave the current level above it. Keep both values. Missing or invalid pairs produce nil independently. `Ped.vitals` returns `NOT_READY` for a missing reading on a current character. Armour, maximum armour, active pursuit and searching are unobserved, so `armour`, `maxArmour`, `active` and `searching` are absent.

```lua
local L = require("@leonida/sdk")
local hp, stars
L.Events.onTick(function()
    hp, stars = nil, nil
    if not L.SDK.has("player.read") then return end
    local v, healthError = L.Player.vitals()
    local q, wantedError = L.Player.pursuit()
    if v and not healthError then hp = v.health end
    if q and not wantedError then stars = q.level end
end)
```

## Keep references local

Use `Ped.entity` or `Vehicle.entity` to obtain a common reference. A different local character or suspension expires both references. Leaving a vehicle expires its reference. Fetch the new seat with `Player.vehicle()`. A confirmed [tracking marker](map.md) has its own lifetime.

`Entity.exists` returns false for an expired common reference issued to this instance. A fabricated table, a reference of the wrong type or a reference from another instance gives `STALE_HANDLE`. Check errors even for existence tests. Revoked permissions yield `DENIED`. Save only ordinary data in storage.

## Try Pulse

[Pulse](../../examples/pulse/main.luau) needs only `player.read` and `graphics.draw`. It highlights health lost over consecutive readings for 1.2 seconds. It shows `--` when a reading is missing and hides the panel when the character disappears or access is revoked. The [12-frame fixture](../../fixtures/pulse.json) supplies both pairs on each tick where they are known. Supply `player: false` in a snapshot to clear the local character.

```sh
python3 tools/sdk.py check examples/pulse --profile status-v1
python3 tools/sdk.py native GET_ENTITY_HEALTH --profile status-v1
```

Read the [simulator trust rules](simulator.md) and review all source before running the following commands with a trusted Luau interpreter.

```sh
python3 tools/simulate.py examples/pulse --profile status-v1 --trusted --interpreter luau --fixture fixtures/pulse.json --out pulse.json
python3 tools/render.py pulse.json --frame 1 --out pulse.svg
```

Frame 1 shows 84 of 120 health, a loss of 36 and three of six wanted segments. The two final frames independently omit each pair. The [migration guide](migration.md) covers the 29 symbolic names available to `Native.describe`. They only provide metadata.
