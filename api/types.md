# Public types

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

### AiAction (enum)

Movement intent scheduled by this mod.

`walk`, `follow`, `wait`, `drive`, `enter`, `leave`, `patrol`


### AiState (record)

Current owned intent. Destination can be absent while following or waiting.

- `action` → `AiAction`
- `destination` → `Vec3?`
- `blocked` → `boolean`


### AnimationLayer (enum)

Character animation channel. Full body also claims the upper body channel.

`fullBody`, `upperBody`, `face`


### AnimationSpec (record)

Public clip name. Defaults fullBody, rate 1, loop false and blend 200 ms. Rate 0.25–2 and blend 0–2000 ms.

- `clip` → `string`
- `layer` → `AnimationLayer?`
- `rate` → `number?`
- `loop` → `boolean?`
- `blendMs` → `integer?`


### AnimationState (record)

Current normalized cycle progress 0–1, clip identifier, rate and looping state.

- `clip` → `string`
- `progress` → `number`
- `rate` → `number`
- `looping` → `boolean`


### AssetInfo (record)

Public content metadata for this host profile. Use id in matching fields and label only for presentation.

- `kind` → `AssetKind`
- `id` → `string`
- `label` → `string`
- `tags` → `string[]`


### AssetKind (enum)

Public content groups announced by the host. A name is a logical identifier, never an address or a file path.

`ped`, `vehicle`, `object`, `animation`, `audio`, `particle`, `blip`, `item`, `outfit`


### Attachment (record)

Parent-local pose in metres and degrees. Optional public socket name, default parent origin.

- `offset` → `Vec3`
- `rotation` → `Vec3`
- `socket` → `string?`


### AudioOptions (record)

Volume 0–1, default 0.7. Pitch multiplier 0.5–2, default 1. Spatial radius 1–100 m, default 25.

- `volume` → `number?`
- `pitch` → `number?`
- `radius` → `number?`


### BlipIcon (enum)

Portable map marker symbols.

`pin`, `car`, `character`, `shop`, `flag`, `star`, `circle`


### BlipStyle (record)

Plain label of 1–48 characters. Scale 0.5–2, default 1. Nearby only defaults to false. Optional sprite selects blip.0001 through blip.1609. Keep icon for previews.

- `icon` → `BlipIcon`
- `sprite` → `string?`
- `label` → `string`
- `color` → `Color`
- `scale` → `number?`
- `nearbyOnly` → `boolean?`


### Bounds3 (record)

Axis-aligned local bounding box in metres relative to the entity origin.

- `minimum` → `Vec3`
- `maximum` → `Vec3`


### CameraKey (record)

Absolute offset from path start in milliseconds, 0–60000.

- `view` → `CameraView`
- `timeMs` → `integer`


### CameraProjection (record)

Normalized viewport position, top-left origin, positive depth in metres and a viewport inclusion flag.

- `point` → `Vec2`
- `depth` → `number`
- `inside` → `boolean`


### CameraRay (record)

World ray from the active view with a unit direction.

- `origin` → `Vec3`
- `direction` → `Vec3`


### CameraView (record)

Camera world pose and vertical field of view from 20 to 100 degrees.

- `pose` → `Pose`
- `fov` → `number`


### CatalogPage (record)

Page of up to 32 entries in stable id order. Missing nextCursor means the last page.

- `items` → `AssetInfo[]`
- `nextCursor` → `string?`


### ClockTime (record)

24-hour local story time. Hour 0–23, minute and second 0–59.

- `hour` → `integer`
- `minute` → `integer`
- `second` → `integer`


### Color (record)

Straight RGBA channels, 0 to 255 inclusive.

- `r` → `integer`
- `g` → `integer`
- `b` → `integer`
- `a` → `integer`


### DrawHandler (callback)

Build a fresh display list for the current frame.

- `frame` → `Frame`


### DrawUsage (record)

Counts already used by this mod in the current draw pass. Depth is the current callback's saved state count.

