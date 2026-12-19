# Buttons, UI icons, map sprites and PNG

For original game artwork use [Symbols v1](game-symbols.md). Earlier profiles use the portable vector shapes below.

## Build a controller sheet

From the SDK root, create a Canvas v5 project with one optional module. Switch the language flag to `lua` for Lua 5.4. The template uses these shapes through Textures v1.

```sh
python3 tools/sdk.py init ../Board --id org.example.board --name Board --author Studio --language luau --profile canvas-v5 --template symbols
python3 tools/sdk.py check ../Board --profile canvas-v5
```

The sheet alternates every five seconds. The [fixture](../../fixtures/symbols.json) requests both pages, returns to the first, then withdraws drawing permission. At 1920 × 1080 the pages use 54, 52, 54 and 0 commands. [Preview a reviewed project](simulator.md) with that fixture. To draw your own layout, keep `scripts/symbols.luau` and replace the entry. This example needs only `graphics.draw`.

```lua
local L = require("@leonida/sdk")
local S = require("./scripts/symbols")
local mint = assert((L.Color.hex("#75EDD8")))
local navy = assert((L.Color.hex("#0E182B")))
L.Events.onDraw(function()
    if not L.SDK.has("graphics.draw") then return end
    local ok, reason = S.draw("cross", 220, 160, 44, mint, navy)
    if not ok then return end
    L.Draw.text("Select", {x=260,y=145}, mint, {size=22})
end)
```

`S.draw(name, centerX, centerY, size, ink, inset)` takes a size of 20–192 reference points and two SDK colors. It returns success and a short code. `S.cost(name)` gives the command budget at the default transform. Reserve space for the other scripts sharing the HUD. The [source](../../components/symbols.lua) draws original artwork with paths, shapes and small labels. The complete lists are available as `S.buttons` and `S.icons`.

- **Buttons** · cross, circle, square, triangle, touchpad, dpadLeft, dpadUp, dpadRight, dpadDown, l1, r1, l2, r2, l3, r3.
- **Icons** · check, close, plus, minus, menu, play, pause, next, back, record, pin, clock, person, warning, info.

Drawing a button requires no input access. Read actual presses in tick with `input.read` and check availability before displaying a hint. See [Studio](../../examples/studio/main.luau) for an interactive layout.

## Choose a map sprite

[Map v1](map.md) and its descendants accept the optional `sprite` field alongside `icon`, `label` and `color`. Search the [1,609 stable IDs](../../spec/blips.json) by label, kind or ID. 1,207 entries have labels. The other 402 still have stable IDs. Some dynamic or background symbols depend on the scene. The list supplies no game artwork.

```sh
python3 tools/directory.py blips store gun
python3 tools/directory.py blips blip.0001 --json
```

```lua
local style = {
    icon = "flag", sprite = "blip.0001", label = "Range",
    color = {r=117, g=237, b=216, a=255}, scale = 1
}
```

Pass this style to `L.Blip.place(position, style)`, `L.Blip.track(entity, style)` or `L.Blip.restyle(marker, style)` during tick with `blip.write`. Check the returned task before saving the lease. Omit `sprite` to return to the portable style. Use exactly four ASCII digits from `blip.0001` through `blip.1609`. Preview uses the portable icon and shows the chosen ID. A host needs explicit sprite support. Test appearance in game. A successful request alone cannot establish that the artwork is visible. The 24 per script and 48 shared marker limits still apply.

## Use your own PNG

**Textures v1.** Put your PNGs in the package's `assets/` directory and follow the [texture guide](textures.md). `Draw.image` costs one HUD command. This path accepts at most four PNG files with a combined 4,096 pixels, up to 128 pixels along either edge. [Atlas](../../samples/atlas/main.lua) shows a 64 × 64 RGBA image with one draw call.

**Canvas v2 and later drawing profiles.** Keep the original file outside a source package. Compile a logo into a normal script module. This route uses `graphics.draw` and works best with small flat art. The output draws runs of equal color as rectangles. It includes no file reads or GPU upload.

```sh
python3 tools/png_module.py ../logo.png --out ../Board/scripts/logo.luau --budget 16
```

Import `local logo = require("./scripts/logo")` at the top level and call `local ok, code = logo.draw(120, 80, 96, 96)` inside a draw handler. Coordinates start at the upper left. Set height to `width * logo.height / logo.width` to preserve proportions. Check `logo.commands` and keep room for other UI. Use the same language as the entry. Generate into a new file each time.

The default limit is 60 rectangles, configurable from 1 to 72. Exact mode keeps visible RGBA8 pixels, skips transparent pixels and rejects an empty or over-budget image. Merging does not guarantee a minimum rectangle count. With `--fit` the importer may reduce the grid using alpha-weighted area sampling in linear light. This can lose detail. Review `gridWidth`, `gridHeight`, `commands` and `quality` before use. Local budget checks cannot reserve space in the shared frame.

**Full-resolution desktop preview.** In an unrestricted simulator project use `Texture.load` and `Draw.image` as described in [graphics](runtime-graphics.md). Enable real pixels when rendering a reviewed trace. Without the explicit directory, the renderer uses placeholders.

```sh
python3 tools/render.py trace.json --assets ../MyProject/assets --frame 0 --out preview.svg
```

The renderer decodes static PNG files up to 4 MiB and 2048 × 2048, including interlaced and indexed images. It reduces 16-bit samples to 8 bits and ignores color profiles and orientation. Cropping and tinting affect the display. **The SVG contains the full decoded picture even when cropped.** Share it only if the entire picture can be shared. Full-resolution preview does not imply runtime texture support.
