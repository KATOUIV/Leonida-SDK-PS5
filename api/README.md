# Leonida SDK reference

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

33 modules · 221 operations · 87 types · 51 permissions

[Native migration index](migration.md) · [Read a legacy script](../docs/guides/migration.md)

[Runtime contract](../docs/design/architecture.md) · [Types](types.md) · [Browse offline](explorer.html) · [Creator inventory](creator.md) · [Profile comparison](compatibility.md)

Signatures show the primary return. Capture a second value for Error. Missing optional results may be nil without an error. Every operation can return an implicit error. Task results also carry execution failures.

## Modules

- [AI](modules/AI.md) · 8 functions. One movement directive per owned character. Never redirects ambient crowds, mission actors or the player.

- [Animation](modules/Animation.md) · 4 functions. Interruptible animation playback. A lease ends automatically when playback finishes.

- [Audio](modules/Audio.md) · 5 functions. Public sound effects. Playback follows player mute and volume settings.

- [Blip](modules/Blip.md) · 4 functions. Map markers live for the lifetime of their leases.

- [Camera](modules/Camera.md) · 7 functions. Snapshot projection and one interruptible scripted view.

- [Catalog](modules/Catalog.md) · 2 functions. Discover compatible game content by public name. Results are immutable metadata for the selected host profile.

- [Color](modules/Color.md) · 4 functions. Pure helpers for straight-alpha sRGB colors with integer channels in 0..255.

- [Debug](modules/Debug.md) · 2 functions. Bounded local diagnostics labelled with the mod ID and phase. Never include personal data.

- [Draw](modules/Draw.md) · 20 functions. Immediate 2D commands for a single draw callback. Each callback begins with clean state. Coordinates and lengths use logical points.

- [Entity](modules/Entity.md) · 17 functions. Common identity, transforms and lifecycle. Entity references never imply permission to mutate.

- [Events](modules/Events.md) · 5 functions. Ordered registrations. Handlers never yield and do not run concurrently in a VM.

- [Font](modules/Font.md) · 3 functions. Typeface ownership and text layout. The built-in face needs no asset permission.

- [Graphics](modules/Graphics.md) · 4 functions. Read the latest logical display snapshot. The reference height is 1080 points.

- [HUD](modules/HUD.md) · 4 functions. Story HUD changes issued from ticks. Use the drawing modules for custom graphics.

- [Input](modules/Input.md) · 11 functions. Controller snapshots sampled once per story tick. Focus is exclusive only among SDK mods. Optional menu capture never claims system controls.

- [Inventory](modules/Inventory.md) · 6 functions. Temporary item loans isolated from persistent player inventory and story progression.

- [Layout](modules/Layout.md) · 5 functions. Pure 2D geometry in points. Rectangles have nonnegative extents and exclude their right and bottom edges.

- [Lease](modules/Lease.md) · 2 functions. Scoped ownership of a reversible change. Releasing a lease never rolls back another owner's newer change.

- [Math](modules/Math.md) · 8 functions. Portable finite vector and layout helpers. Inputs are never mutated.

- [Native](modules/Native.md) · 2 functions. Inspect reviewed aliases for typed operations. There is no generic invocation API. Motion v1 lists two animation aliases. Canvas v4 includes those two among 22 aliases. Status v1 preserves all 22 and adds seven for a total of 29. Game verification is pending.

- [Object](modules/Object.md) · 6 functions. Temporary props. Map buildings and protected mission objects cannot be replaced.

- [Particle](modules/Particle.md) · 4 functions. Short cosmetic effects with no damage, collision or persistent world state.

- [Ped](modules/Ped.md) · 11 functions. Characters in the streamed world. Commands require an owned non-player character.

- [Physics](modules/Physics.md) · 7 functions. Motion snapshots and bounded simulation controls. Story characters cannot receive scripted forces.

- [Player](modules/Player.md) · 18 functions. Local story character. Mutations bind to the character active at submission and cannot follow a character switch.

- [Route](modules/Route.md) · 4 functions. Navigation and display independent of the player’s map waypoint. Guidance never drives the vehicle.

- [SDK](modules/SDK.md) · 5 functions. Public host discovery. A capability and an implemented function are separate checks.

- [Storage](modules/Storage.md) · 4 functions. Private installed-package settings. A write is durable only after the task succeeds.

- [Task](modules/Task.md) · 3 functions. Nonblocking typed requests. A pending request does not imply a successful change.

- [Texture](modules/Texture.md) · 3 functions. Package-local static images with explicit ownership. Source dimensions use pixels.

- [Timer](modules/Timer.md) · 3 functions. Timers use active simulation time. Never busy-wait in a callback.

- [Vehicle](modules/Vehicle.md) · 19 functions. Road vehicle creation, telemetry and temporary customization. Occupancy never changes ownership.

- [World](modules/World.md) · 11 functions. Public observations, environmental changes and bounded queries in story mode.

## Permissions

- `ai.command` Direct voluntary movement of owned non-player characters.

- `ai.read` Observe the calling mod’s active character directives.

- `animation.play` Play animations on owned characters.

- `animation.player` Play interruptible animations on the local character.

- `animation.read` Observe public clip state.

- `audio.play` Play public sound cues with bounded volume and range.

- `blip.write` Create temporary map markers without editing story markers.

- `camera.control` Temporarily control the story camera.

- `camera.read` Read the active view and project points.

- `entity.appearance` Override visibility or opacity of this mod’s entities.

- `entity.delete` Remove an entity created by this mod.

