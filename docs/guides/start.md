# Make your first mod

Open [Leonida SDK Studio](../../api/explorer.html) from the SDK folder. You can write, save and export a single Lua or Luau file in your browser. The game runs separately on PS5.

## Try a greeting

1. Choose **Create a mod**. Type a name and your nickname. Leave the version at `1.0.0` and add a short description if you like. You can change these later under **Mod details**.
2. Keep **Luau** and **Hello HUD** selected. Click **Create mod**. In a hurry? **Skip** fills in the missing name and author for you.
3. In the editor, find `L.Draw.text("HELLO", position, ink, {size = 30})`. Replace `HELLO` with `HI`. Keep the quotation marks.
4. Choose **Save project** to download an editable backup. Studio remembers drafts in this browser when local storage is available. You can return through **Editor → My projects**.

## Make a controller menu

Choose **Create a mod → Start with → Base Menu**. This starter uses Luau. Give it a name and choose **Create mod**, or use **Skip**. Change the title and colors at the top of the [script](../../examples/base-menu/main.luau). Edit the labels under `pages` to rename rows.

In story mode, hold **L1** and press **R3** with **R1** released. Use up and down to scroll, left and right to change settings, Cross to select and Circle to go back. **Reset defaults** restores the original appearance. On supported builds the [menu controls extension](controls.md#menu-controls) keeps these six buttons out of gameplay while browsing. Older builds still pass the buttons to the game. Closing the menu releases controller focus for other mods.

## Keep editing or play in game

| Button | What you get | What to do next |
| --- | --- | --- |
| **Save project** | A source ZIP with your script and `manifest.json` | Keep the ZIP intact. Choose **Create a mod → Open project** to reopen it. |
| **Export for PS5** | A personal PS5 ZIP with a script and a matching `.grant` file | Unzip it and copy both files to your PS5. |

If your browser automatically unzips downloads, keep the original source ZIP for **Open project**. You can also paste your saved script into a new mod of the same language.

## Put the greeting on screen

1. Choose **Export for PS5** and review the listed actions. The greeting only needs **Can draw on your HUD**. Approve the actions you understand, then select **Download PS5 ZIP**.
2. Unzip the PS5 download. Stop any previous copy in Leonida Menu. Place both files in `leonida/plugins/lua4u/` on your PS5. Leave their names unchanged.
3. In GTA VI story mode, open **Plugin Loader Menu → Lua/Luau Plugins Menu → Refresh list**. Select your script and choose **Start script**. Close the menu to see your greeting. **Stop script** removes it.

The tiny `.grant` file records which actions you approved for that exact script. It does not identify the author or prove the mod is safe. Studio creates it for you. Keep it private. Use **Save project** when sharing source, subject to the [SDK license](../../LICENSE.md). Export again after changing the script. Never use a grant from someone else.

## Start with AI or an example

In **With AI**, type your idea. Try “Show my speed in km/h only while I am in a vehicle.” Copy the request into your own coding tool with access to the local SDK. Paste the returned Lua or Luau code into the editor without Markdown fences. Review the code before exporting. Studio sends nothing to an AI service.

Under **Examples**, choose a single-file mod and select **Edit a copy**. The original stays unchanged. **Find a function** opens the API reference. **Editor** returns to your draft.

## What Studio checks

Studio reads direct SDK calls written as `L.Module.function(...)` and suggests the access they need. The editor supports one file and the built-in SDK. It cannot include extra files, custom images or local modules. Unknown calls, incomplete syntax and dynamic lookups can escape these checks. Studio does not run the script or test it on a console.