- `commands` → `integer`
- `glyphs` → `integer`
- `points` → `integer`
- `measurements` → `integer`
- `depth` → `integer`


### EntityKind (enum)

Public entity family. Each live reference has exactly one kind.

`ped`, `vehicle`, `object`


### EntityRef (handle)

Common world reference. Obtain it from a typed reference or a spatial query. Conversion preserves ownership and identity.


### Error (record)

Public error. Branch on code, never parse the message. Operation is a dotted API name.

- `code` → `ErrorCode`
- `message` → `string`
- `operation` → `string`
- `retryable` → `boolean`


### ErrorCode (enum)

Stable machine value. See the profile for recovery.

`INVALID_ARGUMENT`, `WRONG_PHASE`, `UNSUPPORTED`, `DENIED`, `NOT_READY`, `STALE_HANDLE`, `NOT_FOUND`, `NOT_OWNED`, `LIMIT`, `BUSY`, `CANCELLED`, `TIMEOUT`, `CONFLICT`, `IO`, `INTERNAL`


### FocusOptions (record)

Both default to false. With the menu controls extension, capture reserves D-pad, Cross and Circle for a visible focused panel. Sounds enable navigation, adjust, select and back clicks. Older hosts ignore both options.

- `capture` → `boolean?`
- `sounds` → `boolean?`


### FontRef (handle)

Owned immutable typeface returned by Font.load. Omit TextStyle.font to use the built-in face.


### ForceSpace (enum)

Use world axes or the body axes at commit.

`world`, `localAxes`


### Frame (record)

Elapsed seconds, monotonic milliseconds, width and height in 1080p reference points.

- `delta` → `number`
- `time` → `number`
- `width` → `integer`
- `height` → `integer`


### GradientAxis (enum)

Interpolation direction in local coordinates, left to right or top to bottom.

`horizontal`, `vertical`


### HudPart (enum)

Optional story HUD elements. Protected prompts and accessibility indicators cannot be hidden.

`radar`, `speedometer`, `reticle`


### InventoryEntry (record)

Visible total count, portion still on loan from this mod and current equipped state.

- `item` → `string`
- `category` → `ItemCategory`
- `count` → `integer`
- `loaned` → `integer`
- `equipped` → `boolean`


### ItemCategory (enum)

Public inventory categories excluding progress, currency and story keys.

`tool`, `consumable`, `equipment`, `accessory`


### Json (json)

A boolean, finite number, UTF-8 string, dense list or string-keyed object composed of the same values. No null or cycles.


### Lease (handle)

Owned reversible change. Releasing it restores the prior state only if this mod still owns that change.


### LightMode (enum)

Headlight setting for compatible vehicles.

`automatic`, `off`, `low`, `high`


### MotionState (record)

World velocity in m/s, angular velocity in degrees/s, ground contact and submerged fraction 0–1.

- `velocity` → `Vec3`
- `angularVelocity` → `Vec3`
- `grounded` → `boolean`
- `submerged` → `number`


### NativeInfo (record)

Reviewed public alias to an existing SDK operation. Its presence does not confer permission to call that operation.

- `name` → `string`
- `operation` → `string`
- `capability` → `string?`
- `since` → `string`


### NoticeTone (enum)

Display treatment for attributed messages.

`info`, `success`, `warning`


### ObjectRef (handle)

Generation-checked world prop. Map geometry is excluded.


### ObjectSpawn (record)

Public prop model and requested world pose. Static by default. Dynamic requires a physics-capable model.

- `model` → `string`
- `pose` → `Pose`
- `dynamic` → `boolean?`


### OutfitChoice (record)

Compatible public clothing slot and item. Tint index 0–31, default 0.

- `slot` → `string`
- `item` → `string`
- `tint` → `integer?`


### PadButton (enum)

Physical controller buttons. The touchpad reports a click only. Triggers use a digital threshold with hysteresis.

