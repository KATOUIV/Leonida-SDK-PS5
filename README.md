<p align="center">
  <img src="docs/assets/leonida-sdk.png" width="144" height="144" alt="Leonida SDK logo">
</p>

<h1 align="center">Leonida SDK</h1>

<p align="center">
  <strong>Public Beta · 0.1.0</strong><br>
  A Lua and Luau toolkit for building GTA VI story mode mods on PS5.<br>
  Create your own menus, HUDs and gameplay scripts. Load them in game with <strong>Leonida Menu</strong>.
</p>

<p align="center">
  <a href="CHANGELOG.md"><img src="docs/assets/badges/sdk.svg" alt="SDK 0.1.0"></a>
  <a href="#compatibility"><img src="docs/assets/badges/game.svg" alt="GTA VI 1.0.2.1"></a>
  <a href="#compatibility"><img src="docs/assets/badges/menu.svg" alt="Leonida Menu v0.7.1"></a>
  <a href="#compatibility"><img src="docs/assets/badges/platform.svg" alt="PS5 story mode"></a>
  <a href="docs/guides/editors.md"><img src="docs/assets/badges/lua.svg" alt="Lua 5.4"></a>
  <a href="docs/guides/editors.md"><img src="docs/assets/badges/luau.svg" alt="Typed Luau"></a>
</p>

<p align="center">
  <a href="#quick-start"><strong>Quick start</strong></a> &nbsp;·&nbsp;
  <a href="#base-menu">Base Menu</a> &nbsp;·&nbsp;
  <a href="api/explorer.html">SDK Studio</a> &nbsp;·&nbsp;
  <a href="api/README.md">API reference</a> &nbsp;·&nbsp;
  <a href="examples/README.md">Examples</a> &nbsp;·&nbsp;
  <a href="HANDBOOK.md">Handbook</a> &nbsp;·&nbsp;
  <a href="ai/AUTHORING.md">AI guide</a> &nbsp;·&nbsp;
  <a href="docs/guides/start.md">First mod</a>
</p>

## Compatibility

Leonida SDK runs on your computer. It gives you a typed API, a simulator and an exporter for turning a Lua or Luau project into a plugin. **Leonida Menu** runs on the PS5 and loads the exported plugin through its built-in Lua4u loader.

| Component | Target |
| --- | --- |
| Game | **GTA VI 1.0.2.1** on PS5, story mode |
| In-game loader | **Leonida Menu v0.7.1** with **Lua4u v13** and the **Symbols v1** profile |
| Desktop tools | A current browser for Studio. Python 3.10+ for optional developer tools |

Install Leonida Menu separately. On PS5, open **Plugin Loader Menu → Lua/Luau Plugins Menu** to select a plugin. Other game builds and loader versions have not been verified.

## Install a shared mod