- `entity.move` Move or attach entities owned by this mod.

- `entity.read` Read identity, pose and visible state of streamed entities.

- `graphics.assets` Load and release validated PNG images and TTF fonts in this mod's assets/ directory.

- `graphics.draw` Read the story viewport, measure text and submit the mod's own 2D drawing list.

- `hud.notify` Display bounded, attributed notices and prompts.

- `hud.visibility` Temporarily hide nonessential story HUD components.

- `input.focus` Request temporary controller focus. A visible menu can also reserve the D-pad, Cross and Circle and play interface sounds on supported hosts.

- `input.read` Observe the local player's routed controller snapshot in story mode.

- `inventory.equip` Temporarily equip a compatible public item already held.

- `inventory.grant` Lend temporary non-story items and manage the calling mod’s loaned quantities.

- `inventory.read` Read public inventory entries on the player or owned characters.

- `object.read` Read prop state.

- `object.spawn` Create temporary props from public models.

- `object.write` Temporarily adjust owned prop collision and scale.

- `particle.play` Play local cosmetic particle effects.

- `ped.read` Read visible characters and occupancy.

- `ped.spawn` Create temporary non-story characters.

- `ped.write` Modify health, appearance and protection of owned characters.

- `physics.read` Read motion and contact state.

- `physics.write` Apply bounded forces to owned dynamic objects and unoccupied vehicles.

- `player.control` Temporarily restrict character movement or actions while playing.

- `player.health` Restore the current local character’s health or armour.

- `player.protect` Grant reversible protection to the current local character.

- `player.read` Read the local character, occupancy, controls and pursuit state.

- `player.seat` Move the local character into a free seat or request a safe exit.

- `player.teleport` Relocate the local character or their driven vehicle after a landing check.

- `player.wanted` Change story pursuit state or temporarily limit its severity.

- `route.display` Temporarily show navigation guidance and read its progress.

- `route.plan` Calculate bounded road or walking routes between world points.

- `storage.read` Read settings owned by this installed package.

- `storage.write` Persist or remove JSON values in this package's private store.

- `vehicle.appearance` Override paint, wheels and styling on owned vehicles.

- `vehicle.read` Read streamed vehicle motion, occupancy and condition.

- `vehicle.repair` Repair owned vehicles or the vehicle currently driven by the player.

- `vehicle.spawn` Create temporary vehicles from public models.

- `vehicle.write` Control operating state of owned vehicles.

- `world.query` Request bounded collision, ground and line-of-sight queries.

- `world.read` Read public time, weather, the map waypoint and nearby entities.

- `world.time` Temporarily override the clock, advance story time or slow simulation.

- `world.weather` Temporarily override ordinary weather.

## Errors

Implicit on all operations: INVALID_ARGUMENT, WRONG_PHASE, UNSUPPORTED, DENIED, LIMIT, INTERNAL

- `INVALID_ARGUMENT` Invalid type, value, range or combination. Fix the caller.

- `WRONG_PHASE` Operation not allowed in this phase. Move it to an allowed callback.

- `UNSUPPORTED` Feature absent in this host or version. Choose a fallback.

- `DENIED` Capability not requested, not granted or revoked. Do not retry automatically.

- `NOT_READY` No valid snapshot or result yet. Check on a later tick.

- `STALE_HANDLE` Object identity or generation changed. Acquire a new reference.

- `NOT_FOUND` Named resource or object does not exist.

- `NOT_OWNED` Caller has no authority over this resource.

- `LIMIT` Quota exceeded. Reduce use before retrying.

- `BUSY` A conflicting operation is pending. Wait for its completion.

- `CANCELLED` Work interrupted before commit. Discard its pending state.

- `TIMEOUT` Deadline passed. Check current state before retrying.

- `CONFLICT` A different owner or changed precondition prevents this operation.

- `IO` Local asset or private storage operation failed.

- `INTERNAL` Unexpected host failure. Stop this operation and report the public error.

## Profile limits

```json
{
  "package": {
    "manifestBytes": 16384,
    "sourceFileBytes": 131072,
    "sourceBytes": 1048576,
    "assetFileBytes": 8388608,
    "assetBytes": 33554432,
    "files": 256,
    "pathBytes": 160,
    "segments": 8
  },
  "script": {
    "vmBytes": 8388608,
    "activeTasks": 32,
    "terminalTasks": 64,
    "leases": 64,
    "subscriptions": 64,
    "timers": 32,
    "commandsPerTick": 32,
    "logsPerSecond": 10,
    "logBytes": 512,
    "tickMs": 4,
    "drawMs": 3,
    "startMs": 50,
    "stopMs": 10
  },
  "storage": {
    "totalBytes": 1048576,
    "valueBytes": 65536,
    "keyBytes": 64,
    "maxDepth": 16
  },
  "gameplay": {
    "peds": 12,
    "vehicles": 8,
    "objects": 48,
    "blips": 24,
    "audioLoops": 4,
    "audioOneShots": 8,
    "particleLoops": 8,
    "burstsPerSecond": 8,
    "activeProbes": 4,
    "activeSpawns": 2,
    "nearbyResults": 64,
    "inventoryEntries": 128
  },
  "draw": {
    "measurements": 64,
    "commands": 512,
    "glyphs": 4096,
    "geometryPoints": 4096,
    "stackDepth": 16,
    "textures": 16,
    "textureEdge": 2048,
    "textureBytes": 16777216,
    "fonts": 4,
    "fontFileBytes": 2097152,
    "assetTasks": 4
  }
}
```