`cross`, `circle`, `square`, `triangle`, `dpadUp`, `dpadRight`, `dpadDown`, `dpadLeft`, `l1`, `r1`, `l2`, `r2`, `l3`, `r3`, `touchpad`


### PadStick (enum)

Analog stick. Positive axes point right and down.

`left`, `right`


### PadTrigger (enum)

Analog trigger with normalized travel.

`l2`, `r2`


### ParticleStyle (record)

Scale 0.1–3, intensity 0–1, defaults 1. Optional tint only for colourable effects.

- `scale` → `number?`
- `tint` → `Color?`
- `intensity` → `number?`


### PedRef (handle)

Generation-checked character in the streamed world, including the local character.


### PedSpawn (record)

Public character model and ground point. Heading defaults to 0 degrees.

- `model` → `string`
- `position` → `Vec3`
- `heading` → `number?`


### PlayerControl (enum)

Gameplay control group. System, pause and mod management controls cannot be blocked.

`movement`, `attack`, `enterVehicle`, `jump`, `sprint`


### Pose (record)

World position in metres and Euler rotation in degrees. Rotation components are pitch, roll and heading.

- `position` → `Vec3`
- `rotation` → `Vec3`


### ProbeResult (record)

A completed query. Missing hit means the loaded region contained no matching surface.

- `hit` → `SurfaceHit?`


### PursuitState (record)

Level and maximum are nonnegative star counts. Active and searching are absent without separate observations. Never infer them from the stars.

- `level` → `integer`
- `maximum` → `integer`
- `active` → `boolean?`
- `searching` → `boolean?`


### RayQuery (record)

Segment of length 0.01–200 m. Optional entity to skip, water excluded by default.

- `origin` → `Vec3`
- `target` → `Vec3`
- `ignore` → `EntityRef?`
- `includeWater` → `boolean?`


### Rect (record)

Upper left corner and nonnegative dimensions in reference points.

- `x` → `number`
- `y` → `number`
- `width` → `number`
- `height` → `number`


### RouteMode (enum)

Navigation profile for a planned path.

`walking`, `driving`


### RoutePlan (record)

Immutable public polyline with 2–256 points. Total distance in metres and approximate duration in milliseconds.

- `mode` → `RouteMode`
- `points` → `Vec3[]`
- `distance` → `number`
- `durationMs` → `integer`


### RouteProgress (record)

One-based next point, estimated remaining metres and status. At arrival the index is the final point.

- `nextIndex` → `integer`
- `remaining` → `number`
- `offRoute` → `boolean`
- `arrived` → `boolean`


### SpatialQuery (record)

Radius 0.1–150 m. Default all kinds, nearest 32, ownedOnly false. Maximum 64 results.

- `origin` → `Vec3`
- `radius` → `number`
- `kind` → `EntityKind?`
- `limit` → `integer?`
- `ownedOnly` → `boolean?`


### StartHandler (callback)

Called once after successful entry evaluation.



### StopHandler (callback)

Best effort. Reason is stopped, reload, fault, session or shutdown.

- `reason` → `string`


### Subscription (handle)

An event or timer registration local to this generation.


### SurfaceHit (record)

World contact in metres with unit surface normal and an optional public entity. Static geometry has no entity.

- `point` → `Vec3`
- `normal` → `Vec3`
- `water` → `boolean`
- `entity` → `EntityRef?`


### Task (handle)

Task<T> represents a pending or retained typed result. Only the creating VM may consume it.


### TaskState (enum)

A terminal state cannot transition again.

`pending`, `succeeded`, `failed`, `cancelled`


### TeleportOptions (record)

Heading in degrees, default preserve. Take the driven vehicle by default. Timeout 250–10000 ms, default 2500. False requires being on foot.

- `heading` → `number?`
- `takeVehicle` → `boolean?`
- `timeoutMs` → `integer?`


### TextAlign (enum)

Horizontal anchor on each line. Vertical anchor is always the top of the first line box.

`left`, `center`, `right`


### TextMetrics (record)

