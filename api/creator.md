# Creator inventory · Notices v1

Experimental profile. These are declarations for authors. Verify permissions, support and results at runtime. Only individual examples have been tested in a game. No host release is implied.

[Machine-readable inventory](creator.json) · [All profiles](compatibility.md) · [Loops](../docs/guides/loops.md) · [Studio](../examples/studio/main.luau)

## Operations (113 of 221 draft names)

| Module | In this profile | Outside this profile |
|---|---|---|
| AI | — | `driveTo`, `enter`, `follow`, `leave`, `patrol`, `state`, `waitAt`, `walkTo` |
| Animation | `current` | `play`, `playLocal`, `seek` |
| Audio | — | `fade`, `follow`, `loopAt`, `play`, `playAt` |
| Blip | `move`, `place`, `restyle`, `track` | — |
| Camera | — | `activate`, `follow`, `path`, `project`, `ray`, `update`, `view` |
| Catalog | `browse`, `find` | — |
| Color | `hex`, `lerp`, `rgba`, `withAlpha` | — |
| Debug | `log`, `warn` | — |
| Draw | `arc`, `circle`, `clip`, `gradient`, `layer`, `line`, `opacity`, `outline`, `polygon`, `polyline`, `pop`, `push`, `rect`, `rotate`, `scale`, `text`, `translate` | `blip`, `button`, `image` |
| Entity | `asPed`, `asVehicle`, `exists`, `kind`, `same` | `asObject`, `attach`, `bounds`, `forward`, `model`, `move`, `offset`, `opacity`, `owned`, `pose`, `remove`, `visible` |
| Events | `off`, `onDraw`, `onStart`, `onStop`, `onTick` | — |
| Font | `measure` | `load`, `release` |
| Graphics | `safeArea`, `usage`, `viewport` | `project` |
| HUD | `notify`, `prompt`, `updatePrompt` | `hide` |
| Input | `available`, `focus`, `focused`, `held`, `heldMs`, `label`, `pressed`, `released`, `repeatPressed`, `stick`, `trigger` | — |
| Inventory | — | `consume`, `count`, `equip`, `equipped`, `items`, `lend` |
| Layout | `contains`, `fit`, `inset`, `intersect`, `point` | — |
| Lease | `active`, `release` | — |
| Math | `clamp`, `distance`, `dot`, `lerp`, `normalize`, `rect`, `vec2`, `vec3` | — |
| Native | `aliases`, `describe` | — |
| Object | — | `collision`, `dynamic`, `entity`, `parent`, `scale`, `spawn` |
| Particle | — | `attach`, `burst`, `loop`, `update` |
| Ped | `entity`, `isRagdoll`, `seat`, `vehicle`, `vitals` | `dress`, `heal`, `outfit`, `protect`, `ragdoll`, `spawn` |
| Physics | — | `force`, `freeze`, `gravity`, `impulse`, `mass`, `motion`, `setVelocity` |
| Player | `heal`, `invincible`, `ped`, `position`, `pursuit`, `seat`, `suppressRagdoll`, `teleportToWaypoint`, `vehicle`, `vitals` | `clearPursuit`, `enter`, `hasControl`, `leaveVehicle`, `limitWanted`, `restoreArmour`, `restrict`, `teleport` |
| Route | — | `plan`, `progress`, `reroute`, `show` |
| SDK | `has`, `language`, `modId`, `supports`, `version` | — |
| Storage | `get`, `keys`, `remove`, `set` | — |
| Task | `cancel`, `result`, `status` | — |
| Texture | — | `load`, `release`, `size` |
| Timer | `after`, `every`, `now` | — |
| Vehicle | `driver`, `entity`, `repair`, `speed` | `class`, `condition`, `customize`, `door`, `engine`, `engineRunning`, `gear`, `lights`, `paint`, `paintBody`, `refuel`, `seats`, `spawn`, `styles`, `upright` |
| World | `advance`, `clock`, `slowMotion`, `waypoint` | `clockAt`, `ground`, `nearby`, `raycast`, `setWeather`, `timeScale`, `weather` |

## Drawing and controls

Use `Input.label` for text and the [symbols starter](../docs/guides/symbols.md) for all 15 buttons and 15 UI icons. Import small PNGs with [png_module.py](../tools/png_module.py). Compose icons from Draw primitives and budget them with other commands. Use [Textures v1](../docs/guides/textures.md) for PNG files. See [Atlas](../samples/atlas/main.lua).

**Buttons**  `cross`, `circle`, `square`, `triangle`, `dpadUp`, `dpadRight`, `dpadDown`, `dpadLeft`, `l1`, `r1`, `l2`, `r2`, `l3`, `r3`, `touchpad`

**Blip symbols**  `pin`, `car`, `character`, `shop`, `flag`, `star`, `circle`

These are portable style choices for map markers. A host may reuse one symbol for multiple styles. Choose a specific sprite with the [1,609 blip IDs](../spec/blips.json).

