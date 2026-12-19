# Symbols v1

[Symbols v1](../../spec/symbols-v1.json) is the default export profile for public beta 0.1.0. It targets GTA VI 1.0.2.1 in PS5 story mode with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The experimental profile extends [Textures v1](textures.md) with `Draw.button` and `Draw.blip`. It declares 119 operations and 19 permissions. See the [authoring reference](../../llms-symbols.txt) for the full list.

The game host supplies artwork for supported symbols. The desktop preview draws original vector button icons and labels map symbols by ID. The SDK distributes no game images. The preview cannot confirm the exact artwork or its availability in a running game.

## Draw two symbols

Create a package from the SDK root.

```sh
python3 tools/sdk.py init ../Legend --id org.example.legend --name Legend --author Studio --language lua --profile symbols-v1
```

Set `"permissions": ["graphics.draw"]` in its manifest. Replace `main.lua` with the following entry. The first symbol shows the Cross button. The second shows a taxi icon. The code only draws a legend. It reads no input and creates no map marker.

```lua
local L = require("@leonida/sdk")
if not L.SDK.supports("Draw.button") or not L.SDK.supports("Draw.blip") then return end

L.Events.onDraw(function()
    if not L.SDK.has("graphics.draw") then return end
    local _, problem = L.Draw.button("cross", {x=120, y=100}, 40)
    if problem then return end
    L.Draw.blip("blip.1160", {x=176, y=100}, 40)
end)
```

Both operations accept a center point and a square size in [Canvas coordinates](canvas.md). A 40-point symbol at (120, 100) spans x = 100 to 140 and y = 80 to 120. Keep the size between 8 and 256 points inclusive, both before and after scaling. Draw with an unrotated transform. Restore the previous transform with `Draw.pop()` after drawing rotated shapes.

Each call uses one HUD command and four geometry points. The frame still has a shared limit of 72 commands. If a clip or the viewport cuts through a symbol, the whole symbol is omitted and its command is charged. Neither operation needs a PNG, an image handle or the `graphics.assets` permission.

## Start with the full gallery

Use `python3 tools/sdk.py init ../Pad --id org.example.pad --name Pad --author Studio --language luau --template symbols --profile symbols-v1` for the [15 buttons and 10 icons](../../samples/legend/main.luau). With `--language lua` the template generates Lua 5.4. The gallery uses 54 commands. [Atlas Game](../../samples/atlas-game/main.lua) combines real button prompts, a PNG dial and a marker 10 metres west and 12 metres north of your position. Hold R1 with Left or Right to select a sprite, Up or Down to jump by 100, Cross to place or update it and Circle to remove it. The game also receives those buttons. Draw.blip only draws the preview. Blip.place creates the map marker.

## Choose a name

Use an exact `PadButton` value for `Draw.button`. The available names are `cross`, `circle`, `square`, `triangle`, `dpadUp`, `dpadRight`, `dpadDown`, `dpadLeft`, `l1`, `r1`, `l2`, `r2`, `l3`, `r3` and `touchpad`.

Use a four-digit ID from `blip.0001` through `blip.1609` for `Draw.blip`. Look up `kind` in the [directory](../../spec/blips.json). Only the 1,555 entries marked `static` are eligible. You can search by label and kind.

```sh
python3 tools/directory.py blips taxi static --profile symbols-v1
python3 tools/sdk.py check ../Legend --profile symbols-v1
python3 tools/sdk.py inspect ../Legend --profile symbols-v1
```

An invalid button, malformed ID, out-of-range ID or invalid size returns `INVALID_ARGUMENT`. Dynamic and unknown entries, such as `blip.0110` and `blip.0006`, return `UNSUPPORTED`. Rotation also returns `UNSUPPORTED`. A full drawing budget returns `LIMIT`. Skip the failed draw. The [portable symbols module](symbols.md) remains available on older Canvas v5 descendants.

## Inspect the desktop preview

First review the package, its dependencies, the SDK runtime and the [fixture](../../fixtures/symbols.json). Only run reviewed code with a trusted interpreter. The [simulator](simulator.md) has no sandbox and runs with your account privileges.

```sh
python3 tools/simulate.py ../Legend --profile symbols-v1 --trusted --interpreter lua5.4 --fixture fixtures/symbols.json --out legend.json
python3 tools/render.py legend.json --frame 0 --out legend.svg
```

Expect two commands in each of the first three frames. The last frame has no commands because the fixture revokes drawing permission.