Maximum retained line width, total line box height and first baseline offset in local points, line count, glyph charge and whether content was omitted.

- `width` → `number`
- `height` → `number`
- `baseline` → `number`
- `lines` → `integer`
- `glyphs` → `integer`
- `truncated` → `boolean`


### TextOverflow (enum)

Clip at the width limit, fit a trailing ellipsis, or continue on the next line.

`clip`, `ellipsis`, `wrap`


### TextStyle (record)

Built-in face at 24 points, left aligned. Width is unlimited unless specified. Overflow defaults to clip. Line height defaults to 1.25 times size. At most 32 lines.

- `font` → `FontRef?`
- `size` → `number?`
- `align` → `TextAlign?`
- `maxWidth` → `number?`
- `overflow` → `TextOverflow?`
- `maxLines` → `integer?`
- `lineHeight` → `number?`


### TextureRef (handle)

Owned immutable image returned by Texture.load. Valid until released or the mod stops.


### TextureSize (record)

Source dimensions in whole pixels, independent of the screen and transform.

- `width` → `integer`
- `height` → `integer`


### Tick (record)

Elapsed seconds since last simulation callback, monotonic milliseconds and increasing snapshot number.

- `delta` → `number`
- `time` → `number`
- `sequence` → `integer`


### TickHandler (callback)

Called once per new simulation snapshot.

- `tick` → `Tick`


### TimerHandler (callback)

Called in tick phase. Missed intervals coalesce.

- `tick` → `Tick`


### TravelOptions (record)

Walking speed 0.5–6 m/s, default 1.5. Driving speed 1–30 m/s, default 12. Arrival radius 0.5–10 m, default 2. Timeout 1000–60000 ms, default 20000.

- `speed` → `number?`
- `radius` → `number?`
- `timeoutMs` → `integer?`


### Vec2 (record)

Finite pair. Drawing uses reference points.

- `x` → `number`
- `y` → `number`


### Vec3 (record)

Finite triple. World positions use metres.

- `x` → `number`
- `y` → `number`
- `z` → `number`


### VehicleClass (enum)

Broad display class. Availability of a class does not permit spawning it.

`car`, `motorcycle`, `bicycle`, `truck`, `boat`, `aircraft`, `trailer`, `other`


### VehicleCondition (record)

Body, engine and fuel use normalized fractions from 0 to 1. Missing systems are absent.

- `body` → `number`
- `engine` → `number?`
- `fuel` → `number?`
- `driveable` → `boolean`


### VehiclePaint (record)

Opaque body paints. Secondary defaults to primary. Gloss 0–1, default preserve.

- `primary` → `Color`
- `secondary` → `Color?`
- `gloss` → `number?`


### VehicleRef (handle)

Generation-checked vehicle in the streamed world.


### VehicleSeat (record)

Zero-based logical index. An empty reserved seat has no occupant and is unavailable.

- `index` → `integer`
- `occupant` → `PedRef?`
- `available` → `boolean`


### VehicleSpawn (record)

Public road vehicle model and intended surface point. Heading defaults to 0 degrees. Spawn does not automatically seat anyone.

- `model` → `string`
- `position` → `Vec3`
- `heading` → `number?`


### VehicleStyle (record)

Public compatible part variant in one public customization slot.

- `slot` → `string`
- `variant` → `string`


### VitalStats (record)

Current and maximum health in character points. Armour fields are absent together when unobserved. Zero is a measured value.

- `health` → `integer`
- `maxHealth` → `integer`
- `armour` → `integer?`
- `maxArmour` → `integer?`
- `alive` → `boolean`


### WeatherKind (enum)

Normalized weather categories. Other is read-only.

`clear`, `cloudy`, `overcast`, `rain`, `storm`, `fog`, `other`


### WeatherState (record)

Current category and optional transition destination. Blend and rain intensity are fractions 0–1.

- `current` → `WeatherKind`
- `next` → `WeatherKind?`
- `blend` → `number`
- `rain` → `number`