## Source adapters

[Search 6,829 native entries](../docs/guides/directory.md) or generate one of 51 typed functions. The host still enforces the underlying operation and grants.

## Content IDs

Outside this catalog · `audio`, `blip`, `item`, `object`, `outfit`, `particle`, `ped`, `vehicle`

Do not invent IDs for weapons, attachments, vehicles or sounds. The animation entries support observation of selected presets.

- animation (40)
  - `dance.hands.a` · Hands up A
  - `dance.hands.b` · Hands up B
  - `dance.hands.fast.a` · Fast hands up A
  - `dance.hands.fast.b` · Fast hands up B
  - `dance.hiphop.a` · Hip hop A
  - `dance.hiphop.b` · Hip hop B
  - `dance.hiphop.chill.a` · Relaxed hip hop A
  - `dance.hiphop.chill.b` · Relaxed hip hop B
  - `dance.hiphop.comic` · Comic hip hop
  - `dance.hiphop.slow.a` · Slow hip hop A
  - `dance.hiphop.slow.b` · Slow hip hop B
  - `dance.latin.a` · Latin A
  - `dance.latin.b` · Latin B
  - `dance.latin.chill.b` · Relaxed Latin B
  - `dance.latin.slow.a` · Slow Latin A
  - `dance.rock.a` · Rock A
  - `dance.rock.b` · Rock B
  - `dance.rock.chill.a` · Relaxed rock A
  - `dance.rock.chill.b` · Relaxed rock B
  - `dance.rock.fast.a` · Fast rock A
  - `dance.rock.fast.b` · Fast rock B
  - `dance.techno.a` · Techno A
  - `dance.techno.b` · Techno B
  - `dance.techno.fast.a` · Fast techno A
  - `dance.techno.fast.b` · Fast techno B
  - `dance.techno.rail` · Techno at the rail
  - `dance.techno.slow.b` · Slow techno B
  - `fitness.meditate` · Meditation
  - `fitness.pushups` · Push-ups
  - `fitness.situps` · Sit-ups
  - `fitness.yoga` · Yoga
  - `gesture.angry.a` · Angry A
  - `gesture.angry.b` · Angry B
  - `gesture.annoyed` · Annoyed
  - `gesture.cheer` · Cheer
  - `gesture.cheer.b` · Cheer B
  - `gesture.selfie` · Selfie
  - `gesture.shocked` · Shocked
  - `gesture.talk.a` · Talking A
  - `gesture.talk.b` · Talking B

## Discovery names (31)

`Native.describe` and `Native.aliases` return metadata. Use the typed operation to act. The [migration guide](migration.md) covers additional names from source code.

- `BLIP_ADD_FOR_COORDS` → `Blip.place`
- `BLIP_ADD_FOR_ENTITY` → `Blip.track`
- `DOES_ENTITY_EXIST` → `Entity.exists`
- `GET_CLOCK_HOURS` → `World.clock`
- `GET_CLOCK_MINUTES` → `World.clock`
- `GET_CLOCK_SECONDS` → `World.clock`
- `GET_ENTITY_ANIM_CURRENT_TIME` → `Animation.current`
- `GET_ENTITY_COORDS` → `Player.position`
- `GET_ENTITY_HEALTH` → `Player.vitals`
- `GET_ENTITY_MAX_HEALTH` → `Player.vitals`
- `GET_ENTITY_SPEED` → `Vehicle.speed`
- `GET_MAX_WANTED_LEVEL` → `Player.pursuit`
- `GET_PLAYER_WANTED_LEVEL` → `Player.pursuit`
- `GET_SEAT_PED_IS_USING` → `Ped.seat`
- `GET_VEHICLE_PED_IS_USING` → `Player.vehicle`
- `IS_CONTROL_JUST_PRESSED` → `Input.pressed`
- `IS_CONTROL_JUST_RELEASED` → `Input.released`
- `IS_CONTROL_PRESSED` → `Input.held`
- `IS_ENTITY_A_PED` → `Entity.asPed`
- `IS_ENTITY_A_VEHICLE` → `Entity.asVehicle`
- `IS_ENTITY_PLAYING_ANIM` → `Animation.current`
- `IS_PED_IN_ANY_VEHICLE` → `Player.vehicle`
- `IS_PED_RAGDOLL` → `Ped.isRagdoll`
- `IS_WAYPOINT_ACTIVE` → `World.waypoint`
- `PLAYER_PED_ID` → `Player.ped`
- `SET_BLIP_COORDS` → `Blip.move`
- `SET_BLIP_SPRITE` → `Blip.restyle`
- `SET_PED_CAN_RAGDOLL` → `Player.suppressRagdoll`
- `SET_PLAYER_INVINCIBLE` → `Player.invincible`
- `SET_TIME_SCALE` → `World.slowMotion`
- `SET_VEHICLE_FIXED` → `Vehicle.repair`
