# Native names and typed Lua modules

Start with `python3 tools/sdk.py native GET_ENTITY_SPEED --profile symbols-v1`. The same lookup accepts `ENTITY.GET_ENTITY_SPEED`, `ENTITY::GET_ENTITY_SPEED()` and `native.2425`. The [offline Studio](../../api/explorer.html) uses Symbols v1 by default. Replace `MyMod` with your folder name. Use the same language as the entry. A native name is a migration aid. The generated arguments follow the SDK signature.

## Work in the offline explorer

Open [Leonida SDK Studio](../../api/explorer.html) from your local SDK folder. No server, account or console is required. For GTA VI 1.0.2.1 in PS5 story mode, choose Symbols v1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. Open the version button and expand **Advanced** to compare feature sets.

- Press `⌘ K` or `Ctrl K` for global search. Press `/` in a directory to filter its entries. Look up a name, parameter, reviewed alias or ID. Stars, recent entry IDs, selected adapters and language preferences can persist in browser storage.
- **Examples** searches 21 local projects by name, operation or permission. Read the source and manifest together. **Blips** supplies names and IDs only.
- If you need native functions in a mod, open **Help → Generate code**. Choose a language and a preset, or select individual functions under **Natives**. Copy the generated block into your script once. The editor detects access from calls in the code. Review it before export.

## Script reader

1. Open **Script reader**. The first example, `Gauge.luau`, shows a speedometer. Select **L.Events.onTick** in **Functions**. Click `speed` in the source to find the lines that mention it. Click a result to jump there.
2. Select **Call graph**. The middle node is the selected function. Possible callers appear on the left and calls on the right. Follow **Vehicle.speed** to the SDK entry. Return via **Script reader**. For a guided start, select **How to use**.
3. Select **Open files**, drag text files onto the reader or use **Paste code** and **Analyze**. It accepts Lua, Luau, Script Reborn pseudocode and plain text. The first import replaces the demo. **Clear** removes the files. Reloading clears both files and any optional index. Studio never runs imported scripts.
4. **Migration** groups detected calls by file. Filter by status or file, jump to a source line or use **Save JSON**. Review the report before sharing it because it includes file and symbol names. An adapter offers a wrapper. A guide requires a manual rewrite. A reference only identifies the entry. Review warnings even when all detected calls have adapters.

**Access.** The suggested list describes capabilities of recognized calls. Review it against the entire mod, including local modules. Declare the required permissions in the manifest and supply the matching grants during export. Reading speed each frame needs no further interaction. A static report neither grants access nor verifies a package.

**Optional index.** For numeric references in a Script Reborn text export, expand the optional section in **How to use** and load your own `nativeinfo.json`. Studio matches a confirmed name and namespace and rescans open files. IDs can vary by build. Unresolved references remain unknown. Ordinary Lua and Luau examples need no index.

**Limits.** Import up to 24 files, 8 MiB each and 16 MiB combined. Each file can have up to 250,000 lines, 12,000 functions, 60,000 SDK or native call sites and 650,000 tokens. The batch limit is 800,000 tokens. Compiled scripts are unsupported. Analysis works on text, one file at a time. References and possible call edges use names. Shadowed variables, dynamic calls, aliases and complex syntax can cause false matches or missing results. Use the SDK checker on the actual project.

**Credits.** James Reborn’s Script Reborn inspired the reader. Its native index supplied the comparison and parameter hints for 5,641 matching names and namespaces. The eight reviewed aliases are search aids only. Candidate types and confidence describe the source data. Of the 51 adapters, 20 have a different count of declared SDK parameters, including optional ones. Even matching counts cannot establish compatibility. Follow the SDK signature.

## Single-file targets

[HUD v1](hud.md) and [Story v1](story.md) accept one entry. Use `--inline` with a new output file outside your package. Review it and paste the whole block near the top of your entry, after any language directives. It defines a local table `N`. Keep a single generated block per entry and select multiple names by repeating `--name`.

```sh
python3 tools/directory.py natives --profile hud-v1 --name GET_ENTITY_SPEED --inline ../MyMod-natives.luau
```

For Lua 5.4 use `../MyMod-natives.lua`. Here is a tick callback for either language. It needs `player.read` to get the vehicle and `vehicle.read` for speed. Add the permissions to the manifest and check the package with the same profile.

```lua
local L = require("@leonida/sdk")
L.Events.onTick(function()
    if not L.SDK.has("player.read") or not L.SDK.has("vehicle.read") then return end
    local vehicle, readError = L.Player.vehicle()
    if readError or not vehicle then return end
    local speed, speedError = N.GET_ENTITY_SPEED(vehicle)
    if speedError or speed == nil then return end
    -- Use speed in metres per second here.
end)
```

Do not nest `L.Player.vehicle()` in the adapter call. Lua expands its second result, even when the error is nil. Generated adapters reject surplus arguments. Capture the handle first.

## Targets with local modules

To generate adapters for a known set of permissions, run `python3 tools/directory.py natives --profile symbols-v1 --module ../Drive/scripts/natives.luau --with-permission player.read --with-permission vehicle.read`. The selection includes baseline adapters and checks every step in each workflow. This filter grants no permissions. Use `--name` separately to request individual adapters.

Search the [offline directory](../../spec/native-directory.json) by name, namespace or logical ID. It contains 6,829 entries in 58 namespaces. Four names are withheld because their spelling is ambiguous. For 5,641 entries `confirmed` means two sources agree on the spelling and namespace. This field says nothing about callability or parameter types. IDs only identify rows.