Download [**install.html**](https://github.com/xS3Cx/Leonida-SDK-PS5/raw/refs/heads/main/api/install.html) from this repository and open it locally in your browser. This single file works offline. You can also use [api/install.html](api/install.html) in the SDK folder.

1. Choose the exported `.lua` or `.luau` file the author shared. You can skip Studio, Python and compilation.
2. Read the script, check the actions you trust and select **Download PS5 ZIP**.
3. Unzip it. Stop any previous copy, then copy both files to `/data/leonida/plugins/lua4u/` on PS5. In **Lua/Luau Plugins Menu**, choose **Refresh list**, select the mod and choose **Start script**.

The installer preserves the script bytes and prepares your own `.grant` file for Leonida Menu v0.7.1. Use the official installer. The mod author supplies only the script. [More about sharing](docs/guides/start.md#share-a-mod).

## Quick start

Choose **Code → Download ZIP** on GitHub and extract the folder. Open [**api/explorer.html**](api/explorer.html) in a browser from that folder. Studio works offline and needs no installation.

1. Choose **Create a mod**. Fill in the name, author, version and description, or choose **Skip** to try the defaults.
2. Keep **Hello HUD** and edit the greeting in the code. **With AI** prepares a request for your own coding tool.
3. Use **Save project** to keep an editable source ZIP. Open it later with **Open project**.
4. Use **Export for PS5** for the game files. Review the actions and follow the [installation steps](docs/guides/start.md#put-the-greeting-on-screen).

Studio supports a single Lua or Luau file with the built-in SDK. It checks recognized calls without running your script. For projects with multiple files or custom assets, see [advanced tools](docs/guides/export.md).

## Base Menu

<p align="center">
  <img src="docs/assets/base-menu.png" width="428" alt="Red Base Menu with a highlighted row, submenu arrows, adjustable opacity and button icons">
  <br><sub>SDK simulator preview. The game supplies its own controller icons.</sub>
</p>

Choose **Create a mod → Start with → Base Menu** in Studio. Keep **Luau** selected, name your mod and choose **Create mod**. The [single script](examples/base-menu/main.luau) draws and controls the entire panel. It uses no external images or saved settings.

| Control | Action |
| --- | --- |
| Hold L1 and press R3 with R1 released | Open Base Menu |
| D-pad up or down | Move one row, or hold to scroll through all 11 |
| D-pad left or right | Change a value, switch a toggle or cycle colors |
| Cross | Select an item or open a submenu |
| Circle | Go back or close the menu |

**Make it yours.** Try **Header style** for the gradient and title size, or **Layout → Menu scale** to change the size from 65% to 120%. The default is 80%. Use **Layout** to move the panel. Pick a color, change opacity, adjust scroll speed and hide the button guide. Sound changes take effect the next time you open the menu. **Reset defaults** restores the starting values. The panel closes after a minute of inactivity.

For your own mod, edit the title, link and `themes` at the top of the file. Add rows in `pages` and handle their keys in `change` and `caption`. The [controller test](fixtures/base-menu.json) covers the menu across 37 frames, including a held button and mid-scroll positions.

The [menu controls extension](docs/guides/controls.md#menu-controls) allows a visible panel to reserve the D-pad, Cross and Circle and play four navigation sounds. Earlier Lua4u v13 builds ignore these options. On those builds the same buttons can also trigger actions in the game. The preview uses simulator artwork. We checked the revised panel, submenus and button icons on a PS5 Slim in story mode. Timing and text adjustments have separate local tests.

## Your first HUD

Draw a Cross button next to a taxi icon. The host supplies the artwork. You choose the position, size and layout. This [Symbols v1](docs/guides/game-symbols.md) example needs only `graphics.draw`.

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

The draw callback runs each frame. It draws two symbols without reading input or placing a marker on the map. The desktop preview draws vector button icons and shows blip IDs in place of game artwork.

Ready to build your own? [Create a Lua or Luau project](docs/guides/create.md), then [configure your editor](docs/guides/editors.md) for the same profile.

## Explore the SDK

| Build | Start with | Learn |
| --- | --- | --- |
| A custom dashboard | [Gauge](examples/gauge/main.luau) | [Arcs, paths and custom shapes](docs/guides/canvas-v5.md) |
| A controller menu | [Base Menu](examples/base-menu/main.luau) | [Input focus and cleanup](docs/guides/controls.md) |
| A map overlay | [Atlas Game](samples/atlas-game/main.lua) | [Button glyphs and blip IDs](docs/guides/game-symbols.md) |
| A textured panel | [Atlas](samples/atlas/main.lua) | [Load, draw and release PNGs](docs/guides/textures.md) |
| A persistent counter | [Trip counter](examples/settings/main.lua) | [Settings and reloads](docs/design/packages.md) |

### Leonida SDK Studio

Open [**Studio**](api/explorer.html) from your local SDK folder. Everything runs offline in your browser. Choose **Create a mod** for a guided HUD project and a prompt you can copy into your own AI tool. **Find a function** searches the reference. **Read a script** opens the [script reader](docs/guides/directory.md#script-reader) with a speedometer example. Select **L.Events.onTick** and open **Call graph**. Follow **Vehicle.speed** to see its arguments and return value.

| I want to… | Start here |
| --- | --- |
| Understand a script | **Open files** or **Paste code**. Click a name in **Source** to find its uses. Studio reads text without running it. |
| Check a collection of mods | Drop up to 24 scripts into **Script reader**. **Migration** lists recognized calls, links to the source lines and saves a JSON report. |
| Look up a native or SDK operation | Press `⌘ K` or `Ctrl K`. Search by name, ID, parameter or reviewed alias. Star an entry to save it in **Library**. |
| Learn from a mod | Browse [21 examples](examples/README.md) and open their source files. |
| Generate Lua or Luau wrappers | Open **Help → Generate code** to copy the functions you choose into your script. This step is optional. |

### Which settings do I need?

Leave **Leonida Menu v0.7.1** selected for the setup above. A profile describes which features the loader supports. To compare older versions, open the menu version and expand **Advanced**.

A mod lists what it needs in `manifest.json`. The speedometer reads your vehicle and speed, then draws on the HUD. Studio detects `player.read`, `vehicle.read` and `graphics.draw` from these calls and asks you to review them during export. There is no prompt for each speed reading.

**Symbols v1** exposes 119 operations and 51 typed native adapters. The [directory](docs/guides/directory.md) lists 6,829 native IDs and 1,609 blip IDs. It distinguishes callable adapters from migration guides and reference entries.

The desktop simulator registers 221 proposed operations across 33 modules. [Compare profiles](api/compatibility.md) before relying on an operation in game. The API is experimental and may change.

- [Port an existing script](docs/guides/migration.md) and check which calls need a rewrite.
- [Preview frames](docs/guides/runtime-graphics.md) and [test shortcuts across mods](docs/guides/session.md).
- [Prepare AI context](ai/AUTHORING.md) scoped to the permissions of your project.

> **Local execution**  
> The [simulator](docs/guides/simulator.md) runs with your desktop account privileges. Review every source file, dependency and runtime before using `--trusted`. Use static inspection for unfamiliar projects.

## Sharing your mod

The [Leonida SDK Community License](LICENSE.md) allows anyone to build and share **free, noncommercial mods**. Keep SDK notices intact. Include the license or its generated notice when sharing SDK code as part of a mod. Use **Share mod → Download mod** to share a ready-to-install script. **Save project** shares an editable source ZIP. Each player creates their own approval. Keep `.grant` files private.

**No paid mods or SDK redistribution.** This includes subscriptions, paid early access and paywalled features. Link to the official repository instead of posting SDK copies. GitHub’s viewing and forking rights still apply. See [Contributing](CONTRIBUTING.md) to report bugs or propose changes.

## Credits

**James Reborn** created **Script Reborn** and gave permission to use his work with credit. Its script viewer and function index inspired Studio’s source navigation, references and call graph.

We compared 6,829 native names against Script Reborn’s `nativeinfo.json`. The [Studio dataset](spec/studio-natives.json) contains derived hints for 5,641 entries whose names and namespaces agreed. It includes 12,080 candidate input labels, suggested types where available, grouping confidence and eight reviewed search aliases. For the 51 adapters, Studio also compares input counts against the SDK signatures. Use the SDK signature when writing code.

Studio reads scripts and prepares migration reports locally. The distribution excludes Script Reborn executables, the original index, OpenRage code, game scripts and artwork.

[Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Package format](docs/design/packages.md) · [API catalog](api/catalog.json)
