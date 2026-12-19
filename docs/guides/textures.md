# Textures v1

The experimental [profile](../../spec/textures-v1.json) extends [Notices v1](notices.md) with four operations for PNG images. It has 117 operations and 19 permissions. The [authoring reference](../../llms-textures.txt) lists the signatures. This guide covers offline development. Live support remains unverified.

For a complete package, inspect [Atlas](../../samples/atlas/main.lua) with `python3 tools/sdk.py inspect samples/atlas --profile textures-v1`. Its 64 × 64 dial uses the entire source-pixel allowance. The [fixture](../../fixtures/atlas.json) exercises its controls.

## Prepare a package

Start with a Lua or Luau package. Place an image you own at `badge/assets/icons/badge.png` and declare `"permissions": ["graphics.assets", "graphics.draw"]` in `badge/manifest.json`. Use the exact path `assets/icons/badge.png` in code. The PNG files themselves go under `assets/`, with no file list in the manifest.

- Every package containing a PNG needs `graphics.assets`, even when no code loads the file. The permission covers loading, measuring and releasing. Drawing requires `graphics.draw`.
- Include zero to four static `.png` files, each up to 4 MiB and 128 pixels per axis. The sum of width × height across all files must fit 4,096 pixels. Four 32 × 32 icons or one 128 × 32 banner use the full allowance. Duplicate files count separately.
- The decoder expands palettes, grayscale, transparency and RGB samples to straight RGBA8 in row order from top to bottom. Adam7 and 16-bit input are supported. It ignores gamma, color profiles and orientation metadata. It rejects animated PNGs. There is no automatic resizing or palette reduction.
- Decoded data costs four bytes per pixel, at most 16,384 bytes. A bundle using hexadecimal encoding needs two characters per RGBA byte, up to 32,768 characters plus metadata. The complete bundle including runtime and code still has a 1 MiB limit. Check the actual bundle with `sdk.py inspect badge --profile textures-v1 --bundle FILE.lua`. A source ZIP measures something different.

Earlier profiles reject the assets directory. For a small symbol made of plain Canvas rectangles, see [Symbols and PNG](symbols.md).

## Load once and reuse

The following Lua entry requests one image at start and collects the task result on a later tick. The size comes from the source image in pixels. The destination uses Canvas points.

```lua
local L = require("@leonida/sdk")
local pending, image, size

L.Events.onStart(function()
    if not L.SDK.supports("Texture.load") or not L.SDK.has("graphics.assets") then return end
    local problem
    pending, problem = L.Texture.load("assets/icons/badge.png")
    if problem then L.Debug.warn(problem.code) end
end)

L.Events.onTick(function()
    if not pending or L.Task.status(pending) == "pending" then return end
    local problem
    image, problem = L.Task.result(pending)
    pending = nil
    if problem then L.Debug.warn(problem.code) end
    if image then size = L.Texture.size(image) end
end)

L.Events.onDraw(function()
    if image and size and L.SDK.has("graphics.assets") and L.SDK.has("graphics.draw") then
        L.Draw.image(image, {x=96, y=72, width=2*size.width, height=2*size.height})
    end
end)

L.Events.onStop(function()
    if image then L.Texture.release(image) end
end)
```

Load in start or tick. Each live handle counts toward the four-texture and 16,384-byte limits. Reuse a handle across draws and release it in start, tick or stop when done. A released handle can fail with `STALE_HANDLE`. Handle a missing file or a denied request without retrying every frame.

Each image costs one of the 72 shared HUD commands. Draw the whole image. Omit the source rectangle or supply its exact pixel extent. White tint accepts any alpha from 0 to 255. Translation, scaling and opacity work. Use positive destination dimensions up to 3840 × 2160 points after scaling. Rotation, colored tint and cropping return `UNSUPPORTED`. An explicit clip that cuts into an image omits the entire image and still costs a command.

Across all scripts, one frame can display up to four distinct images and 4,096 source pixels. The identity combines the script, decoded content and dimensions. Repeated draws of the same image within one script share this texture cost. Every draw still consumes its own command.

## Check and preview

Run static checks before executing any code.

```sh
python3 tools/sdk.py check badge --profile textures-v1
python3 tools/sdk.py inspect badge --profile textures-v1
```

Save this fixture outside the package as `badge-steps.json`.

```json
{"steps":[
  {"op":"start"},
  {"op":"tick","time":0},
  {"op":"tick","time":16},
  {"op":"draw","time":16,"width":1920,"height":1080},
  {"op":"stop"}
]}
```

Review the entry, all local modules, the runtime and the fixture yourself. Only then run the [simulator](simulator.md) with a trusted interpreter. It runs with your account privileges and has no sandbox.

```sh
python3 tools/simulate.py badge --profile textures-v1 --trusted --interpreter lua5.4 --fixture badge-steps.json --out badge.json
python3 tools/render.py badge.json --frame 0 --assets badge/assets --out badge.svg
```

Simulation exports dimensions and the SHA-256 digest of each decoded image. Keep the matching PNGs for rendering. Without `--assets` the standalone SVG uses placeholders. [Composition](compose.md) checks texture budgets from the inventory. [Sessions](session.md) also render the reviewed pixels directly. Bounds include transparent pixels.