```sh
python3 tools/directory.py natives GET_ENTITY_SPEED --profile notices-v1 --json
python3 tools/directory.py natives --adapters --profile notices-v1
python3 tools/directory.py natives --name GET_CLOCK_HOURS --name GET_CLOCK_MINUTES --profile notices-v1 --module ../Clock/scripts/natives.luau
```

Use a new module path. For a Lua project use `natives.lua`. Existing files are preserved. Generation prints the SDK signatures, phases, grants and notes. Request only the names used in your code. Add the listed permissions and any needed for getting handles to the manifest. Review the module and check the package against the same profile. The example uses `world.read`.

```lua
local L = require("@leonida/sdk")
local N = require("./scripts/natives")
local hour, minute
L.Events.onTick(function()
    hour, minute = nil, nil
    if not L.SDK.has("world.read") then return end
    local h, err = N.GET_CLOCK_HOURS()
    if err or h == nil then return end
    local m, problem = N.GET_CLOCK_MINUTES()
    if problem or m == nil then return end
    hour, minute = h, m
end)
```

## Check permissions and results

The JSON field `permissions` covers the operation itself. `workflowPermissions` includes the suggested steps in `needs` to get its arguments. For example, `GET_DRIVER_OF_VEHICLE` takes the current vehicle and returns the local character only when confirmed as the driver. This workflow needs `player.read` and `vehicle.read`. A missing driver does not prove that the seat is empty. `GET_ENTITY_TYPE` returns the family name. `_GET_ACTIVE_WAYPOINT_COORDS` returns nil if there is no waypoint. In story mode use the x and y coordinates. The zero altitude is a placeholder.

## Input, drawing and gameplay

These functions use SDK values and controller routing. Use the generated signature even if you recognize the name from a different host.

| Generated call | When to use it | What to check |
| --- | --- | --- |
| `N.IS_CONTROL_JUST_RELEASED("cross")` | Once when Cross goes up | Tick only. Input loss never counts as a release. |
| `N.IS_CONTROL_RELEASED("cross")` | Every tick while Cross is up | False while disconnected, while another mod owns input or while the button is down on reconnect. |
| `N.SET_SCRIPT_GFX_DRAW_ORDER(12)` | Before drawing the next HUD element | An integer from −128 to 127 sets a local layer. Check the second return for errors. Lower layers draw first. |
| `N._BLIP_SET_STYLE(marker, style)` | Change an existing map marker | Use a full `BlipStyle` and wait for its task. This replaces the previous style. |
| `N.IS_PED_IN_VEHICLE(ped, car)` | Compare current player and vehicle references | Obtain both handles in the same snapshot. A stale car produces an error. Supports the local player only. |
| `N.IS_PLAYER_WANTED_LEVEL_GREATER(2)` | Test for three or more stars | Use an integer threshold from 0 to 6. A missing reading returns nil, distinct from false. |
| `N._VECTOR_DISTANCE(a, b)` | Find distance in 3D | Both inputs are `Vec3` values in the same units. |
| `N._VECTOR_DOT(a, b)` | Compare vector directions and magnitudes | The scalar result includes both lengths. |
| `N._VECTOR_NORMALIZE(v)` | Get a unit direction | A zero vector returns `INVALID_ARGUMENT`. |

For a menu that should act once per release, generate the edge adapter. A continuous up state would repeat the action each tick. To use the direct SDK, the equivalent calls are `L.Input.released("cross")` for the edge and `L.Input.released("cross", true)` for the continuous state.

Look at `workflowPermissions` for the entire sequence. For example, comparing occupancy uses `ped.read`, `vehicle.read` and `entity.read`. Obtaining the handles also needs `player.read`. The three vector helpers require no permissions. The layer setter needs `graphics.draw` and runs only during draw. Layers affect SDK drawing within the callback, with no control over the global game HUD.

## Marker ownership

Regenerate older modules containing `DOES_BLIP_EXIST` or `REMOVE_BLIP` and export again with the same SDK. Both wrappers now check that the lease came from `Blip`. Passing a valid protection or input lease returns `nil, INVALID_ARGUMENT` and leaves it active. If you call the SDK directly, use `L.Lease.active(marker, "Blip")` or `L.Lease.release(marker, "Blip")` for the same check. Calling `L.Lease.release(lease)` without a module still accepts any lease you own.

**Use each generated signature exactly.** Adapters use the local story character, SDK references, leases, tasks and error returns. Original game call conventions do not apply. For example, `GET_ENTITY_SPEED` takes a `VehicleRef`. `IS_ENTITY_PLAYING_ANIM` checks for an observed animation on the specified layer. `SET_PLAYER_INVINCIBLE()` requests a lease. Release it to restore the previous state. Extra arguments, including an explicit trailing nil, return `INVALID_ARGUMENT`. Passing false cannot disable an existing lease. Capture the first return of another SDK call in a local variable before passing it on, since Lua expands multiple returns in the last argument position. Regenerate modules written by older SDK builds to get these checks.

| Status | Meaning |
| --- | --- |
| `adapter` | Source generator can produce a function using existing SDK operations in the selected profile. |
| `guide` | Read the [migration note](../../api/migration.md). No function is generated for this target. |
| `reference` | Name or logical ID only. No declared SDK mapping. |

Symbols v1, Textures v1 and Notices v1 each offer 51 source adapters within 89 migration guides. The 31 names reported by `Native.describe` and `Native.aliases` are a separate discovery list. The launcher must still support the underlying operations and grant permissions. Pursuit v1 is an offline profile. A generated module cannot expand host access. Health assignment and ragdoll enablement remain guide-only because healing or suppressing ragdoll can have the opposite effect.
