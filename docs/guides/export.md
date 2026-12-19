# Export a plugin with Python

For a single Lua or Luau file, follow the [Studio walkthrough](start.md). Studio can save a source ZIP and export a personal PS5 ZIP in a browser. Use the Python workflow below for projects with local modules or PNG assets, or to verify output bytes.

You may share free mods under the [SDK license](../../LICENSE.md). Preserve SDK notices and keep local `.grant` files private. The Community License prohibits paid mods and separate SDK distribution.

Run these commands from the SDK directory using Python 3.10 or later. Export requires no Lua or Luau interpreter, compiler, game files or network connection.

**PS5 target for public beta 0.1.0.** Install Leonida Menu v0.7.1 with Lua4u v13 separately. Use Symbols v1 for GTA VI 1.0.2.1 in single-player story mode. A desktop export cannot establish compatibility with a specific host build. Pursuit v1 is available only in the simulator.

## Share a finished export

With Symbols v1, the exported `.lua` or `.luau` includes the runtime, local modules and any packed assets. Send just this file with its original name and notice. Players can use the [offline installer](../../api/install.html) to review access and download a personal ZIP. [Player instructions](start.md#share-a-mod) cover the process. Each player keeps their own approval private.

## Check the target and size

Use the same `--profile` for inspection, simulation, planning, export and verification. The manifest does not save your profile. The exporter defaults to `symbols-v1`. The simulator defaults to the full simulator API. The display name in the manifest can include spaces. The exporter's `--name` is a file stem such as `HelloPanel`. Use 1–51 ASCII letters, digits, hyphens or underscores. Omit the extension and avoid reserved device names.

```sh
python3 tools/export_plugin.py samples/legend --profile symbols-v1 --name Legend --plan
```

Planning assembles a temporary copy, prints JSON and discards the copy. It never runs the mod, grants access or creates an output directory. Review `permissions.declared`, `permissions.observed`, `permissions.unobserved` and `warnings` against the sources. The plan rejects `--allow`, `--out` and `--verify`.

- `scriptBytes` includes the runtime and encoded assets. Compare it with `limitBytes`. The count excludes the separate permission receipt. The exporter uses 128 KiB for older targets without a declared bundle limit.
- `fits` is false if the assembled script exceeds the limit. The command still prints the exact `overBytes` and exits with code 1. A fitting script reports `remainingBytes` and code 0.
- `scriptSha256` identifies the planned script. Compare it with the export report if you want to detect changes after review. Verify both exported files separately with `--verify`.
- `receiptRequired` describes the expected file set. Only a running host can measure VM memory, so `vmUsedBytes` stays null.

## Make a button gallery

```sh
python3 tools/sdk.py init ../Pad --id org.example.pad --name Pad --author Studio --language luau --template symbols --profile symbols-v1
python3 tools/sdk.py inspect ../Pad --profile symbols-v1
python3 tools/export_plugin.py ../Pad --profile symbols-v1 --name Pad --plan
```

Read `manifest.json`, `main.luau` and all local modules. The gallery needs only `graphics.draw`. For Lua 5.4 choose `--language lua` when creating the project. You can also use the [existing sample](../../samples/legend/main.luau) by replacing `../Pad` with `samples/legend` in the export and verification commands.

```sh
python3 tools/export_plugin.py ../Pad --profile symbols-v1 --name Pad --allow graphics.draw --out ../Pad-export
python3 tools/export_plugin.py ../Pad --profile symbols-v1 --name Pad --allow graphics.draw --verify ../Pad-export
```

The first command creates a new directory containing `Pad.luau` and `Pad.luau.grant`. The second rebuilds in memory and checks every output byte. The Lua version produces `Pad.lua` and `Pad.lua.grant`. Use a fresh directory for each build. Verification also rejects unexpected files. Commands leave the originals untouched.

## Load on a compatible host

1. Stop the previous copy of your plugin if it is running.
2. Place the two files you generated locally together in `leonida/plugins/lua4u/`. Keep both names unchanged. Copy only one version of a given plugin.
3. Choose **Plugin Loader Menu → Lua/Luau Plugins Menu → Refresh list**, select the file and choose **Start script**. Close the menu to see the gallery.
4. Choose **Stop script** to remove the gallery. Repeat the export and verification after changing source files or assets. A host update can require separate installation steps.

The [gallery](game-symbols.md) draws 15 game buttons and ten static map icons. Desktop SVG previews draw vector buttons and label map icons by ID. An old host can lack the required drawing operations even if it accepts the file.

## Review a package with more permissions

[Atlas Game](../../samples/atlas-game/main.lua) uses a PNG, controller input, player position, clock and map markers. Review the [local module](../../samples/atlas-game/scripts/natives.lua) too. After review run the following command.

```sh
python3 tools/export_plugin.py samples/atlas-game --profile symbols-v1 --name Atlas --allow graphics.draw --allow graphics.assets --allow input.read --allow player.read --allow world.read --allow blip.write --out ../Atlas-export
```

Hold R1 and press Cross to place a taxi icon near the character. R1 with Left or Right selects another sprite. R1 with Cross applies it. R1 with Circle removes the marker. The game also receives controller input.

## Share sources

Use [source packaging](create.md) for community distribution. Share the source project with its manifest, modules and assets. Each player reviews the sources and makes a local export. Never accept someone else's `.grant` file as approval. The receipt detects changes to exact bytes. It provides no publisher authentication or protection against malicious scripts. Do not execute untrusted packages in the desktop simulator.

Each permission requires one explicit `--allow`. An extra, duplicated or missing entry stops the export. For older profiles set `--profile` explicitly and check the target host. HUD v1 produces only a script. Pursuit v1 is simulation only. The tool does not sign, publish, upload or start plugins.
