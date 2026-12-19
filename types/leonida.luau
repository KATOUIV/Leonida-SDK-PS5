--!strict
-- Generated Luau type module. Proposed only. No runtime functions.
-- Movement intent scheduled by this mod.
export type AiAction = "walk" | "follow" | "wait" | "drive" | "enter" | "leave" | "patrol"
-- Finite triple. World positions use metres.
export type Vec3 = { x: number, y: number, z: number }
-- Current owned intent. Destination can be absent while following or waiting.
export type AiState = { action: AiAction, destination: Vec3?, blocked: boolean }
-- Character animation channel. Full body also claims the upper body channel.
export type AnimationLayer = "fullBody" | "upperBody" | "face"
-- Public clip name. Defaults fullBody, rate 1, loop false and blend 200 ms. Rate 0.25–2 and blend 0–2000 ms.
export type AnimationSpec = { clip: string, layer: AnimationLayer?, rate: number?, loop: boolean?, blendMs: number? }
-- Current normalized cycle progress 0–1, clip identifier, rate and looping state.
export type AnimationState = { clip: string, progress: number, rate: number, looping: boolean }
-- Public content groups announced by the host. A name is a logical identifier, never an address or a file path.
export type AssetKind = "ped" | "vehicle" | "object" | "animation" | "audio" | "particle" | "blip" | "item" | "outfit"
-- Public content metadata for this host profile. Use id in matching fields and label only for presentation.
export type AssetInfo = { kind: AssetKind, id: string, label: string, tags: {string} }
-- Parent-local pose in metres and degrees. Optional public socket name, default parent origin.
export type Attachment = { offset: Vec3, rotation: Vec3, socket: string? }
-- Volume 0–1, default 0.7. Pitch multiplier 0.5–2, default 1. Spatial radius 1–100 m, default 25.
export type AudioOptions = { volume: number?, pitch: number?, radius: number? }
-- Portable map marker symbols.
export type BlipIcon = "pin" | "car" | "character" | "shop" | "flag" | "star" | "circle"
-- Straight RGBA channels, 0 to 255 inclusive.
export type Color = { r: number, g: number, b: number, a: number }
-- Plain label of 1–48 characters. Scale 0.5–2, default 1. Nearby only defaults to false. Optional sprite selects blip.0001 through blip.1609. Keep icon for previews.
export type BlipStyle = { icon: BlipIcon, sprite: string?, label: string, color: Color, scale: number?, nearbyOnly: boolean? }
-- Axis-aligned local bounding box in metres relative to the entity origin.
export type Bounds3 = { minimum: Vec3, maximum: Vec3 }
-- World position in metres and Euler rotation in degrees. Rotation components are pitch, roll and heading.
export type Pose = { position: Vec3, rotation: Vec3 }
-- Camera world pose and vertical field of view from 20 to 100 degrees.
export type CameraView = { pose: Pose, fov: number }
-- Absolute offset from path start in milliseconds, 0–60000.
export type CameraKey = { view: CameraView, timeMs: number }
-- Finite pair. Drawing uses reference points.
export type Vec2 = { x: number, y: number }
-- Normalized viewport position, top-left origin, positive depth in metres and a viewport inclusion flag.
export type CameraProjection = { point: Vec2, depth: number, inside: boolean }
-- World ray from the active view with a unit direction.
export type CameraRay = { origin: Vec3, direction: Vec3 }
-- Page of up to 32 entries in stable id order. Missing nextCursor means the last page.
export type CatalogPage = { items: {AssetInfo}, nextCursor: string? }
-- 24-hour local story time. Hour 0–23, minute and second 0–59.
export type ClockTime = { hour: number, minute: number, second: number }
-- Elapsed seconds, monotonic milliseconds, width and height in 1080p reference points.
export type Frame = { delta: number, time: number, width: number, height: number }
-- Build a fresh display list for the current frame.
export type DrawHandler = (frame: Frame) -> ()
-- Counts already used by this mod in the current draw pass. Depth is the current callback's saved state count.
export type DrawUsage = { commands: number, glyphs: number, points: number, measurements: number, depth: number }
-- Public entity family. Each live reference has exactly one kind.
export type EntityKind = "ped" | "vehicle" | "object"
-- Common world reference. Obtain it from a typed reference or a spatial query. Conversion preserves ownership and identity.
export type EntityRef = { __kind: "EntityRef" }
-- Stable machine value. See the profile for recovery.
export type ErrorCode = "INVALID_ARGUMENT" | "WRONG_PHASE" | "UNSUPPORTED" | "DENIED" | "NOT_READY" | "STALE_HANDLE" | "NOT_FOUND" | "NOT_OWNED" | "LIMIT" | "BUSY" | "CANCELLED" | "TIMEOUT" | "CONFLICT" | "IO" | "INTERNAL"
-- Public error. Branch on code, never parse the message. Operation is a dotted API name.
export type Error = { code: ErrorCode, message: string, operation: string, retryable: boolean }
-- Both default to false. With the menu controls extension, capture reserves D-pad, Cross and Circle for a visible focused panel. Sounds enable navigation, adjust, select and back clicks. Older hosts ignore both options.
export type FocusOptions = { capture: boolean?, sounds: boolean? }
-- Owned immutable typeface returned by Font.load. Omit TextStyle.font to use the built-in face.
export type FontRef = { __kind: "FontRef" }
-- Use world axes or the body axes at commit.
export type ForceSpace = "world" | "localAxes"
-- Interpolation direction in local coordinates, left to right or top to bottom.
export type GradientAxis = "horizontal" | "vertical"
-- Optional story HUD elements. Protected prompts and accessibility indicators cannot be hidden.
export type HudPart = "radar" | "speedometer" | "reticle"
-- Public inventory categories excluding progress, currency and story keys.
export type ItemCategory = "tool" | "consumable" | "equipment" | "accessory"
-- Visible total count, portion still on loan from this mod and current equipped state.
export type InventoryEntry = { item: string, category: ItemCategory, count: number, loaned: number, equipped: boolean }
-- A boolean, finite number, UTF-8 string, dense list or string-keyed object composed of the same values. No null or cycles.
export type Json = string | number | boolean | {Json} | {[string]: Json}
-- Owned reversible change. Releasing it restores the prior state only if this mod still owns that change.
export type Lease = { __kind: "Lease" }
-- Headlight setting for compatible vehicles.
export type LightMode = "automatic" | "off" | "low" | "high"
-- World velocity in m/s, angular velocity in degrees/s, ground contact and submerged fraction 0–1.
export type MotionState = { velocity: Vec3, angularVelocity: Vec3, grounded: boolean, submerged: number }
-- Reviewed public alias to an existing SDK operation. Its presence does not confer permission to call that operation.
export type NativeInfo = { name: string, operation: string, capability: string?, since: string }
-- Display treatment for attributed messages.
export type NoticeTone = "info" | "success" | "warning"
-- Generation-checked world prop. Map geometry is excluded.
export type ObjectRef = { __kind: "ObjectRef" }
-- Public prop model and requested world pose. Static by default. Dynamic requires a physics-capable model.
export type ObjectSpawn = { model: string, pose: Pose, dynamic: boolean? }
-- Compatible public clothing slot and item. Tint index 0–31, default 0.
export type OutfitChoice = { slot: string, item: string, tint: number? }
-- Physical controller buttons. The touchpad reports a click only. Triggers use a digital threshold with hysteresis.
export type PadButton = "cross" | "circle" | "square" | "triangle" | "dpadUp" | "dpadRight" | "dpadDown" | "dpadLeft" | "l1" | "r1" | "l2" | "r2" | "l3" | "r3" | "touchpad"
-- Analog stick. Positive axes point right and down.
export type PadStick = "left" | "right"
-- Analog trigger with normalized travel.
export type PadTrigger = "l2" | "r2"
-- Scale 0.1–3, intensity 0–1, defaults 1. Optional tint only for colourable effects.
export type ParticleStyle = { scale: number?, tint: Color?, intensity: number? }
-- Generation-checked character in the streamed world, including the local character.
export type PedRef = { __kind: "PedRef" }
-- Public character model and ground point. Heading defaults to 0 degrees.
export type PedSpawn = { model: string, position: Vec3, heading: number? }
-- Gameplay control group. System, pause and mod management controls cannot be blocked.
export type PlayerControl = "movement" | "attack" | "enterVehicle" | "jump" | "sprint"
-- World contact in metres with unit surface normal and an optional public entity. Static geometry has no entity.
export type SurfaceHit = { point: Vec3, normal: Vec3, water: boolean, entity: EntityRef? }
-- A completed query. Missing hit means the loaded region contained no matching surface.
export type ProbeResult = { hit: SurfaceHit? }
-- Level and maximum are nonnegative star counts. Active and searching are absent without separate observations. Never infer them from the stars.
export type PursuitState = { level: number, maximum: number, active: boolean?, searching: boolean? }
-- Segment of length 0.01–200 m. Optional entity to skip, water excluded by default.
export type RayQuery = { origin: Vec3, target: Vec3, ignore: EntityRef?, includeWater: boolean? }
-- Upper left corner and nonnegative dimensions in reference points.
export type Rect = { x: number, y: number, width: number, height: number }
-- Navigation profile for a planned path.
export type RouteMode = "walking" | "driving"
-- Immutable public polyline with 2–256 points. Total distance in metres and approximate duration in milliseconds.
export type RoutePlan = { mode: RouteMode, points: {Vec3}, distance: number, durationMs: number }
-- One-based next point, estimated remaining metres and status. At arrival the index is the final point.
export type RouteProgress = { nextIndex: number, remaining: number, offRoute: boolean, arrived: boolean }
-- Radius 0.1–150 m. Default all kinds, nearest 32, ownedOnly false. Maximum 64 results.
export type SpatialQuery = { origin: Vec3, radius: number, kind: EntityKind?, limit: number?, ownedOnly: boolean? }
-- Called once after successful entry evaluation.
export type StartHandler = () -> ()
-- Best effort. Reason is stopped, reload, fault, session or shutdown.
export type StopHandler = (reason: string) -> ()
-- An event or timer registration local to this generation.
export type Subscription = { __kind: "Subscription" }
-- Task<T> represents a pending or retained typed result. Only the creating VM may consume it.
export type Task<T> = { __kind: "Task", __result: T? }
-- A terminal state cannot transition again.
export type TaskState = "pending" | "succeeded" | "failed" | "cancelled"
-- Heading in degrees, default preserve. Take the driven vehicle by default. Timeout 250–10000 ms, default 2500. False requires being on foot.
export type TeleportOptions = { heading: number?, takeVehicle: boolean?, timeoutMs: number? }
-- Horizontal anchor on each line. Vertical anchor is always the top of the first line box.
export type TextAlign = "left" | "center" | "right"
-- Maximum retained line width, total line box height and first baseline offset in local points, line count, glyph charge and whether content was omitted.
export type TextMetrics = { width: number, height: number, baseline: number, lines: number, glyphs: number, truncated: boolean }
-- Clip at the width limit, fit a trailing ellipsis, or continue on the next line.
export type TextOverflow = "clip" | "ellipsis" | "wrap"
-- Built-in face at 24 points, left aligned. Width is unlimited unless specified. Overflow defaults to clip. Line height defaults to 1.25 times size. At most 32 lines.
export type TextStyle = { font: FontRef?, size: number?, align: TextAlign?, maxWidth: number?, overflow: TextOverflow?, maxLines: number?, lineHeight: number? }
-- Owned immutable image returned by Texture.load. Valid until released or the mod stops.
export type TextureRef = { __kind: "TextureRef" }
-- Source dimensions in whole pixels, independent of the screen and transform.
export type TextureSize = { width: number, height: number }
-- Elapsed seconds since last simulation callback, monotonic milliseconds and increasing snapshot number.
export type Tick = { delta: number, time: number, sequence: number }
-- Called once per new simulation snapshot.
export type TickHandler = (tick: Tick) -> ()
-- Called in tick phase. Missed intervals coalesce.
export type TimerHandler = (tick: Tick) -> ()
-- Walking speed 0.5–6 m/s, default 1.5. Driving speed 1–30 m/s, default 12. Arrival radius 0.5–10 m, default 2. Timeout 1000–60000 ms, default 20000.
export type TravelOptions = { speed: number?, radius: number?, timeoutMs: number? }
-- Broad display class. Availability of a class does not permit spawning it.
export type VehicleClass = "car" | "motorcycle" | "bicycle" | "truck" | "boat" | "aircraft" | "trailer" | "other"
-- Body, engine and fuel use normalized fractions from 0 to 1. Missing systems are absent.
export type VehicleCondition = { body: number, engine: number?, fuel: number?, driveable: boolean }
-- Opaque body paints. Secondary defaults to primary. Gloss 0–1, default preserve.
export type VehiclePaint = { primary: Color, secondary: Color?, gloss: number? }
-- Generation-checked vehicle in the streamed world.
export type VehicleRef = { __kind: "VehicleRef" }
-- Zero-based logical index. An empty reserved seat has no occupant and is unavailable.
export type VehicleSeat = { index: number, occupant: PedRef?, available: boolean }
-- Public road vehicle model and intended surface point. Heading defaults to 0 degrees. Spawn does not automatically seat anyone.
export type VehicleSpawn = { model: string, position: Vec3, heading: number? }
-- Public compatible part variant in one public customization slot.
export type VehicleStyle = { slot: string, variant: string }
-- Current and maximum health in character points. Armour fields are absent together when unobserved. Zero is a measured value.
export type VitalStats = { health: number, maxHealth: number, armour: number?, maxArmour: number?, alive: boolean }
-- Normalized weather categories. Other is read-only.
export type WeatherKind = "clear" | "cloudy" | "overcast" | "rain" | "storm" | "fog" | "other"
-- Current category and optional transition destination. Blend and rain intensity are fractions 0–1.
export type WeatherState = { current: WeatherKind, next: WeatherKind?, blend: number, rain: number }
export type AIAPI = {
    -- Drive an owned vehicle already occupied as driver along public roads. Refuse player passengers. Complete on arrival.
    -- tick / ai.command
    driveTo: (ped: PedRef, destination: Vec3, options: TravelOptions?) -> (Task<boolean>?, Error?),
    -- Walk to and enter a free zero-based seat of an owned vehicle within 15 m. Never replace an occupant.
    -- tick / ai.command
    enter: (ped: PedRef, vehicle: VehicleRef, seat: number) -> (Task<boolean>?, Error?),
    -- Follow the local character or another owned character on foot at 1–15 m, default 3. Refuse cycles.
    -- tick / ai.command
    follow: (ped: PedRef, target: PedRef, distance: number?) -> (Task<Lease>?, Error?),
    -- Exit a stopped owned vehicle when safe ground is available.
    -- tick / ai.command
    leave: (ped: PedRef) -> (Task<boolean>?, Error?),
    -- Walk a loop through 2–16 reachable local points. Speed 0.5–6 m/s, default 1.5. Stop on lost navigation.
    -- tick / ai.command
    patrol: (ped: PedRef, points: {Vec3}, speed: number?) -> (Task<Lease>?, Error?),
    -- Read the calling mod’s current intent or nil if idle.
    -- tick, draw / ai.read
    state: (ped: PedRef) -> (AiState?, Error?),
    -- Wait at the current position for 100–60000 ms or until released.
    -- tick / ai.command
    waitAt: (ped: PedRef, durationMs: number) -> (Task<Lease>?, Error?),
    -- Walk to a destination reachable on foot within the local 150 m area. Complete on arrival.
    -- tick / ai.command
    walkTo: (ped: PedRef, destination: Vec3, options: TravelOptions?) -> (Task<boolean>?, Error?),
}
export type AnimationAPI = {
    -- Read the current public animation on a layer, or nil when unknown.
    -- tick, draw / animation.read
    current: (ped: PedRef, layer: AnimationLayer) -> (AnimationState?, Error?),
    -- Load a compatible clip and start playback on an owned character. Root motion is disabled.
    -- tick / animation.play
    play: (ped: PedRef, spec: AnimationSpec) -> (Task<Lease>?, Error?),
    -- Play on the unseated local character. Ordinary movement or entering a vehicle cancels playback.
    -- tick / animation.player
    playLocal: (spec: AnimationSpec) -> (Task<Lease>?, Error?),
    -- Seek an owned non-player clip to normalized progress 0–1. Require its active playback lease.
    -- tick / animation.play
    seek: (playback: Lease, progress: number) -> (Task<boolean>?, Error?),
}
export type AudioAPI = {
    -- Fade an owned loop to volume 0–1 over 0–5000 ms. Complete after the fade. Zero leaves the lease active.
    -- tick / audio.play
    fade: (loop: Lease, volume: number, durationMs: number) -> (Task<boolean>?, Error?),
    -- Loop a cue on the local character or an owned target while it remains streamed.
    -- tick / audio.play
    follow: (cue: string, target: EntityRef, options: AudioOptions?) -> (Task<Lease>?, Error?),
    -- Loop a loopable cue at a fixed point within 100 m until released.
    -- tick / audio.play
    loopAt: (cue: string, position: Vec3, options: AudioOptions?) -> (Task<Lease>?, Error?),
    -- Play a non-spatial one-shot cue. Complete at accepted start. Radius must be absent.
    -- tick / audio.play
    play: (cue: string, options: AudioOptions?) -> (Task<boolean>?, Error?),
    -- Play a positional cue within 100 m. Maximum eight concurrent one-shots.
    -- tick / audio.play
    playAt: (cue: string, position: Vec3, options: AudioOptions?) -> (Task<boolean>?, Error?),
}
export type BlipAPI = {
    -- Move a fixed marker owned by this mod. Tracked markers follow their target.
    -- tick / blip.write
    move: (marker: Lease, position: Vec3) -> (Task<boolean>?, Error?),
    -- Place one marker at world coordinates. Maximum 24 per mod including tracked markers.
    -- tick / blip.write
    place: (position: Vec3, style: BlipStyle) -> (Task<Lease>?, Error?),
    -- Replace an owned marker style atomically.
    -- tick / blip.write
    restyle: (marker: Lease, style: BlipStyle) -> (Task<boolean>?, Error?),
    -- Track a public streamed entity until the target is lost or the marker is released.
    -- tick / blip.write
    track: (target: EntityRef, style: BlipStyle) -> (Task<Lease>?, Error?),
}
export type CameraAPI = {
    -- Take the camera at a clear position within 100 m of the player. Blend 0–3000 ms, default 300.
    -- tick / camera.control
    activate: (view: CameraView, blendMs: number?) -> (Task<Lease>?, Error?),
    -- Follow the player or an owned entity. Local offset length 0.5–25 m, FOV 20–100 degrees, default 60.
    -- tick / camera.control
    follow: (target: EntityRef, offset: Vec3, fov: number?) -> (Task<Lease>?, Error?),
    -- Play 2–32 keyframes at strictly increasing offsets beginning at zero. End the lease after the final key.
    -- tick / camera.control
    path: (keys: {CameraKey}) -> (Task<Lease>?, Error?),
    -- Project into normalized viewport coordinates. Return nil behind the near plane. Does not test occlusion.
    -- tick, draw / camera.read
    project: (position: Vec3) -> (CameraProjection?, Error?),
    -- Convert a normalized point within [0,1]² to a world ray.
    -- tick, draw / camera.read
    ray: (point: Vec2) -> (CameraRay?, Error?),
    -- Retarget a fixed camera lease over 0–3000 ms, default zero. Complete when accepted.
    -- tick / camera.control
    update: (camera: Lease, view: CameraView, blendMs: number?) -> (Task<boolean>?, Error?),
    -- Read the active camera including any committed blend.
    -- tick, draw / camera.read
    view: () -> (CameraView?, Error?),
}
export type CatalogAPI = {
    -- Filter public IDs by an optional case-sensitive prefix of at most 64 bytes. A cursor must match this query and generation.
    -- start, tick / baseline
    browse: (kind: AssetKind, prefix: string?, cursor: string?) -> (CatalogPage?, Error?),
    -- Return the exact public ID if this profile offers it. Missing entries are ordinary absence.
    -- start, tick / baseline
    find: (kind: AssetKind, id: string) -> (AssetInfo?, Error?),
}
export type ColorAPI = {
    -- Parse exactly #RRGGBB or #RRGGBBAA, case insensitive. Omitted alpha is 255.
    -- start, tick, draw, stop / baseline
    hex: (value: string) -> (Color?, Error?),
    -- Interpolate all four byte channels at t in 0..1. Round halves up.
    -- start, tick, draw, stop / baseline
    lerp: (a: Color, b: Color, t: number) -> (Color?, Error?),
    -- Build a color from byte channels. Alpha defaults to 255. Values outside 0..255 fail.
    -- start, tick, draw, stop / baseline
    rgba: (r: number, g: number, b: number, a: number?) -> (Color?, Error?),
    -- Return a copy with alpha replaced by a byte in 0..255.
    -- start, tick, draw, stop / baseline
    withAlpha: (color: Color, alpha: number) -> (Color?, Error?),
}
export type DebugAPI = {
    -- Append a UTF-8 message up to 512 bytes. At most ten accepted messages per second across levels.
    -- start, tick, draw, stop / baseline
    log: (message: string) -> (nil, Error?),
    -- Record a recoverable warning in the same budget.
    -- start, tick, draw, stop / baseline
    warn: (message: string) -> (nil, Error?),
}
export type DrawAPI = {
    -- Stroke a circular arc from the positive X axis. Positive sweep is clockwise. Use a sweep of up to 360 degrees in either direction and a positive width up to twice the radius, default 1.
    -- draw / graphics.draw
    arc: (center: Vec2, radius: number, startDegrees: number, sweepDegrees: number, color: Color, width: number?) -> (nil, Error?),
    -- Draw a static HUD symbol at center. Use blip.0001 through blip.1609. Dynamic and unknown entries return UNSUPPORTED. Size must be 8 to 256 points both before and after scaling. Costs one command and four geometry points. No rotation or partial clipping. Desktop previews substitute labels.
    -- draw / graphics.draw
    blip: (sprite: string, center: Vec2, size: number) -> (nil, Error?),
    -- Draw a controller glyph at center. Size must be 8 to 256 points both before and after scaling. Costs one command and four geometry points. No rotation or partial clipping. Desktop previews use vector controller icons.
    -- draw / graphics.draw
    button: (button: PadButton, center: Vec2, size: number) -> (nil, Error?),
    -- Fill a circle with a positive radius.
    -- draw / graphics.draw
    circle: (center: Vec2, radius: number, color: Color) -> (nil, Error?),
    -- Intersect the current clip with the transformed local rectangle. Later transforms do not move this clip. Restore with pop.
    -- draw / graphics.draw
    clip: (bounds: Rect) -> (nil, Error?),
    -- Fill a rectangle with two interpolated colors. Default direction is vertical.
    -- draw / graphics.draw
    gradient: (rect: Rect, first: Color, last: Color, axis: GradientAxis?) -> (nil, Error?),
    -- Stretch a loaded image into bounds. Default tint is opaque white. Source defaults to the whole image and uses integer pixel edges.
    -- draw / graphics.draw
    image: (texture: TextureRef, bounds: Rect, tint: Color?, source: Rect?) -> (nil, Error?),
    -- Set the local layer for subsequent commands in -128..127. Lower layers draw first. Default 0.
    -- draw / graphics.draw
    layer: (index: number) -> (nil, Error?),
    -- Draw a segment with flat ends. Width is positive, default 1 point.
    -- draw / graphics.draw
    line: (a: Vec2, b: Vec2, color: Color, width: number?) -> (nil, Error?),
    -- Replace the current alpha multiplier with a value in 0..1. Default 1.
    -- draw / graphics.draw
    opacity: (value: number) -> (nil, Error?),
    -- Draw an inside border. Width defaults to 1 point, radius to 0. Both are bounded by half the shorter side.
    -- draw / graphics.draw
    outline: (rect: Rect, color: Color, width: number?, radius: number?) -> (nil, Error?),
    -- Fill a simple strictly convex polygon of 3..256 distinct vertices in boundary order. The closing edge is implicit.
    -- draw / graphics.draw
    polygon: (points: {Vec2}, color: Color) -> (nil, Error?),
    -- Join 2..256 points with bevel joins. Width defaults to 1 point. Closing requires 3 points and defaults to false.
    -- draw / graphics.draw
    polyline: (points: {Vec2}, color: Color, width: number?, closed: boolean?) -> (nil, Error?),
    -- Restore the last saved state. An empty stack fails without changing state.
    -- draw / graphics.draw
    pop: () -> (nil, Error?),
    -- Save transform, clip, opacity and layer. Up to 16 saved states per callback.
    -- draw / graphics.draw
    push: () -> (nil, Error?),
    -- Fill a rectangle with optional rounded corners. Radius defaults to 0 and cannot exceed half the shorter side.
    -- draw / graphics.draw
    rect: (rect: Rect, color: Color, radius: number?) -> (nil, Error?),
    -- Append a clockwise rotation in degrees about a local point. Pivot defaults to the local origin.
    -- draw / graphics.draw
    rotate: (degrees: number, pivot: Vec2?) -> (nil, Error?),
    -- Append a uniform scale about a local point, default origin. The cumulative scale must stay in 1/64..64.
    -- draw / graphics.draw
    scale: (factor: number, pivot: Vec2?) -> (nil, Error?),
    -- Draw literal UTF-8 at an aligned top anchor using Font.measure layout. Up to 2048 bytes per call.
    -- draw / graphics.draw
    text: (text: string, position: Vec2, color: Color, style: TextStyle?) -> (nil, Error?),
    -- Append a translation in local points to the current transform.
    -- draw / graphics.draw
    translate: (offset: Vec2) -> (nil, Error?),
}
export type EntityAPI = {
    -- Narrow to a prop or return nil for a different family.
    -- tick, draw / entity.read
    asObject: (entity: EntityRef) -> (ObjectRef?, Error?),
    -- Narrow to a character or return nil for a different family.
    -- tick, draw / entity.read
    asPed: (entity: EntityRef) -> (PedRef?, Error?),
    -- Narrow to a vehicle or return nil for a different family.
    -- tick, draw / entity.read
    asVehicle: (entity: EntityRef) -> (VehicleRef?, Error?),
    -- Attach an owned prop to an owned parent. Require an acyclic chain of depth at most four and offsets within 10 m.
    -- tick / entity.move
    attach: (child: ObjectRef, parent: EntityRef, attachment: Attachment) -> (Task<Lease>?, Error?),
    -- Read local bounds or nil while dimensions are unavailable.
    -- tick, draw / entity.read
    bounds: (entity: EntityRef) -> (Bounds3?, Error?),
    -- Return false for an expired reference without attempting to resolve its former identity.
    -- tick, draw / entity.read
    exists: (entity: EntityRef) -> (boolean?, Error?),
    -- Read the unit forward direction, including vertical pitch.
    -- tick, draw / entity.read
    forward: (entity: EntityRef) -> (Vec3?, Error?),
    -- Read the entity family.
    -- tick, draw / entity.read
    kind: (entity: EntityRef) -> (EntityKind?, Error?),
    -- Read the public catalogue name, or nil when the model has no public entry.
    -- tick, draw / entity.read
    model: (entity: EntityRef) -> (string?, Error?),
    -- Move an unattached owned entity within 150 m of the player after checking clearance. Refuse occupied vehicles.
    -- tick / entity.move
    move: (entity: EntityRef, pose: Pose) -> (Task<boolean>?, Error?),
    -- Convert local right, forward and up offsets in metres to a world point. Each component is within ±1000 m.
    -- tick, draw / entity.read
    offset: (entity: EntityRef, localPoint: Vec3) -> (Vec3?, Error?),
    -- Override opacity from 0 to 255. Refuse characters or vehicles currently transporting the player.
    -- tick / entity.appearance
    opacity: (entity: EntityRef, alpha: number) -> (Task<Lease>?, Error?),
    -- True only for a live entity created by the calling mod.
    -- tick, draw / entity.read
    owned: (entity: EntityRef) -> (boolean?, Error?),
    -- Read the current world pose.
    -- tick, draw / entity.read
    pose: (entity: EntityRef) -> (Pose?, Error?),
    -- Remove an owned entity after detaching dependants. Refuse occupied vehicles and entities claimed by story activity.
    -- tick / entity.delete
    remove: (entity: EntityRef) -> (Task<boolean>?, Error?),
    -- Compare generation and identity. Two handles to the same live entity compare equal.
    -- tick, draw / entity.read
    same: (a: EntityRef, b: EntityRef) -> (boolean?, Error?),
    -- Read the visibility flag independently of camera occlusion.
    -- tick, draw / entity.read
    visible: (entity: EntityRef) -> (boolean?, Error?),
}
export type EventsAPI = {
    -- Cancel an owned registration. Returns false if already removed. An executing callback finishes once.
    -- start, tick, stop / baseline
    off: (subscription: Subscription) -> (boolean?, Error?),
    -- Register a frame callback. Drawing commands still require graphics.draw.
    -- start / baseline
    onDraw: (fn: DrawHandler) -> (Subscription?, Error?),
    -- Register during entry evaluation only. Starts in registration order after the entry returns.
    -- start / baseline
    onStart: (fn: StartHandler) -> (Subscription?, Error?),
    -- Register bounded cleanup in reverse registration order. Never rely on delivery after a fault.
    -- start / baseline
    onStop: (fn: StopHandler) -> (Subscription?, Error?),
    -- Register a simulation callback. Read input edges here.
    -- start / baseline
    onTick: (fn: TickHandler) -> (Subscription?, Error?),
}
export type FontAPI = {
    -- Load a static TrueType face from assets/ with a .ttf suffix. Up to 4 faces, each at most 2 MiB.
    -- start, tick / graphics.assets
    load: (path: string) -> (Task<FontRef>?, Error?),
    -- Measure literal UTF-8 with the same line breaking and fallback as Draw.text, before transforms and clipping. Up to 2048 bytes per call and 64 calls per tick or draw pass.
    -- tick, draw / graphics.draw
    measure: (text: string, style: TextStyle?) -> (TextMetrics?, Error?),
    -- Invalidate an owned face for future requests. Recorded text keeps its original metrics and glyphs.
    -- start, tick, stop / graphics.assets
    release: (font: FontRef) -> (nil, Error?),
}
export type GraphicsAPI = {
    -- Project a world position in metres using this frame's camera. Return nil for points outside the view. No occlusion test.
    -- draw / graphics.draw
    project: (position: Vec3) -> (Vec2?, Error?),
    -- Return the recommended visible content rectangle in display points, or the full viewport if insets are unavailable.
    -- tick, draw / graphics.draw
    safeArea: () -> (Rect?, Error?),
    -- Inspect used commands, glyphs, geometry points and measurements plus stack depth. Proposed limits are 512, 4096, 4096, 64 and 16.
    -- draw / graphics.draw
    usage: () -> (DrawUsage?, Error?),
    -- Return the full logical display with origin at the top left. In draw, dimensions match Frame.width and Frame.height.
    -- tick, draw / graphics.draw
    viewport: () -> (Rect?, Error?),
}
export type HUDAPI = {
    -- Hide 1–3 distinct supported HUD components while playing. Story prompts always take priority.
    -- tick / hud.visibility
    hide: (parts: {HudPart}) -> (Task<Lease>?, Error?),
    -- Queue a notice of 1–160 characters for 1000–8000 ms, default info and 3000 ms. Maximum three per ten seconds.
    -- tick / hud.notify
    notify: (message: string, tone: NoticeTone?, durationMs: number?) -> (Task<boolean>?, Error?),
    -- Display a single attributed prompt of 1–96 characters until release.
    -- tick / hud.notify
    prompt: (message: string) -> (Task<Lease>?, Error?),
    -- Replace text of an owned prompt, 1–96 characters. Maximum four updates per second.
    -- tick / hud.notify
    updatePrompt: (prompt: Lease, message: string) -> (Task<boolean>?, Error?),
}
export type InputAPI = {
    -- Return whether this mod can read the local controller during this tick.
    -- tick / input.read
    available: () -> (boolean?, Error?),
    -- Request exclusive SDK routing for subsequent ticks. Requires input.read as well. Use {capture=true,sounds=true} for optional menu controls. Release the granted lease promptly when interaction ends.
    -- tick / input.focus, input.read
    focus: (options: FocusOptions?) -> (Task<Lease>?, Error?),
    -- Return true while this mod owns the active controller focus lease.
    -- tick / input.focus
    focused: () -> (boolean?, Error?),
    -- Read the routed down state, including the first pressed tick.
    -- tick / input.read
    held: (button: PadButton) -> (boolean?, Error?),
    -- Read elapsed whole milliseconds since the observed press. Zero on the first tick or when up.
    -- tick / input.read
    heldMs: (button: PadButton) -> (number?, Error?),
    -- Get a short display label for a physical button, suitable for Draw.text. This reads no controller state.
    -- start, tick, draw / input.read
    label: (button: PadButton) -> (string?, Error?),
    -- Return true on the transition from up to down. Repeated reads in this tick agree.
    -- tick / input.read
    pressed: (button: PadButton) -> (boolean?, Error?),
    -- By default detect the down to up edge. With whileUp true read the current up state on each routed tick. Both return false while input is unavailable.
    -- tick / input.read
    released: (button: PadButton, whileUp: boolean?) -> (boolean?, Error?),
    -- Fire on press, then after a delay of 100..2000 ms and every 33..1000 ms. Defaults are 350 and 90. At most one pulse per tick.
    -- tick / input.read
    repeatPressed: (button: PadButton, delayMs: number?, intervalMs: number?) -> (boolean?, Error?),
    -- Read a vector with length at most 1, positive right and down. Apply a radial dead zone of 0..0.95 and rescale. Default 0.15.
    -- tick / input.read
    stick: (stick: PadStick, deadZone: number?) -> (Vec2?, Error?),
    -- Read normalized analog travel from 0 released to 1 fully pressed.
    -- tick / input.read
    trigger: (trigger: PadTrigger) -> (number?, Error?),
}
export type InventoryAPI = {
    -- Use 1–99 remaining loaned consumables, default 1. Fail atomically if the loan has insufficient units.
    -- tick / inventory.grant
    consume: (loan: Lease, count: number?) -> (Task<boolean>?, Error?),
    -- Read available quantity, including loans. Return zero for an absent known item.
    -- tick, draw / inventory.read
    count: (ped: PedRef, item: string) -> (number?, Error?),
    -- Equip an available compatible hand item temporarily. A manual selection ends the lease.
    -- tick / inventory.equip
    equip: (ped: PedRef, item: string) -> (Task<Lease>?, Error?),
    -- Read the active public hand item, or nil if absent or private.
    -- tick, draw / inventory.read
    equipped: (ped: PedRef) -> (InventoryEntry?, Error?),
    -- Read public entries in name order, optionally filtered by category. Maximum 128, never silently truncated.
    -- tick, draw / inventory.read
    items: (ped: PedRef, category: ItemCategory?) -> ({InventoryEntry}?, Error?),
    -- Lend 1–99 compatible items, default 1. Restore only unspent units. A loan cannot be sold, stored or traded.
    -- tick / inventory.grant
    lend: (ped: PedRef, item: string, count: number?) -> (Task<Lease>?, Error?),
}
export type LayoutAPI = {
    -- Test a point against the half-open rectangle. Empty rectangles never contain a point.
    -- start, tick, draw, stop / baseline
    contains: (bounds: Rect, point: Vec2) -> (boolean?, Error?),
    -- Centre the largest rectangle with the given positive width-to-height ratio inside bounds.
    -- start, tick, draw, stop / baseline
    fit: (bounds: Rect, aspect: number) -> (Rect?, Error?),
    -- Inset each pair of sides by nonnegative points. Vertical defaults to horizontal. An overfull axis collapses at its centre.
    -- start, tick, draw, stop / baseline
    inset: (bounds: Rect, horizontal: number, vertical: number?) -> (Rect?, Error?),
    -- Return the positive-area overlap or nil when the rectangles only touch or are disjoint.
    -- start, tick, draw, stop / baseline
    intersect: (a: Rect, b: Rect) -> (Rect?, Error?),
    -- Map two fractions in 0..1 to a rectangle. Half on each axis gives its centre.
    -- start, tick, draw, stop / baseline
    point: (bounds: Rect, u: number, v: number) -> (Vec2?, Error?),
}
export type LeaseAPI = {
    -- Inspect ownership. A released or superseded lease is inactive. An optional case-sensitive issuing module such as Blip must match or the call returns INVALID_ARGUMENT.
    -- tick, draw / baseline
    active: (lease: Lease, issuer: string?) -> (boolean?, Error?),
    -- Release once. Repeating returns false. If the optional case-sensitive issuing module such as Blip differs, return INVALID_ARGUMENT without touching the lease.
    -- tick, stop / baseline
    release: (lease: Lease, issuer: string?) -> (boolean?, Error?),
}
export type MathAPI = {
    -- Clamp inclusively. Reject low greater than high.
    -- start, tick, draw / baseline
    clamp: (value: number, low: number, high: number) -> (number?, Error?),
    -- Euclidean distance in the input units.
    -- start, tick, draw / baseline
    distance: (a: Vec3, b: Vec3) -> (number?, Error?),
    -- Return the three-component scalar product.
    -- start, tick, draw / baseline
    dot: (a: Vec3, b: Vec3) -> (number?, Error?),
    -- Return a + (b - a) * t. Does not clamp t.
    -- start, tick, draw / baseline
    lerp: (a: number, b: number, t: number) -> (number?, Error?),
    -- Return a unit vector. Zero length is invalid.
    -- start, tick, draw / baseline
    normalize: (v: Vec3) -> (Vec3?, Error?),
    -- Create a rectangle. Dimensions must be nonnegative.
    -- start, tick, draw / baseline
    rect: (x: number, y: number, width: number, height: number) -> (Rect?, Error?),
    -- Create a finite pair.
    -- start, tick, draw / baseline
    vec2: (x: number, y: number) -> (Vec2?, Error?),
    -- Create a finite triple.
    -- start, tick, draw / baseline
    vec3: (x: number, y: number, z: number) -> (Vec3?, Error?),
}
export type NativeAPI = {
    -- List published aliases in ascending order for one public SDK operation. Unknown names yield an empty list.
    -- start, tick / baseline
    aliases: (operation: string) -> ({string}?, Error?),
    -- Resolve one exact public symbolic alias. Unknown and unpublished names return nil without an error.
    -- start, tick / baseline
    describe: (name: string) -> (NativeInfo?, Error?),
}
export type ObjectAPI = {
    -- Override collision for an owned prop. Enabling requires an unobstructed volume.
    -- tick / object.write
    collision: (object: ObjectRef, enabled: boolean) -> (Task<Lease>?, Error?),
    -- True for a physics-capable dynamic prop.
    -- tick, draw / object.read
    dynamic: (object: ObjectRef) -> (boolean?, Error?),
    -- Convert to a common reference.
    -- tick, draw / object.read
    entity: (object: ObjectRef) -> (EntityRef?, Error?),
    -- Read the current attachment parent or nil.
    -- tick, draw / object.read
    parent: (object: ObjectRef) -> (EntityRef?, Error?),
    -- Uniform visual scale 0.25–4 for non-colliding static props. Collision dimensions never change.
    -- tick / object.write
    scale: (object: ObjectRef, factor: number) -> (Task<Lease>?, Error?),
    -- Create one prop in clear space within 150 m. Maximum 48 live props per mod.
    -- tick / object.spawn
    spawn: (spec: ObjectSpawn) -> (Task<ObjectRef>?, Error?),
}
export type ParticleAPI = {
    -- Loop on an owned target or the local character at the given local pose. A missing socket fails.
    -- tick / particle.play
    attach: (effect: string, target: EntityRef, attachment: Attachment, style: ParticleStyle?) -> (Task<Lease>?, Error?),
    -- Start a one-shot effect within 100 m. Maximum eight bursts per second.
    -- tick / particle.play
    burst: (effect: string, pose: Pose, style: ParticleStyle?) -> (Task<boolean>?, Error?),
    -- Start a loopable effect within 100 m. Maximum eight loops per mod including attached effects.
    -- tick / particle.play
    loop: (effect: string, pose: Pose, style: ParticleStyle?) -> (Task<Lease>?, Error?),
    -- Replace the style of a running loop, keeping its current placement.
    -- tick / particle.play
    update: (effect: Lease, style: ParticleStyle) -> (Task<boolean>?, Error?),
}
export type PedAPI = {
    -- Apply 1–16 compatible items atomically, one per slot. Stream missing clothing before publication.
    -- tick / ped.write
    dress: (ped: PedRef, pieces: {OutfitChoice}) -> (Task<Lease>?, Error?),
    -- Convert to a common reference without changing identity.
    -- tick, draw / ped.read
    entity: (ped: PedRef) -> (EntityRef?, Error?),
    -- Restore 1–100000 points up to maximum or fill when omitted. Cannot resurrect.
    -- tick / ped.write
    heal: (ped: PedRef, points: number?) -> (Task<boolean>?, Error?),
    -- Read whether physics currently controls the character.
    -- tick, draw / ped.read
    isRagdoll: (ped: PedRef) -> (boolean?, Error?),
    -- Read public clothing items in stable slot order. Unknown items are omitted.
    -- tick, draw / ped.read
    outfit: (ped: PedRef) -> ({OutfitChoice}?, Error?),
    -- Suppress ordinary damage for this character.
    -- tick / ped.write
    protect: (ped: PedRef) -> (Task<Lease>?, Error?),
    -- Request a fall for 100–5000 ms on an unseated character. Complete when physics takes over.
    -- tick / ped.write
    ragdoll: (ped: PedRef, durationMs: number) -> (Task<boolean>?, Error?),
    -- Read the confirmed seat index or nil. Driver is zero.
    -- tick, draw / ped.read
    seat: (ped: PedRef) -> (number?, Error?),
    -- Stream a model and create a character on clear walkable ground within 150 m. Maximum 12 live per mod.
    -- tick / ped.spawn
    spawn: (spec: PedSpawn) -> (Task<PedRef>?, Error?),
    -- Read the occupied vehicle, or nil on foot or while changing seats.
    -- tick, draw / ped.read
    vehicle: (ped: PedRef) -> (VehicleRef?, Error?),
    -- Read health and any available armour data in points.
    -- tick, draw / ped.read
    vitals: (ped: PedRef) -> (VitalStats?, Error?),
}
export type PhysicsAPI = {
    -- Apply up to 10000 N for 1–3000 ms. Acceleration is capped at 20 m/s². Default world.
    -- tick / physics.write
    force: (entity: EntityRef, force: Vec3, durationMs: number, space: ForceSpace?) -> (Task<Lease>?, Error?),
    -- Hold the current pose temporarily. Restore prior mobility without replaying saved velocity.
    -- tick / physics.write
    freeze: (entity: EntityRef) -> (Task<Lease>?, Error?),
    -- Set gravity multiplier 0–2 on one supported physical body.
    -- tick / physics.write
    gravity: (entity: EntityRef, scale: number) -> (Task<Lease>?, Error?),
    -- Apply a centre-of-mass impulse in N·s. Maximum magnitude 10000 and predicted speed change 15 m/s. Default world.
    -- tick / physics.write
    impulse: (entity: EntityRef, impulse: Vec3, space: ForceSpace?) -> (Task<boolean>?, Error?),
    -- Read kilograms or nil for non-physical or unsupported entities.
    -- tick, draw / physics.read
    mass: (entity: EntityRef) -> (number?, Error?),
    -- Read motion and contact from the latest completed simulation step.
    -- tick, draw / physics.read
    motion: (entity: EntityRef) -> (MotionState?, Error?),
    -- Set world velocity once. Maximum magnitude 60 m/s.
    -- tick / physics.write
    setVelocity: (entity: EntityRef, velocity: Vec3) -> (Task<boolean>?, Error?),
}
export type PlayerAPI = {
    -- End the current ordinary pursuit and clear its visible stars. Protected story pursuits are refused.
    -- tick / player.wanted
    clearPursuit: () -> (Task<boolean>?, Error?),
    -- Enter a free seat of a mod-owned vehicle within 15 m, default driver 0. Check seat and occupancy again on arrival.
    -- tick / player.seat
    enter: (vehicle: VehicleRef, seat: number?) -> (Task<boolean>?, Error?),
    -- True only while ordinary character controls are available. This is a snapshot, not an execution guarantee.
    -- tick, draw / player.read
    hasControl: () -> (boolean?, Error?),
    -- Restore 1–100000 health points or fill to the current maximum when omitted. Never resurrect.
    -- tick / player.health
    heal: (points: number?) -> (Task<boolean>?, Error?),
    -- Suppress ordinary damage until release. Scripted story failures and transitions remain authoritative.
    -- tick / player.protect
    invincible: () -> (Task<Lease>?, Error?),
    -- Exit a stopped vehicle onto verified walkable ground. No ejection or midair exit.
    -- tick / player.seat
    leaveVehicle: () -> (Task<boolean>?, Error?),
    -- Cap new pursuit levels at 0 through the current story maximum. Does not erase existing pursuit history.
    -- tick / player.wanted
    limitWanted: (maximum: number) -> (Task<Lease>?, Error?),
    -- Return the active character or nil while unavailable.
    -- tick, draw / player.read
    ped: () -> (PedRef?, Error?),
    -- Read the current character position in metres, including while seated.
    -- tick, draw / player.read
    position: () -> (Vec3?, Error?),
    -- Read the current pursuit state or nil when no character is active.
    -- tick, draw / player.read
    pursuit: () -> (PursuitState?, Error?),
    -- Restore 1–100000 armour points, capped at the equipped maximum. Omit to fill. No armour is granted.
    -- tick / player.health
    restoreArmour: (points: number?) -> (Task<boolean>?, Error?),
    -- Block 1–5 distinct gameplay groups for 1–10000 ms or until release, whichever comes first.
    -- tick / player.control
    restrict: (controls: {PlayerControl}, durationMs: number) -> (Task<Lease>?, Error?),
    -- Return the occupied seat index, zero for driver, or nil on foot or in transit.
    -- tick, draw / player.read
    seat: () -> (number?, Error?),
    -- Prevent new ordinary ragdolls until release. Existing falls are unaffected.
    -- tick / player.protect
    suppressRagdoll: () -> (Task<Lease>?, Error?),
    -- Move to a verified dry floor near the supplied coordinates. Reject unsafe destinations, passenger seats and occupied passenger cabins.
    -- tick / player.teleport
    teleport: (position: Vec3, options: TeleportOptions?) -> (Task<boolean>?, Error?),
    -- Travel to dry ground at the current waypoint within 2500 ms. Include a vehicle only when driving. Recheck the marker and occupant before moving.
    -- tick / player.teleport
    teleportToWaypoint: () -> (Task<boolean>?, Error?),
    -- Return the vehicle occupied in the latest snapshot. Nil means no confirmed seat.
    -- tick, draw / player.read
    vehicle: () -> (VehicleRef?, Error?),
    -- Read local health and any available armour data. Returns nil without a usable sample.
    -- tick, draw / player.read
    vitals: () -> (VitalStats?, Error?),
}
export type RouteAPI = {
    -- Compute a route with 0–8 ordered intermediate stops. Default driving. Total straight-line legs must not exceed 20000 m.
    -- tick / route.plan
    plan: (origin: Vec3, destination: Vec3, mode: RouteMode?, via: {Vec3}?) -> (Task<RoutePlan>?, Error?),
    -- Read progress against the owned route from the latest position snapshot.
    -- tick, draw / route.display
    progress: (route: Lease) -> (RouteProgress?, Error?),
    -- Recalculate from the player through remaining stops to the original destination. Keep the prior route on failure.
    -- tick / route.display
    reroute: (route: Lease) -> (Task<boolean>?, Error?),
    -- Display one verified route in the navigation layer. Use the host accent by default. Never overwrite an active story route.
    -- tick / route.display
    show: (plan: RoutePlan, color: Color?) -> (Task<Lease>?, Error?),
}
export type SDKAPI = {
    -- True only for a currently granted capability in the manifest. Unknown names return false.
    -- start, tick, draw / baseline
    has: (capability: string) -> (boolean?, Error?),
    -- Return lua or luau for this VM.
    -- start, tick, draw / baseline
    language: () -> (string?, Error?),
    -- Return this installed package's public manifest ID.
    -- start, tick, draw, stop / baseline
    modId: () -> (string?, Error?),
    -- Test a public operation such as Vehicle.speed for host support independently of grants. Unknown names return false.
    -- start, tick, draw / baseline
    supports: (operation: string) -> (boolean?, Error?),
    -- Get the negotiated SDK version, not the mod version.
    -- start, tick, draw, stop / baseline
    version: () -> (string?, Error?),
}
export type StorageAPI = {
    -- Read a detached copy of the last committed value. Missing returns nil without error.
    -- start, tick / storage.read
    get: (key: string) -> (Json?, Error?),
    -- List committed keys sorted by ascending ASCII bytes.
    -- start, tick / storage.read
    keys: () -> ({string}?, Error?),
    -- Atomically remove one key. Result false means it was already absent.
    -- tick / storage.write
    remove: (key: string) -> (Task<boolean>?, Error?),
    -- Atomically replace a value up to 64 KiB. Success returns true. Concurrent writes to the same key are refused.
    -- tick / storage.write
    set: (key: string, value: Json) -> (Task<boolean>?, Error?),
}
export type TaskAPI = {
    -- Request cancellation before commit. False means completion or commit already won. Observe the terminal state.
    -- tick, stop / baseline
    cancel: <T>(task: Task<T>) -> (boolean?, Error?),
    -- Consume one terminal result exactly once. Pending returns NOT_READY. Terminal errors propagate the originating operation's error.
    -- tick / baseline
    result: <T>(task: Task<T>) -> (T?, Error?),
    -- Inspect without consuming. The latest 64 completed but unread results are retained per VM.
    -- tick / baseline
    status: <T>(task: Task<T>) -> (TaskState?, Error?),
}
export type TextureAPI = {
    -- Load an 8-bit RGB or RGBA PNG from assets/. Up to 8 MiB per file, 2048 pixels per axis and 16 MiB decoded across 16 textures per mod.
    -- start, tick / graphics.assets
    load: (path: string) -> (Task<TextureRef>?, Error?),
    -- Invalidate an owned image for future requests. Already accepted display lists retain it as needed.
    -- start, tick, stop / graphics.assets
    release: (texture: TextureRef) -> (nil, Error?),
    -- Read the original width and height in pixels of a loaded image.
    -- start, tick, draw / graphics.assets
    size: (texture: TextureRef) -> (TextureSize?, Error?),
}
export type TimerAPI = {
    -- Run once on the first eligible tick after 0 to 86400000 ms. Zero means the next tick.
    -- start, tick / baseline
    after: (ms: number, fn: TimerHandler) -> (Subscription?, Error?),
    -- Repeat every 1 to 86400000 ms. Late intervals run once. Cancel with Events.off.
    -- start, tick / baseline
    every: (ms: number, fn: TimerHandler) -> (Subscription?, Error?),
    -- Monotonic session milliseconds at callback entry. Not wall clock time.
    -- start, tick, draw, stop / baseline
    now: () -> (number?, Error?),
}
export type VehicleAPI = {
    -- Read the vehicle family.
    -- tick, draw / vehicle.read
    class: (vehicle: VehicleRef) -> (VehicleClass?, Error?),
    -- Read normalized condition and operational state.
    -- tick, draw / vehicle.read
    condition: (vehicle: VehicleRef) -> (VehicleCondition?, Error?),
    -- Apply 1–16 distinct compatible customization slots atomically after loading their parts.
    -- tick / vehicle.appearance
    customize: (vehicle: VehicleRef, parts: {VehicleStyle}) -> (Task<Lease>?, Error?),
    -- Temporarily open or close a supported door, zero-based 0–15. Refuse during entry or exit.
    -- tick / vehicle.write
    door: (vehicle: VehicleRef, index: number, open: boolean) -> (Task<Lease>?, Error?),
    -- Read the confirmed driver or nil if unoccupied or driverless.
    -- tick, draw / vehicle.read
    driver: (vehicle: VehicleRef) -> (PedRef?, Error?),
    -- Request an engine state while the vehicle remains operable. Release when the engine fails.
    -- tick / vehicle.write
    engine: (vehicle: VehicleRef, running: boolean) -> (Task<Lease>?, Error?),
    -- Read whether the motor is running. Unsupported on unpowered vehicles.
    -- tick, draw / vehicle.read
    engineRunning: (vehicle: VehicleRef) -> (boolean?, Error?),
    -- Convert to a common reference.
    -- tick, draw / vehicle.read
    entity: (vehicle: VehicleRef) -> (EntityRef?, Error?),
    -- Read current gear, −1 reverse, 0 neutral, positive forward, nil when unavailable.
    -- tick, draw / vehicle.read
    gear: (vehicle: VehicleRef) -> (number?, Error?),
    -- Override headlights on a compatible vehicle.
    -- tick / vehicle.write
    lights: (vehicle: VehicleRef, mode: LightMode) -> (Task<Lease>?, Error?),
    -- Read public body paint or nil for an unpaintable vehicle.
    -- tick, draw / vehicle.read
    paint: (vehicle: VehicleRef) -> (VehiclePaint?, Error?),
    -- Apply a complete temporary body paint to an owned vehicle.
    -- tick / vehicle.appearance
    paintBody: (vehicle: VehicleRef, paint: VehiclePaint) -> (Task<Lease>?, Error?),
    -- Top up a compatible tank to a fraction from 0 to 1, default 1. Never removes existing fuel.
    -- tick / vehicle.write
    refuel: (vehicle: VehicleRef, fraction: number?) -> (Task<boolean>?, Error?),
    -- Repair engine, body and tyres when owned or driven by the local player. Confirm condition after the repair settles. Never refuel.
    -- tick / vehicle.repair
    repair: (vehicle: VehicleRef) -> (Task<boolean>?, Error?),
    -- List known seats in ascending index order, including empty seats.
    -- tick, draw / vehicle.read
    seats: (vehicle: VehicleRef) -> ({VehicleSeat}?, Error?),
    -- Stream, create and confirm an unoccupied road vehicle within 150 m on clear dry ground. Maximum 8 live per mod.
    -- tick / vehicle.spawn
    spawn: (spec: VehicleSpawn) -> (Task<VehicleRef>?, Error?),
    -- Read nonnegative speed in metres per second from the current snapshot.
    -- tick, draw / vehicle.read
    speed: (vehicle: VehicleRef) -> (number?, Error?),
    -- List compatible public variants in stable name order. Unknown slot returns an empty list.
    -- tick, draw / vehicle.read
    styles: (vehicle: VehicleRef, slot: string) -> ({string}?, Error?),
    -- Settle a stationary unoccupied road vehicle on its wheels at the current location. Refuse blocked surfaces.
    -- tick / vehicle.write
    upright: (vehicle: VehicleRef) -> (Task<boolean>?, Error?),
}
export type WorldAPI = {
    -- Advance the story clock by 1–86400 seconds once, with day rollover. Refuse under a clock override.
    -- tick / world.time
    advance: (seconds: number) -> (Task<boolean>?, Error?),
    -- Read the current story clock.
    -- tick, draw / world.read
    clock: () -> (ClockTime?, Error?),
    -- Set story time and optionally hold it. Default running. Release restores the prior clock advanced by ordinary elapsed game time.
    -- tick / world.time
    clockAt: (time: ClockTime, frozen: boolean?) -> (Task<Lease>?, Error?),
    -- Probe vertically downward from the given height. Timeout 100–5000 ms, default 1500. Reports water separately.
    -- tick / world.query
    ground: (position: Vec3, timeoutMs: number?) -> (Task<ProbeResult>?, Error?),
    -- Read streamed public entities in distance order. The query centre must be within 150 m of the player.
    -- tick, draw / world.read
    nearby: (query: SpatialQuery) -> ({EntityRef}?, Error?),
    -- Return the first loaded collision along a bounded segment in the local streamed area.
    -- tick / world.query
    raycast: (query: RayQuery) -> (Task<ProbeResult>?, Error?),
    -- Blend to a supported category over 0–60000 ms, default 1000. Complete when the transition is accepted.
    -- tick / world.weather
    setWeather: (weather: WeatherKind, transitionMs: number?) -> (Task<Lease>?, Error?),
    -- Temporarily scale simulation speed from 0.05 to 1. Host deadlines and callbacks use real time.
    -- tick / world.time
    slowMotion: (scale: number) -> (Task<Lease>?, Error?),
    -- Read the effective simulation speed as a fraction of ordinary speed.
    -- tick, draw / world.read
    timeScale: () -> (number?, Error?),
    -- Read the active map marker or nil. Height is a hint and cannot establish a walkable surface.
    -- tick, draw / world.read
    waypoint: () -> (Vec3?, Error?),
    -- Read current public weather and transition progress.
    -- tick, draw / world.read
    weather: () -> (WeatherState?, Error?),
}
export type SDK = {
    AI: AIAPI,
    Animation: AnimationAPI,
    Audio: AudioAPI,
    Blip: BlipAPI,
    Camera: CameraAPI,
    Catalog: CatalogAPI,
    Color: ColorAPI,
    Debug: DebugAPI,
    Draw: DrawAPI,
    Entity: EntityAPI,
    Events: EventsAPI,
    Font: FontAPI,
    Graphics: GraphicsAPI,
    HUD: HUDAPI,
    Input: InputAPI,
    Inventory: InventoryAPI,
    Layout: LayoutAPI,
    Lease: LeaseAPI,
    Math: MathAPI,
    Native: NativeAPI,
    Object: ObjectAPI,
    Particle: ParticleAPI,
    Ped: PedAPI,
    Physics: PhysicsAPI,
    Player: PlayerAPI,
    Route: RouteAPI,
    SDK: SDKAPI,
    Storage: StorageAPI,
    Task: TaskAPI,
    Texture: TextureAPI,
    Timer: TimerAPI,
    Vehicle: VehicleAPI,
    World: WorldAPI,
}
return {}
