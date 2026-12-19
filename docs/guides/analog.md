# Analog v1

The experimental [Analog v1 profile](../../spec/analog-v1.json) adds two reads to [Controls v1](controls.md). The profile has 103 operations and the same 17 permissions. The [authoring context](../../llms-analog.txt) contains the supported signatures. Live verification is pending.

Use `input.read` in a tick callback. Add `graphics.draw` only if the mod draws a panel. Passive displays such as [Vector](../../examples/vector/main.luau) can observe the current sample without taking focus. Keep the saved reading private to the mod.

```lua
local L = require("@leonida/sdk")
local sample
L.Events.onTick(function()
    sample = nil
    if not L.SDK.has("input.read") or not L.SDK.supports("Input.stick")
        or not L.SDK.supports("Input.trigger") or not L.Input.available() then return end
    local aim, err = L.Input.stick("right", 0.15)
    if err then return end
    local amount, triggerErr = L.Input.trigger("r2")
    if triggerErr then return end
    sample = {aim = aim, amount = amount}
end)
```

[Canvas v5](canvas-v5.md) retains these inputs and adds diagonal paths, arcs and convex polygons.

## Read a stick

`Input.stick("left")` and `Input.stick("right")` return a fresh vector. Positive X points right and positive Y points down. The length is at most 1, including on diagonals. The optional dead zone defaults to 0.15 and accepts finite numbers from 0 to 0.95 inclusive. A reading inside the circle or on its edge becomes zero. Outside the circle the direction is preserved and the remaining travel is scaled to the full range. With a dead zone of 0.10 a horizontal input of 0.55 returns 0.50.

For a cursor, multiply each component by speed and elapsed seconds, then clamp the position to the safe area. Limit elapsed time after suspension. A radial menu can use vector direction and wait for the stick to return near the centre before selecting another item.

## Read a trigger

`Input.trigger("l2")` and `Input.trigger("r2")` measure travel from 0 to 1. Read each tick even when no button changed. On this profile the digital press starts at 0.55 or above. A pressed trigger releases at 0.45 or below. This gap prevents flicker near halfway. Earlier profiles retain digital buttons. In a simulator fixture without a travel value, the matching digital button supplies 0 or 1.

When input is unavailable or routed to another SDK mod, readings return zero. Check `Input.available()` to distinguish this from a centred controller. After routing resumes, current travel can be visible immediately. A trigger already held does not generate a fresh press until released and pressed again. Clear any pending selection on interruption. Request [focus](controls.md) only during active interaction. The game still receives controls.

## Verify with Vector

Run static checks first. Review the example, runtime and interpreter before executing the [simulator](simulator.md).

```sh
python3 tools/sdk.py inspect examples/vector --profile analog-v1
python3 tools/sdk.py check examples/vector --profile analog-v1
python3 tools/simulate.py examples/vector --profile analog-v1 --trusted --interpreter luau --fixture fixtures/vector.json --out vector.json
python3 tools/render.py vector.json --frame 2 --out vector.svg
```

The [fixture](../../fixtures/vector.json) supplies `snapshot.input.left` and `right` as objects with `x` and `y` and `l2` and `r2` as numbers. No button presses are needed. In frame 2 the left marker moves down and left, the right marker moves up and right, and the meters show 35% and 80%. Frame 4 loses input and frame 6 is suspended. Both frames should be empty. The panel uses at most 25 of the shared 72 drawing commands.

The [runtime tests](../../tests/runtime/analog.lua) also cover invalid sides, non-finite and out-of-range dead zones, calls outside ticks, revoked access, focus loss and trigger thresholds.
