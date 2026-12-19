# Rider v1

The experimental [Rider v1 profile](../../spec/rider-v1.json) extends [Canvas v5](canvas-v5.md) with three local observations. It has 108 operations and the same 17 permissions. The [authoring reference](../../llms-rider.txt) includes the complete allowed surface. Live verification is pending.

## Read the local occupant

| Read | Grant | Meaning |
|---|---|---|
| `Player.seat()` | `player.read` | Confirmed local seat index or `nil`. |
| `Ped.seat(ped)` | `ped.read` | Confirmed seat for the current local character. |
| `Ped.isRagdoll(ped)` | `ped.read` | Whether physics controls this character. An unavailable observation returns `nil` and `NOT_READY`. |

Read during tick or draw. Obtain the current character using `Player.ped()` with `player.read`. Reacquire references after a character change, suspension or reload. An expired character yields `STALE_HANDLE`. Check the second return value before using any result.

Seat **0** means driver. Seats 1 through 15 are logical passenger indices. These numbers say nothing about the side of the vehicle or how many seats it has. A confirmed vehicle and a missing seat mean the position is unknown, for example during a transition. Use `Player.vehicle()` to distinguish that case from being on foot. A missing seat never establishes driving authority. A seat is a point-in-time observation. Actions must recheck ownership independently.

```lua
local L = require("@leonida/sdk")
if L.SDK.supports("Ped.isRagdoll") and L.SDK.supports("Player.seat") then
    L.Events.onTick(function()
        if not L.SDK.has("player.read") or not L.SDK.has("ped.read") then return end
        local ped, err = L.Player.ped()
        if err or not ped then return end
        local seat, seatError = L.Player.seat()
        local falling, stateError = L.Ped.isRagdoll(ped)
        if seatError or stateError then return end
        if seat == 0 and falling == false then
            -- Update the mod's own driver display here.
        end
    end)
end
```

For migration, `Native.describe("GET_SEAT_PED_IS_USING")` points to `Ped.seat` and `Native.describe("IS_PED_RAGDOLL")` points to `Ped.isRagdoll`. Both are hints for typed calls. Always use SDK seat numbering. The profile does not expose a passenger list, other characters, or commands to change seats or trigger a fall.

## Verify the example

Start with `python3 tools/sdk.py inspect examples/rider --profile rider-v1`. Read the [simulator trust rules](simulator.md), [Rider source](../../examples/rider/main.lua) and dependencies before running with a trusted interpreter. The simulator has no sandbox.

```sh
python3 tools/simulate.py examples/rider --profile rider-v1 --trusted --interpreter lua5.4 --fixture fixtures/rider.json --out rider.json
python3 tools/render.py rider.json --frame 3 --out rider.svg
```

In each [fixture](../../fixtures/rider.json) tick, supply `snapshot.player.seat` as an integer from 0 to 15 and `snapshot.player.ragdoll` as a boolean when known. Omission clears that reading. A missing ragdoll flag displays two dashes. An explicit `false` displays OFF. The unrestricted simulator’s timed `ragdollMs` effect is separate from this observed flag.

Frame 1 shows the driver, frame 2 an unconfirmed seat, frame 3 passenger 1 and frame 4 passenger 2 without a physics reading. Frames 5 and 6 show a fall and recovery. Frame 7 changes character. Frames 8, 10 and 11 are blank during suspension, grant loss and character absence. The card costs 13–16 commands when visible. See the [runtime checks](../../tests/runtime/rider.lua) for reference expiry, unknown data and grants.
