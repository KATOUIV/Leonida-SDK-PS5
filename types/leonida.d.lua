---@meta "@leonida/sdk"
-- Generated LuaLS declarations. Proposed only. Never package this file.

---Movement intent scheduled by this mod.
---@alias Leonida.AiAction "walk"|"follow"|"wait"|"drive"|"enter"|"leave"|"patrol"

---Finite triple. World positions use metres.
---@class Leonida.Vec3
---@field x number
---@field y number
---@field z number

---Current owned intent. Destination can be absent while following or waiting.
---@class Leonida.AiState
---@field action Leonida.AiAction
---@field destination? Leonida.Vec3
---@field blocked boolean

---Character animation channel. Full body also claims the upper body channel.
---@alias Leonida.AnimationLayer "fullBody"|"upperBody"|"face"

---Public clip name. Defaults fullBody, rate 1, loop false and blend 200 ms. Rate 0.25–2 and blend 0–2000 ms.
---@class Leonida.AnimationSpec
---@field clip string
---@field layer? Leonida.AnimationLayer
---@field rate? number
---@field loop? boolean
---@field blendMs? integer

---Current normalized cycle progress 0–1, clip identifier, rate and looping state.
---@class Leonida.AnimationState
---@field clip string
---@field progress number
---@field rate number
---@field looping boolean

---Public content groups announced by the host. A name is a logical identifier, never an address or a file path.
---@alias Leonida.AssetKind "ped"|"vehicle"|"object"|"animation"|"audio"|"particle"|"blip"|"item"|"outfit"

---Public content metadata for this host profile. Use id in matching fields and label only for presentation.
---@class Leonida.AssetInfo
---@field kind Leonida.AssetKind
---@field id string
---@field label string
---@field tags string[]

---Parent-local pose in metres and degrees. Optional public socket name, default parent origin.
---@class Leonida.Attachment
---@field offset Leonida.Vec3
---@field rotation Leonida.Vec3
---@field socket? string

---Volume 0–1, default 0.7. Pitch multiplier 0.5–2, default 1. Spatial radius 1–100 m, default 25.
---@class Leonida.AudioOptions
---@field volume? number
---@field pitch? number
---@field radius? number

---Portable map marker symbols.
---@alias Leonida.BlipIcon "pin"|"car"|"character"|"shop"|"flag"|"star"|"circle"

---Straight RGBA channels, 0 to 255 inclusive.
---@class Leonida.Color
---@field r integer
---@field g integer
---@field b integer
---@field a integer

---Plain label of 1–48 characters. Scale 0.5–2, default 1. Nearby only defaults to false. Optional sprite selects blip.0001 through blip.1609. Keep icon for previews.
---@class Leonida.BlipStyle
---@field icon Leonida.BlipIcon
---@field sprite? string
---@field label string
---@field color Leonida.Color
---@field scale? number
---@field nearbyOnly? boolean

---Axis-aligned local bounding box in metres relative to the entity origin.
---@class Leonida.Bounds3
---@field minimum Leonida.Vec3
---@field maximum Leonida.Vec3

---World position in metres and Euler rotation in degrees. Rotation components are pitch, roll and heading.
---@class Leonida.Pose
---@field position Leonida.Vec3
---@field rotation Leonida.Vec3

---Camera world pose and vertical field of view from 20 to 100 degrees.
---@class Leonida.CameraView
---@field pose Leonida.Pose
---@field fov number

---Absolute offset from path start in milliseconds, 0–60000.
---@class Leonida.CameraKey
---@field view Leonida.CameraView
---@field timeMs integer

---Finite pair. Drawing uses reference points.
---@class Leonida.Vec2
---@field x number
---@field y number

---Normalized viewport position, top-left origin, positive depth in metres and a viewport inclusion flag.
---@class Leonida.CameraProjection
---@field point Leonida.Vec2
---@field depth number
---@field inside boolean

---World ray from the active view with a unit direction.
---@class Leonida.CameraRay
---@field origin Leonida.Vec3
---@field direction Leonida.Vec3

---Page of up to 32 entries in stable id order. Missing nextCursor means the last page.
---@class Leonida.CatalogPage
---@field items Leonida.AssetInfo[]
---@field nextCursor? string

---24-hour local story time. Hour 0–23, minute and second 0–59.
---@class Leonida.ClockTime
---@field hour integer
---@field minute integer
---@field second integer

---Elapsed seconds, monotonic milliseconds, width and height in 1080p reference points.
---@class Leonida.Frame
---@field delta number
---@field time number
---@field width integer
---@field height integer

---Build a fresh display list for the current frame.
---@alias Leonida.DrawHandler fun(frame: Leonida.Frame)

---Counts already used by this mod in the current draw pass. Depth is the current callback's saved state count.
---@class Leonida.DrawUsage
---@field commands integer
---@field glyphs integer
---@field points integer
---@field measurements integer
---@field depth integer

---Public entity family. Each live reference has exactly one kind.
---@alias Leonida.EntityKind "ped"|"vehicle"|"object"

---Common world reference. Obtain it from a typed reference or a spatial query. Conversion preserves ownership and identity.
---@class Leonida.EntityRef

---Stable machine value. See the profile for recovery.
---@alias Leonida.ErrorCode "INVALID_ARGUMENT"|"WRONG_PHASE"|"UNSUPPORTED"|"DENIED"|"NOT_READY"|"STALE_HANDLE"|"NOT_FOUND"|"NOT_OWNED"|"LIMIT"|"BUSY"|"CANCELLED"|"TIMEOUT"|"CONFLICT"|"IO"|"INTERNAL"

---Public error. Branch on code, never parse the message. Operation is a dotted API name.
---@class Leonida.Error
---@field code Leonida.ErrorCode
---@field message string
---@field operation string
---@field retryable boolean

---Both default to false. With the menu controls extension, capture reserves D-pad, Cross and Circle for a visible focused panel. Sounds enable navigation, adjust, select and back clicks. Older hosts ignore both options.
---@class Leonida.FocusOptions
---@field capture? boolean
---@field sounds? boolean

---Owned immutable typeface returned by Font.load. Omit TextStyle.font to use the built-in face.
---@class Leonida.FontRef

---Use world axes or the body axes at commit.
---@alias Leonida.ForceSpace "world"|"localAxes"

---Interpolation direction in local coordinates, left to right or top to bottom.
---@alias Leonida.GradientAxis "horizontal"|"vertical"

---Optional story HUD elements. Protected prompts and accessibility indicators cannot be hidden.
---@alias Leonida.HudPart "radar"|"speedometer"|"reticle"

---Public inventory categories excluding progress, currency and story keys.
---@alias Leonida.ItemCategory "tool"|"consumable"|"equipment"|"accessory"

---Visible total count, portion still on loan from this mod and current equipped state.
---@class Leonida.InventoryEntry
---@field item string
---@field category Leonida.ItemCategory
---@field count integer
---@field loaned integer
---@field equipped boolean

---A boolean, finite number, UTF-8 string, dense list or string-keyed object composed of the same values. No null or cycles.
---@alias Leonida.Json string|number|boolean|Leonida.Json[]|table<string, Leonida.Json>

---Owned reversible change. Releasing it restores the prior state only if this mod still owns that change.
---@class Leonida.Lease

---Headlight setting for compatible vehicles.
---@alias Leonida.LightMode "automatic"|"off"|"low"|"high"

---World velocity in m/s, angular velocity in degrees/s, ground contact and submerged fraction 0–1.
---@class Leonida.MotionState
---@field velocity Leonida.Vec3
---@field angularVelocity Leonida.Vec3
---@field grounded boolean
---@field submerged number

---Reviewed public alias to an existing SDK operation. Its presence does not confer permission to call that operation.
---@class Leonida.NativeInfo
---@field name string
---@field operation string
---@field capability? string
---@field since string

---Display treatment for attributed messages.
---@alias Leonida.NoticeTone "info"|"success"|"warning"

---Generation-checked world prop. Map geometry is excluded.
---@class Leonida.ObjectRef

---Public prop model and requested world pose. Static by default. Dynamic requires a physics-capable model.
---@class Leonida.ObjectSpawn
---@field model string
---@field pose Leonida.Pose
---@field dynamic? boolean

---Compatible public clothing slot and item. Tint index 0–31, default 0.
---@class Leonida.OutfitChoice
---@field slot string
---@field item string
---@field tint? integer

---Physical controller buttons. The touchpad reports a click only. Triggers use a digital threshold with hysteresis.
---@alias Leonida.PadButton "cross"|"circle"|"square"|"triangle"|"dpadUp"|"dpadRight"|"dpadDown"|"dpadLeft"|"l1"|"r1"|"l2"|"r2"|"l3"|"r3"|"touchpad"

---Analog stick. Positive axes point right and down.
---@alias Leonida.PadStick "left"|"right"

---Analog trigger with normalized travel.
---@alias Leonida.PadTrigger "l2"|"r2"

---Scale 0.1–3, intensity 0–1, defaults 1. Optional tint only for colourable effects.
---@class Leonida.ParticleStyle
---@field scale? number
---@field tint? Leonida.Color
---@field intensity? number

---Generation-checked character in the streamed world, including the local character.
---@class Leonida.PedRef

---Public character model and ground point. Heading defaults to 0 degrees.
---@class Leonida.PedSpawn
---@field model string
---@field position Leonida.Vec3
---@field heading? number

---Gameplay control group. System, pause and mod management controls cannot be blocked.
---@alias Leonida.PlayerControl "movement"|"attack"|"enterVehicle"|"jump"|"sprint"

---World contact in metres with unit surface normal and an optional public entity. Static geometry has no entity.
---@class Leonida.SurfaceHit
---@field point Leonida.Vec3
---@field normal Leonida.Vec3
---@field water boolean
---@field entity? Leonida.EntityRef

---A completed query. Missing hit means the loaded region contained no matching surface.
---@class Leonida.ProbeResult
---@field hit? Leonida.SurfaceHit

---Level and maximum are nonnegative star counts. Active and searching are absent without separate observations. Never infer them from the stars.
---@class Leonida.PursuitState
---@field level integer
---@field maximum integer
---@field active? boolean
---@field searching? boolean

---Segment of length 0.01–200 m. Optional entity to skip, water excluded by default.
---@class Leonida.RayQuery
---@field origin Leonida.Vec3
---@field target Leonida.Vec3
---@field ignore? Leonida.EntityRef
---@field includeWater? boolean

---Upper left corner and nonnegative dimensions in reference points.
---@class Leonida.Rect
---@field x number
---@field y number
---@field width number
---@field height number

---Navigation profile for a planned path.
---@alias Leonida.RouteMode "walking"|"driving"

---Immutable public polyline with 2–256 points. Total distance in metres and approximate duration in milliseconds.
---@class Leonida.RoutePlan
---@field mode Leonida.RouteMode
---@field points Leonida.Vec3[]
---@field distance number
---@field durationMs integer

---One-based next point, estimated remaining metres and status. At arrival the index is the final point.
---@class Leonida.RouteProgress
---@field nextIndex integer
---@field remaining number
---@field offRoute boolean
---@field arrived boolean

---Radius 0.1–150 m. Default all kinds, nearest 32, ownedOnly false. Maximum 64 results.
---@class Leonida.SpatialQuery
---@field origin Leonida.Vec3
---@field radius number
---@field kind? Leonida.EntityKind
---@field limit? integer
---@field ownedOnly? boolean

---Called once after successful entry evaluation.
---@alias Leonida.StartHandler fun()

---Best effort. Reason is stopped, reload, fault, session or shutdown.
---@alias Leonida.StopHandler fun(reason: string)

---An event or timer registration local to this generation.
---@class Leonida.Subscription

---Task<T> represents a pending or retained typed result. Only the creating VM may consume it.
---@class Leonida.Task<T>

---A terminal state cannot transition again.
---@alias Leonida.TaskState "pending"|"succeeded"|"failed"|"cancelled"

---Heading in degrees, default preserve. Take the driven vehicle by default. Timeout 250–10000 ms, default 2500. False requires being on foot.
---@class Leonida.TeleportOptions
---@field heading? number
---@field takeVehicle? boolean
---@field timeoutMs? integer

---Horizontal anchor on each line. Vertical anchor is always the top of the first line box.
---@alias Leonida.TextAlign "left"|"center"|"right"

---Maximum retained line width, total line box height and first baseline offset in local points, line count, glyph charge and whether content was omitted.
---@class Leonida.TextMetrics
---@field width number
---@field height number
---@field baseline number
---@field lines integer
---@field glyphs integer
---@field truncated boolean

---Clip at the width limit, fit a trailing ellipsis, or continue on the next line.
---@alias Leonida.TextOverflow "clip"|"ellipsis"|"wrap"

---Built-in face at 24 points, left aligned. Width is unlimited unless specified. Overflow defaults to clip. Line height defaults to 1.25 times size. At most 32 lines.
---@class Leonida.TextStyle
---@field font? Leonida.FontRef
---@field size? number
---@field align? Leonida.TextAlign
---@field maxWidth? number
---@field overflow? Leonida.TextOverflow
---@field maxLines? integer
---@field lineHeight? number

---Owned immutable image returned by Texture.load. Valid until released or the mod stops.
---@class Leonida.TextureRef

---Source dimensions in whole pixels, independent of the screen and transform.
---@class Leonida.TextureSize
---@field width integer
---@field height integer

---Elapsed seconds since last simulation callback, monotonic milliseconds and increasing snapshot number.
---@class Leonida.Tick
---@field delta number
---@field time number
---@field sequence integer

---Called once per new simulation snapshot.
---@alias Leonida.TickHandler fun(tick: Leonida.Tick)

---Called in tick phase. Missed intervals coalesce.
---@alias Leonida.TimerHandler fun(tick: Leonida.Tick)

---Walking speed 0.5–6 m/s, default 1.5. Driving speed 1–30 m/s, default 12. Arrival radius 0.5–10 m, default 2. Timeout 1000–60000 ms, default 20000.
---@class Leonida.TravelOptions
---@field speed? number
---@field radius? number
---@field timeoutMs? integer

---Broad display class. Availability of a class does not permit spawning it.
---@alias Leonida.VehicleClass "car"|"motorcycle"|"bicycle"|"truck"|"boat"|"aircraft"|"trailer"|"other"

---Body, engine and fuel use normalized fractions from 0 to 1. Missing systems are absent.
---@class Leonida.VehicleCondition
---@field body number
---@field engine? number
---@field fuel? number
---@field driveable boolean

---Opaque body paints. Secondary defaults to primary. Gloss 0–1, default preserve.
---@class Leonida.VehiclePaint
---@field primary Leonida.Color
---@field secondary? Leonida.Color
---@field gloss? number

---Generation-checked vehicle in the streamed world.
---@class Leonida.VehicleRef

---Zero-based logical index. An empty reserved seat has no occupant and is unavailable.
---@class Leonida.VehicleSeat
---@field index integer
---@field occupant? Leonida.PedRef
---@field available boolean

---Public road vehicle model and intended surface point. Heading defaults to 0 degrees. Spawn does not automatically seat anyone.
---@class Leonida.VehicleSpawn
---@field model string
---@field position Leonida.Vec3
---@field heading? number

---Public compatible part variant in one public customization slot.
---@class Leonida.VehicleStyle
---@field slot string
---@field variant string

---Current and maximum health in character points. Armour fields are absent together when unobserved. Zero is a measured value.
---@class Leonida.VitalStats
---@field health integer
---@field maxHealth integer
---@field armour? integer
---@field maxArmour? integer
---@field alive boolean

---Normalized weather categories. Other is read-only.
---@alias Leonida.WeatherKind "clear"|"cloudy"|"overcast"|"rain"|"storm"|"fog"|"other"

---Current category and optional transition destination. Blend and rain intensity are fractions 0–1.
---@class Leonida.WeatherState
---@field current Leonida.WeatherKind
---@field next? Leonida.WeatherKind
---@field blend number
---@field rain number

---@class Leonida.API
---@field AI Leonida.AIAPI
---@field Animation Leonida.AnimationAPI
---@field Audio Leonida.AudioAPI
---@field Blip Leonida.BlipAPI
---@field Camera Leonida.CameraAPI
---@field Catalog Leonida.CatalogAPI
---@field Color Leonida.ColorAPI
---@field Debug Leonida.DebugAPI
---@field Draw Leonida.DrawAPI
---@field Entity Leonida.EntityAPI
---@field Events Leonida.EventsAPI
---@field Font Leonida.FontAPI
---@field Graphics Leonida.GraphicsAPI
---@field HUD Leonida.HUDAPI
---@field Input Leonida.InputAPI
---@field Inventory Leonida.InventoryAPI
---@field Layout Leonida.LayoutAPI
---@field Lease Leonida.LeaseAPI
---@field Math Leonida.MathAPI
---@field Native Leonida.NativeAPI
---@field Object Leonida.ObjectAPI
---@field Particle Leonida.ParticleAPI
---@field Ped Leonida.PedAPI
---@field Physics Leonida.PhysicsAPI
---@field Player Leonida.PlayerAPI
---@field Route Leonida.RouteAPI
---@field SDK Leonida.SDKAPI
---@field Storage Leonida.StorageAPI
---@field Task Leonida.TaskAPI
---@field Texture Leonida.TextureAPI
---@field Timer Leonida.TimerAPI
---@field Vehicle Leonida.VehicleAPI
---@field World Leonida.WorldAPI
local L = {}

---One movement directive per owned character. Never redirects ambient crowds, mission actors or the player.
---@class Leonida.AIAPI
L.AI = {}

---Drive an owned vehicle already occupied as driver along public roads. Refuse player passengers. Complete on arrival.
---tick / ai.command
---@param ped Leonida.PedRef
---@param destination Leonida.Vec3
---@param options? Leonida.TravelOptions
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.AI.driveTo(ped, destination, options) end

---Walk to and enter a free zero-based seat of an owned vehicle within 15 m. Never replace an occupant.
---tick / ai.command
---@param ped Leonida.PedRef
---@param vehicle Leonida.VehicleRef
---@param seat integer
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.AI.enter(ped, vehicle, seat) end

---Follow the local character or another owned character on foot at 1–15 m, default 3. Refuse cycles.
---tick / ai.command
---@param ped Leonida.PedRef
---@param target Leonida.PedRef
---@param distance? number
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.AI.follow(ped, target, distance) end

---Exit a stopped owned vehicle when safe ground is available.
---tick / ai.command
---@param ped Leonida.PedRef
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.AI.leave(ped) end

---Walk a loop through 2–16 reachable local points. Speed 0.5–6 m/s, default 1.5. Stop on lost navigation.
---tick / ai.command
---@param ped Leonida.PedRef
---@param points Leonida.Vec3[]
---@param speed? number
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.AI.patrol(ped, points, speed) end

---Read the calling mod’s current intent or nil if idle.
---tick, draw / ai.read
---@param ped Leonida.PedRef
---@return Leonida.AiState? value
---@return Leonida.Error? err
function L.AI.state(ped) end

---Wait at the current position for 100–60000 ms or until released.
---tick / ai.command
---@param ped Leonida.PedRef
---@param durationMs integer
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.AI.waitAt(ped, durationMs) end

---Walk to a destination reachable on foot within the local 150 m area. Complete on arrival.
---tick / ai.command
---@param ped Leonida.PedRef
---@param destination Leonida.Vec3
---@param options? Leonida.TravelOptions
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.AI.walkTo(ped, destination, options) end

---Interruptible animation playback. A lease ends automatically when playback finishes.
---@class Leonida.AnimationAPI
L.Animation = {}

---Read the current public animation on a layer, or nil when unknown.
---tick, draw / animation.read
---@param ped Leonida.PedRef
---@param layer Leonida.AnimationLayer
---@return Leonida.AnimationState? value
---@return Leonida.Error? err
function L.Animation.current(ped, layer) end

---Load a compatible clip and start playback on an owned character. Root motion is disabled.
---tick / animation.play
---@param ped Leonida.PedRef
---@param spec Leonida.AnimationSpec
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Animation.play(ped, spec) end

---Play on the unseated local character. Ordinary movement or entering a vehicle cancels playback.
---tick / animation.player
---@param spec Leonida.AnimationSpec
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Animation.playLocal(spec) end

---Seek an owned non-player clip to normalized progress 0–1. Require its active playback lease.
---tick / animation.play
---@param playback Leonida.Lease
---@param progress number
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Animation.seek(playback, progress) end

---Public sound effects. Playback follows player mute and volume settings.
---@class Leonida.AudioAPI
L.Audio = {}

---Fade an owned loop to volume 0–1 over 0–5000 ms. Complete after the fade. Zero leaves the lease active.
---tick / audio.play
---@param loop Leonida.Lease
---@param volume number
---@param durationMs integer
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Audio.fade(loop, volume, durationMs) end

---Loop a cue on the local character or an owned target while it remains streamed.
---tick / audio.play
---@param cue string
---@param target Leonida.EntityRef
---@param options? Leonida.AudioOptions
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Audio.follow(cue, target, options) end

---Loop a loopable cue at a fixed point within 100 m until released.
---tick / audio.play
---@param cue string
---@param position Leonida.Vec3
---@param options? Leonida.AudioOptions
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Audio.loopAt(cue, position, options) end

---Play a non-spatial one-shot cue. Complete at accepted start. Radius must be absent.
---tick / audio.play
---@param cue string
---@param options? Leonida.AudioOptions
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Audio.play(cue, options) end

---Play a positional cue within 100 m. Maximum eight concurrent one-shots.
---tick / audio.play
---@param cue string
---@param position Leonida.Vec3
---@param options? Leonida.AudioOptions
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Audio.playAt(cue, position, options) end

---Map markers live for the lifetime of their leases.
---@class Leonida.BlipAPI
L.Blip = {}

---Move a fixed marker owned by this mod. Tracked markers follow their target.
---tick / blip.write
---@param marker Leonida.Lease
---@param position Leonida.Vec3
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Blip.move(marker, position) end

---Place one marker at world coordinates. Maximum 24 per mod including tracked markers.
---tick / blip.write
---@param position Leonida.Vec3
---@param style Leonida.BlipStyle
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Blip.place(position, style) end

---Replace an owned marker style atomically.
---tick / blip.write
---@param marker Leonida.Lease
---@param style Leonida.BlipStyle
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Blip.restyle(marker, style) end

---Track a public streamed entity until the target is lost or the marker is released.
---tick / blip.write
---@param target Leonida.EntityRef
---@param style Leonida.BlipStyle
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Blip.track(target, style) end

---Snapshot projection and one interruptible scripted view.
---@class Leonida.CameraAPI
L.Camera = {}

---Take the camera at a clear position within 100 m of the player. Blend 0–3000 ms, default 300.
---tick / camera.control
---@param view Leonida.CameraView
---@param blendMs? integer
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Camera.activate(view, blendMs) end

---Follow the player or an owned entity. Local offset length 0.5–25 m, FOV 20–100 degrees, default 60.
---tick / camera.control
---@param target Leonida.EntityRef
---@param offset Leonida.Vec3
---@param fov? number
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Camera.follow(target, offset, fov) end

---Play 2–32 keyframes at strictly increasing offsets beginning at zero. End the lease after the final key.
---tick / camera.control
---@param keys Leonida.CameraKey[]
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Camera.path(keys) end

---Project into normalized viewport coordinates. Return nil behind the near plane. Does not test occlusion.
---tick, draw / camera.read
---@param position Leonida.Vec3
---@return Leonida.CameraProjection? value
---@return Leonida.Error? err
function L.Camera.project(position) end

---Convert a normalized point within [0,1]² to a world ray.
---tick, draw / camera.read
---@param point Leonida.Vec2
---@return Leonida.CameraRay? value
---@return Leonida.Error? err
function L.Camera.ray(point) end

---Retarget a fixed camera lease over 0–3000 ms, default zero. Complete when accepted.
---tick / camera.control
---@param camera Leonida.Lease
---@param view Leonida.CameraView
---@param blendMs? integer
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Camera.update(camera, view, blendMs) end

---Read the active camera including any committed blend.
---tick, draw / camera.read
---@return Leonida.CameraView? value
---@return Leonida.Error? err
function L.Camera.view() end

---Discover compatible game content by public name. Results are immutable metadata for the selected host profile.
---@class Leonida.CatalogAPI
L.Catalog = {}

---Filter public IDs by an optional case-sensitive prefix of at most 64 bytes. A cursor must match this query and generation.
---start, tick / baseline
---@param kind Leonida.AssetKind
---@param prefix? string
---@param cursor? string
---@return Leonida.CatalogPage? value
---@return Leonida.Error? err
function L.Catalog.browse(kind, prefix, cursor) end

---Return the exact public ID if this profile offers it. Missing entries are ordinary absence.
---start, tick / baseline
---@param kind Leonida.AssetKind
---@param id string
---@return Leonida.AssetInfo? value
---@return Leonida.Error? err
function L.Catalog.find(kind, id) end

---Pure helpers for straight-alpha sRGB colors with integer channels in 0..255.
---@class Leonida.ColorAPI
L.Color = {}

---Parse exactly #RRGGBB or #RRGGBBAA, case insensitive. Omitted alpha is 255.
---start, tick, draw, stop / baseline
---@param value string
---@return Leonida.Color? value
---@return Leonida.Error? err
function L.Color.hex(value) end

---Interpolate all four byte channels at t in 0..1. Round halves up.
---start, tick, draw, stop / baseline
---@param a Leonida.Color
---@param b Leonida.Color
---@param t number
---@return Leonida.Color? value
---@return Leonida.Error? err
function L.Color.lerp(a, b, t) end

---Build a color from byte channels. Alpha defaults to 255. Values outside 0..255 fail.
---start, tick, draw, stop / baseline
---@param r integer
---@param g integer
---@param b integer
---@param a? integer
---@return Leonida.Color? value
---@return Leonida.Error? err
function L.Color.rgba(r, g, b, a) end

---Return a copy with alpha replaced by a byte in 0..255.
---start, tick, draw, stop / baseline
---@param color Leonida.Color
---@param alpha integer
---@return Leonida.Color? value
---@return Leonida.Error? err
function L.Color.withAlpha(color, alpha) end

---Bounded local diagnostics labelled with the mod ID and phase. Never include personal data.
---@class Leonida.DebugAPI
L.Debug = {}

---Append a UTF-8 message up to 512 bytes. At most ten accepted messages per second across levels.
---start, tick, draw, stop / baseline
---@param message string
---@return nil value
---@return Leonida.Error? err
function L.Debug.log(message) end

---Record a recoverable warning in the same budget.
---start, tick, draw, stop / baseline
---@param message string
---@return nil value
---@return Leonida.Error? err
function L.Debug.warn(message) end

---Immediate 2D commands for a single draw callback. Each callback begins with clean state. Coordinates and lengths use logical points.
---@class Leonida.DrawAPI
L.Draw = {}

---Stroke a circular arc from the positive X axis. Positive sweep is clockwise. Use a sweep of up to 360 degrees in either direction and a positive width up to twice the radius, default 1.
---draw / graphics.draw
---@param center Leonida.Vec2
---@param radius number
---@param startDegrees number
---@param sweepDegrees number
---@param color Leonida.Color
---@param width? number
---@return nil value
---@return Leonida.Error? err
function L.Draw.arc(center, radius, startDegrees, sweepDegrees, color, width) end

---Draw a static HUD symbol at center. Use blip.0001 through blip.1609. Dynamic and unknown entries return UNSUPPORTED. Size must be 8 to 256 points both before and after scaling. Costs one command and four geometry points. No rotation or partial clipping. Desktop previews substitute labels.
---draw / graphics.draw
---@param sprite string
---@param center Leonida.Vec2
---@param size number
---@return nil value
---@return Leonida.Error? err
function L.Draw.blip(sprite, center, size) end

---Draw a controller glyph at center. Size must be 8 to 256 points both before and after scaling. Costs one command and four geometry points. No rotation or partial clipping. Desktop previews use vector controller icons.
---draw / graphics.draw
---@param button Leonida.PadButton
---@param center Leonida.Vec2
---@param size number
---@return nil value
---@return Leonida.Error? err
function L.Draw.button(button, center, size) end

---Fill a circle with a positive radius.
---draw / graphics.draw
---@param center Leonida.Vec2
---@param radius number
---@param color Leonida.Color
---@return nil value
---@return Leonida.Error? err
function L.Draw.circle(center, radius, color) end

---Intersect the current clip with the transformed local rectangle. Later transforms do not move this clip. Restore with pop.
---draw / graphics.draw
---@param bounds Leonida.Rect
---@return nil value
---@return Leonida.Error? err
function L.Draw.clip(bounds) end

---Fill a rectangle with two interpolated colors. Default direction is vertical.
---draw / graphics.draw
---@param rect Leonida.Rect
---@param first Leonida.Color
---@param last Leonida.Color
---@param axis? Leonida.GradientAxis
---@return nil value
---@return Leonida.Error? err
function L.Draw.gradient(rect, first, last, axis) end

---Stretch a loaded image into bounds. Default tint is opaque white. Source defaults to the whole image and uses integer pixel edges.
---draw / graphics.draw
---@param texture Leonida.TextureRef
---@param bounds Leonida.Rect
---@param tint? Leonida.Color
---@param source? Leonida.Rect
---@return nil value
---@return Leonida.Error? err
function L.Draw.image(texture, bounds, tint, source) end

---Set the local layer for subsequent commands in -128..127. Lower layers draw first. Default 0.
---draw / graphics.draw
---@param index integer
---@return nil value
---@return Leonida.Error? err
function L.Draw.layer(index) end

---Draw a segment with flat ends. Width is positive, default 1 point.
---draw / graphics.draw
---@param a Leonida.Vec2
---@param b Leonida.Vec2
---@param color Leonida.Color
---@param width? number
---@return nil value
---@return Leonida.Error? err
function L.Draw.line(a, b, color, width) end

---Replace the current alpha multiplier with a value in 0..1. Default 1.
---draw / graphics.draw
---@param value number
---@return nil value
---@return Leonida.Error? err
function L.Draw.opacity(value) end

---Draw an inside border. Width defaults to 1 point, radius to 0. Both are bounded by half the shorter side.
---draw / graphics.draw
---@param rect Leonida.Rect
---@param color Leonida.Color
---@param width? number
---@param radius? number
---@return nil value
---@return Leonida.Error? err
function L.Draw.outline(rect, color, width, radius) end

---Fill a simple strictly convex polygon of 3..256 distinct vertices in boundary order. The closing edge is implicit.
---draw / graphics.draw
---@param points Leonida.Vec2[]
---@param color Leonida.Color
---@return nil value
---@return Leonida.Error? err
function L.Draw.polygon(points, color) end

---Join 2..256 points with bevel joins. Width defaults to 1 point. Closing requires 3 points and defaults to false.
---draw / graphics.draw
---@param points Leonida.Vec2[]
---@param color Leonida.Color
---@param width? number
---@param closed? boolean
---@return nil value
---@return Leonida.Error? err
function L.Draw.polyline(points, color, width, closed) end

---Restore the last saved state. An empty stack fails without changing state.
---draw / graphics.draw
---@return nil value
---@return Leonida.Error? err
function L.Draw.pop() end

---Save transform, clip, opacity and layer. Up to 16 saved states per callback.
---draw / graphics.draw
---@return nil value
---@return Leonida.Error? err
function L.Draw.push() end

---Fill a rectangle with optional rounded corners. Radius defaults to 0 and cannot exceed half the shorter side.
---draw / graphics.draw
---@param rect Leonida.Rect
---@param color Leonida.Color
---@param radius? number
---@return nil value
---@return Leonida.Error? err
function L.Draw.rect(rect, color, radius) end

---Append a clockwise rotation in degrees about a local point. Pivot defaults to the local origin.
---draw / graphics.draw
---@param degrees number
---@param pivot? Leonida.Vec2
---@return nil value
---@return Leonida.Error? err
function L.Draw.rotate(degrees, pivot) end

---Append a uniform scale about a local point, default origin. The cumulative scale must stay in 1/64..64.
---draw / graphics.draw
---@param factor number
---@param pivot? Leonida.Vec2
---@return nil value
---@return Leonida.Error? err
function L.Draw.scale(factor, pivot) end

---Draw literal UTF-8 at an aligned top anchor using Font.measure layout. Up to 2048 bytes per call.
---draw / graphics.draw
---@param text string
---@param position Leonida.Vec2
---@param color Leonida.Color
---@param style? Leonida.TextStyle
---@return nil value
---@return Leonida.Error? err
function L.Draw.text(text, position, color, style) end

---Append a translation in local points to the current transform.
---draw / graphics.draw
---@param offset Leonida.Vec2
---@return nil value
---@return Leonida.Error? err
function L.Draw.translate(offset) end

---Common identity, transforms and lifecycle. Entity references never imply permission to mutate.
---@class Leonida.EntityAPI
L.Entity = {}

---Narrow to a prop or return nil for a different family.
---tick, draw / entity.read
---@param entity Leonida.EntityRef
---@return Leonida.ObjectRef? value
---@return Leonida.Error? err
function L.Entity.asObject(entity) end

---Narrow to a character or return nil for a different family.
---tick, draw / entity.read
---@param entity Leonida.EntityRef
---@return Leonida.PedRef? value
---@return Leonida.Error? err
function L.Entity.asPed(entity) end

---Narrow to a vehicle or return nil for a different family.
---tick, draw / entity.read
---@param entity Leonida.EntityRef
---@return Leonida.VehicleRef? value
---@return Leonida.Error? err
function L.Entity.asVehicle(entity) end

---Attach an owned prop to an owned parent. Require an acyclic chain of depth at most four and offsets within 10 m.
---tick / entity.move
---@param child Leonida.ObjectRef
---@param parent Leonida.EntityRef
---@param attachment Leonida.Attachment
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Entity.attach(child, parent, attachment) end

---Read local bounds or nil while dimensions are unavailable.
---tick, draw / entity.read
---@param entity Leonida.EntityRef
---@return Leonida.Bounds3? value
---@return Leonida.Error? err
function L.Entity.bounds(entity) end

---Return false for an expired reference without attempting to resolve its former identity.
---tick, draw / entity.read
---@param entity Leonida.EntityRef
---@return boolean? value
---@return Leonida.Error? err
function L.Entity.exists(entity) end

---Read the unit forward direction, including vertical pitch.
---tick, draw / entity.read
---@param entity Leonida.EntityRef
---@return Leonida.Vec3? value
---@return Leonida.Error? err
function L.Entity.forward(entity) end

---Read the entity family.
---tick, draw / entity.read
---@param entity Leonida.EntityRef
---@return Leonida.EntityKind? value
---@return Leonida.Error? err
function L.Entity.kind(entity) end

---Read the public catalogue name, or nil when the model has no public entry.
---tick, draw / entity.read
---@param entity Leonida.EntityRef
---@return string? value
---@return Leonida.Error? err
function L.Entity.model(entity) end

---Move an unattached owned entity within 150 m of the player after checking clearance. Refuse occupied vehicles.
---tick / entity.move
---@param entity Leonida.EntityRef
---@param pose Leonida.Pose
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Entity.move(entity, pose) end

---Convert local right, forward and up offsets in metres to a world point. Each component is within ±1000 m.
---tick, draw / entity.read
---@param entity Leonida.EntityRef
---@param localPoint Leonida.Vec3
---@return Leonida.Vec3? value
---@return Leonida.Error? err
function L.Entity.offset(entity, localPoint) end

---Override opacity from 0 to 255. Refuse characters or vehicles currently transporting the player.
---tick / entity.appearance
---@param entity Leonida.EntityRef
---@param alpha integer
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Entity.opacity(entity, alpha) end

---True only for a live entity created by the calling mod.
---tick, draw / entity.read
---@param entity Leonida.EntityRef
---@return boolean? value
---@return Leonida.Error? err
function L.Entity.owned(entity) end

---Read the current world pose.
---tick, draw / entity.read
---@param entity Leonida.EntityRef
---@return Leonida.Pose? value
---@return Leonida.Error? err
function L.Entity.pose(entity) end

---Remove an owned entity after detaching dependants. Refuse occupied vehicles and entities claimed by story activity.
---tick / entity.delete
---@param entity Leonida.EntityRef
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Entity.remove(entity) end

---Compare generation and identity. Two handles to the same live entity compare equal.
---tick, draw / entity.read
---@param a Leonida.EntityRef
---@param b Leonida.EntityRef
---@return boolean? value
---@return Leonida.Error? err
function L.Entity.same(a, b) end

---Read the visibility flag independently of camera occlusion.
---tick, draw / entity.read
---@param entity Leonida.EntityRef
---@return boolean? value
---@return Leonida.Error? err
function L.Entity.visible(entity) end

---Ordered registrations. Handlers never yield and do not run concurrently in a VM.
---@class Leonida.EventsAPI
L.Events = {}

---Cancel an owned registration. Returns false if already removed. An executing callback finishes once.
---start, tick, stop / baseline
---@param subscription Leonida.Subscription
---@return boolean? value
---@return Leonida.Error? err
function L.Events.off(subscription) end

---Register a frame callback. Drawing commands still require graphics.draw.
---start / baseline
---@param fn Leonida.DrawHandler
---@return Leonida.Subscription? value
---@return Leonida.Error? err
function L.Events.onDraw(fn) end

---Register during entry evaluation only. Starts in registration order after the entry returns.
---start / baseline
---@param fn Leonida.StartHandler
---@return Leonida.Subscription? value
---@return Leonida.Error? err
function L.Events.onStart(fn) end

---Register bounded cleanup in reverse registration order. Never rely on delivery after a fault.
---start / baseline
---@param fn Leonida.StopHandler
---@return Leonida.Subscription? value
---@return Leonida.Error? err
function L.Events.onStop(fn) end

---Register a simulation callback. Read input edges here.
---start / baseline
---@param fn Leonida.TickHandler
---@return Leonida.Subscription? value
---@return Leonida.Error? err
function L.Events.onTick(fn) end

---Typeface ownership and text layout. The built-in face needs no asset permission.
---@class Leonida.FontAPI
L.Font = {}

---Load a static TrueType face from assets/ with a .ttf suffix. Up to 4 faces, each at most 2 MiB.
---start, tick / graphics.assets
---@param path string
---@return Leonida.Task<Leonida.FontRef>? value
---@return Leonida.Error? err
function L.Font.load(path) end

---Measure literal UTF-8 with the same line breaking and fallback as Draw.text, before transforms and clipping. Up to 2048 bytes per call and 64 calls per tick or draw pass.
---tick, draw / graphics.draw
---@param text string
---@param style? Leonida.TextStyle
---@return Leonida.TextMetrics? value
---@return Leonida.Error? err
function L.Font.measure(text, style) end

---Invalidate an owned face for future requests. Recorded text keeps its original metrics and glyphs.
---start, tick, stop / graphics.assets
---@param font Leonida.FontRef
---@return nil value
---@return Leonida.Error? err
function L.Font.release(font) end

---Read the latest logical display snapshot. The reference height is 1080 points.
---@class Leonida.GraphicsAPI
L.Graphics = {}

---Project a world position in metres using this frame's camera. Return nil for points outside the view. No occlusion test.
---draw / graphics.draw
---@param position Leonida.Vec3
---@return Leonida.Vec2? value
---@return Leonida.Error? err
function L.Graphics.project(position) end

---Return the recommended visible content rectangle in display points, or the full viewport if insets are unavailable.
---tick, draw / graphics.draw
---@return Leonida.Rect? value
---@return Leonida.Error? err
function L.Graphics.safeArea() end

---Inspect used commands, glyphs, geometry points and measurements plus stack depth. Proposed limits are 512, 4096, 4096, 64 and 16.
---draw / graphics.draw
---@return Leonida.DrawUsage? value
---@return Leonida.Error? err
function L.Graphics.usage() end

---Return the full logical display with origin at the top left. In draw, dimensions match Frame.width and Frame.height.
---tick, draw / graphics.draw
---@return Leonida.Rect? value
---@return Leonida.Error? err
function L.Graphics.viewport() end

---Story HUD changes issued from ticks. Use the drawing modules for custom graphics.
---@class Leonida.HUDAPI
L.HUD = {}

---Hide 1–3 distinct supported HUD components while playing. Story prompts always take priority.
---tick / hud.visibility
---@param parts Leonida.HudPart[]
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.HUD.hide(parts) end

---Queue a notice of 1–160 characters for 1000–8000 ms, default info and 3000 ms. Maximum three per ten seconds.
---tick / hud.notify
---@param message string
---@param tone? Leonida.NoticeTone
---@param durationMs? integer
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.HUD.notify(message, tone, durationMs) end

---Display a single attributed prompt of 1–96 characters until release.
---tick / hud.notify
---@param message string
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.HUD.prompt(message) end

---Replace text of an owned prompt, 1–96 characters. Maximum four updates per second.
---tick / hud.notify
---@param prompt Leonida.Lease
---@param message string
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.HUD.updatePrompt(prompt, message) end

---Controller snapshots sampled once per story tick. Focus is exclusive only among SDK mods. Optional menu capture never claims system controls.
---@class Leonida.InputAPI
L.Input = {}

---Return whether this mod can read the local controller during this tick.
---tick / input.read
---@return boolean? value
---@return Leonida.Error? err
function L.Input.available() end

---Request exclusive SDK routing for subsequent ticks. Requires input.read as well. Use {capture=true,sounds=true} for optional menu controls. Release the granted lease promptly when interaction ends.
---tick / input.focus, input.read
---@param options? Leonida.FocusOptions
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Input.focus(options) end

---Return true while this mod owns the active controller focus lease.
---tick / input.focus
---@return boolean? value
---@return Leonida.Error? err
function L.Input.focused() end

---Read the routed down state, including the first pressed tick.
---tick / input.read
---@param button Leonida.PadButton
---@return boolean? value
---@return Leonida.Error? err
function L.Input.held(button) end

---Read elapsed whole milliseconds since the observed press. Zero on the first tick or when up.
---tick / input.read
---@param button Leonida.PadButton
---@return integer? value
---@return Leonida.Error? err
function L.Input.heldMs(button) end

---Get a short display label for a physical button, suitable for Draw.text. This reads no controller state.
---start, tick, draw / input.read
---@param button Leonida.PadButton
---@return string? value
---@return Leonida.Error? err
function L.Input.label(button) end

---Return true on the transition from up to down. Repeated reads in this tick agree.
---tick / input.read
---@param button Leonida.PadButton
---@return boolean? value
---@return Leonida.Error? err
function L.Input.pressed(button) end

---By default detect the down to up edge. With whileUp true read the current up state on each routed tick. Both return false while input is unavailable.
---tick / input.read
---@param button Leonida.PadButton
---@param whileUp? boolean
---@return boolean? value
---@return Leonida.Error? err
function L.Input.released(button, whileUp) end

---Fire on press, then after a delay of 100..2000 ms and every 33..1000 ms. Defaults are 350 and 90. At most one pulse per tick.
---tick / input.read
---@param button Leonida.PadButton
---@param delayMs? integer
---@param intervalMs? integer
---@return boolean? value
---@return Leonida.Error? err
function L.Input.repeatPressed(button, delayMs, intervalMs) end

---Read a vector with length at most 1, positive right and down. Apply a radial dead zone of 0..0.95 and rescale. Default 0.15.
---tick / input.read
---@param stick Leonida.PadStick
---@param deadZone? number
---@return Leonida.Vec2? value
---@return Leonida.Error? err
function L.Input.stick(stick, deadZone) end

---Read normalized analog travel from 0 released to 1 fully pressed.
---tick / input.read
---@param trigger Leonida.PadTrigger
---@return number? value
---@return Leonida.Error? err
function L.Input.trigger(trigger) end

---Temporary item loans isolated from persistent player inventory and story progression.
---@class Leonida.InventoryAPI
L.Inventory = {}

---Use 1–99 remaining loaned consumables, default 1. Fail atomically if the loan has insufficient units.
---tick / inventory.grant
---@param loan Leonida.Lease
---@param count? integer
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Inventory.consume(loan, count) end

---Read available quantity, including loans. Return zero for an absent known item.
---tick, draw / inventory.read
---@param ped Leonida.PedRef
---@param item string
---@return integer? value
---@return Leonida.Error? err
function L.Inventory.count(ped, item) end

---Equip an available compatible hand item temporarily. A manual selection ends the lease.
---tick / inventory.equip
---@param ped Leonida.PedRef
---@param item string
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Inventory.equip(ped, item) end

---Read the active public hand item, or nil if absent or private.
---tick, draw / inventory.read
---@param ped Leonida.PedRef
---@return Leonida.InventoryEntry? value
---@return Leonida.Error? err
function L.Inventory.equipped(ped) end

---Read public entries in name order, optionally filtered by category. Maximum 128, never silently truncated.
---tick, draw / inventory.read
---@param ped Leonida.PedRef
---@param category? Leonida.ItemCategory
---@return Leonida.InventoryEntry[]? value
---@return Leonida.Error? err
function L.Inventory.items(ped, category) end

---Lend 1–99 compatible items, default 1. Restore only unspent units. A loan cannot be sold, stored or traded.
---tick / inventory.grant
---@param ped Leonida.PedRef
---@param item string
---@param count? integer
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Inventory.lend(ped, item, count) end

---Pure 2D geometry in points. Rectangles have nonnegative extents and exclude their right and bottom edges.
---@class Leonida.LayoutAPI
L.Layout = {}

---Test a point against the half-open rectangle. Empty rectangles never contain a point.
---start, tick, draw, stop / baseline
---@param bounds Leonida.Rect
---@param point Leonida.Vec2
---@return boolean? value
---@return Leonida.Error? err
function L.Layout.contains(bounds, point) end

---Centre the largest rectangle with the given positive width-to-height ratio inside bounds.
---start, tick, draw, stop / baseline
---@param bounds Leonida.Rect
---@param aspect number
---@return Leonida.Rect? value
---@return Leonida.Error? err
function L.Layout.fit(bounds, aspect) end

---Inset each pair of sides by nonnegative points. Vertical defaults to horizontal. An overfull axis collapses at its centre.
---start, tick, draw, stop / baseline
---@param bounds Leonida.Rect
---@param horizontal number
---@param vertical? number
---@return Leonida.Rect? value
---@return Leonida.Error? err
function L.Layout.inset(bounds, horizontal, vertical) end

---Return the positive-area overlap or nil when the rectangles only touch or are disjoint.
---start, tick, draw, stop / baseline
---@param a Leonida.Rect
---@param b Leonida.Rect
---@return Leonida.Rect? value
---@return Leonida.Error? err
function L.Layout.intersect(a, b) end

---Map two fractions in 0..1 to a rectangle. Half on each axis gives its centre.
---start, tick, draw, stop / baseline
---@param bounds Leonida.Rect
---@param u number
---@param v number
---@return Leonida.Vec2? value
---@return Leonida.Error? err
function L.Layout.point(bounds, u, v) end

---Scoped ownership of a reversible change. Releasing a lease never rolls back another owner's newer change.
---@class Leonida.LeaseAPI
L.Lease = {}

---Inspect ownership. A released or superseded lease is inactive. An optional case-sensitive issuing module such as Blip must match or the call returns INVALID_ARGUMENT.
---tick, draw / baseline
---@param lease Leonida.Lease
---@param issuer? string
---@return boolean? value
---@return Leonida.Error? err
function L.Lease.active(lease, issuer) end

---Release once. Repeating returns false. If the optional case-sensitive issuing module such as Blip differs, return INVALID_ARGUMENT without touching the lease.
---tick, stop / baseline
---@param lease Leonida.Lease
---@param issuer? string
---@return boolean? value
---@return Leonida.Error? err
function L.Lease.release(lease, issuer) end

---Portable finite vector and layout helpers. Inputs are never mutated.
---@class Leonida.MathAPI
L.Math = {}

---Clamp inclusively. Reject low greater than high.
---start, tick, draw / baseline
---@param value number
---@param low number
---@param high number
---@return number? value
---@return Leonida.Error? err
function L.Math.clamp(value, low, high) end

---Euclidean distance in the input units.
---start, tick, draw / baseline
---@param a Leonida.Vec3
---@param b Leonida.Vec3
---@return number? value
---@return Leonida.Error? err
function L.Math.distance(a, b) end

---Return the three-component scalar product.
---start, tick, draw / baseline
---@param a Leonida.Vec3
---@param b Leonida.Vec3
---@return number? value
---@return Leonida.Error? err
function L.Math.dot(a, b) end

---Return a + (b - a) * t. Does not clamp t.
---start, tick, draw / baseline
---@param a number
---@param b number
---@param t number
---@return number? value
---@return Leonida.Error? err
function L.Math.lerp(a, b, t) end

---Return a unit vector. Zero length is invalid.
---start, tick, draw / baseline
---@param v Leonida.Vec3
---@return Leonida.Vec3? value
---@return Leonida.Error? err
function L.Math.normalize(v) end

---Create a rectangle. Dimensions must be nonnegative.
---start, tick, draw / baseline
---@param x number
---@param y number
---@param width number
---@param height number
---@return Leonida.Rect? value
---@return Leonida.Error? err
function L.Math.rect(x, y, width, height) end

---Create a finite pair.
---start, tick, draw / baseline
---@param x number
---@param y number
---@return Leonida.Vec2? value
---@return Leonida.Error? err
function L.Math.vec2(x, y) end

---Create a finite triple.
---start, tick, draw / baseline
---@param x number
---@param y number
---@param z number
---@return Leonida.Vec3? value
---@return Leonida.Error? err
function L.Math.vec3(x, y, z) end

---Inspect reviewed aliases for typed operations. There is no generic invocation API. Motion v1 lists two animation aliases. Canvas v4 includes those two among 22 aliases. Status v1 preserves all 22 and adds seven for a total of 29. Game verification is pending.
---@class Leonida.NativeAPI
L.Native = {}

---List published aliases in ascending order for one public SDK operation. Unknown names yield an empty list.
---start, tick / baseline
---@param operation string
---@return string[]? value
---@return Leonida.Error? err
function L.Native.aliases(operation) end

---Resolve one exact public symbolic alias. Unknown and unpublished names return nil without an error.
---start, tick / baseline
---@param name string
---@return Leonida.NativeInfo? value
---@return Leonida.Error? err
function L.Native.describe(name) end

---Temporary props. Map buildings and protected mission objects cannot be replaced.
---@class Leonida.ObjectAPI
L.Object = {}

---Override collision for an owned prop. Enabling requires an unobstructed volume.
---tick / object.write
---@param object Leonida.ObjectRef
---@param enabled boolean
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Object.collision(object, enabled) end

---True for a physics-capable dynamic prop.
---tick, draw / object.read
---@param object Leonida.ObjectRef
---@return boolean? value
---@return Leonida.Error? err
function L.Object.dynamic(object) end

---Convert to a common reference.
---tick, draw / object.read
---@param object Leonida.ObjectRef
---@return Leonida.EntityRef? value
---@return Leonida.Error? err
function L.Object.entity(object) end

---Read the current attachment parent or nil.
---tick, draw / object.read
---@param object Leonida.ObjectRef
---@return Leonida.EntityRef? value
---@return Leonida.Error? err
function L.Object.parent(object) end

---Uniform visual scale 0.25–4 for non-colliding static props. Collision dimensions never change.
---tick / object.write
---@param object Leonida.ObjectRef
---@param factor number
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Object.scale(object, factor) end

---Create one prop in clear space within 150 m. Maximum 48 live props per mod.
---tick / object.spawn
---@param spec Leonida.ObjectSpawn
---@return Leonida.Task<Leonida.ObjectRef>? value
---@return Leonida.Error? err
function L.Object.spawn(spec) end

---Short cosmetic effects with no damage, collision or persistent world state.
---@class Leonida.ParticleAPI
L.Particle = {}

---Loop on an owned target or the local character at the given local pose. A missing socket fails.
---tick / particle.play
---@param effect string
---@param target Leonida.EntityRef
---@param attachment Leonida.Attachment
---@param style? Leonida.ParticleStyle
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Particle.attach(effect, target, attachment, style) end

---Start a one-shot effect within 100 m. Maximum eight bursts per second.
---tick / particle.play
---@param effect string
---@param pose Leonida.Pose
---@param style? Leonida.ParticleStyle
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Particle.burst(effect, pose, style) end

---Start a loopable effect within 100 m. Maximum eight loops per mod including attached effects.
---tick / particle.play
---@param effect string
---@param pose Leonida.Pose
---@param style? Leonida.ParticleStyle
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Particle.loop(effect, pose, style) end

---Replace the style of a running loop, keeping its current placement.
---tick / particle.play
---@param effect Leonida.Lease
---@param style Leonida.ParticleStyle
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Particle.update(effect, style) end

---Characters in the streamed world. Commands require an owned non-player character.
---@class Leonida.PedAPI
L.Ped = {}

---Apply 1–16 compatible items atomically, one per slot. Stream missing clothing before publication.
---tick / ped.write
---@param ped Leonida.PedRef
---@param pieces Leonida.OutfitChoice[]
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Ped.dress(ped, pieces) end

---Convert to a common reference without changing identity.
---tick, draw / ped.read
---@param ped Leonida.PedRef
---@return Leonida.EntityRef? value
---@return Leonida.Error? err
function L.Ped.entity(ped) end

---Restore 1–100000 points up to maximum or fill when omitted. Cannot resurrect.
---tick / ped.write
---@param ped Leonida.PedRef
---@param points? integer
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Ped.heal(ped, points) end

---Read whether physics currently controls the character.
---tick, draw / ped.read
---@param ped Leonida.PedRef
---@return boolean? value
---@return Leonida.Error? err
function L.Ped.isRagdoll(ped) end

---Read public clothing items in stable slot order. Unknown items are omitted.
---tick, draw / ped.read
---@param ped Leonida.PedRef
---@return Leonida.OutfitChoice[]? value
---@return Leonida.Error? err
function L.Ped.outfit(ped) end

---Suppress ordinary damage for this character.
---tick / ped.write
---@param ped Leonida.PedRef
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Ped.protect(ped) end

---Request a fall for 100–5000 ms on an unseated character. Complete when physics takes over.
---tick / ped.write
---@param ped Leonida.PedRef
---@param durationMs integer
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Ped.ragdoll(ped, durationMs) end

---Read the confirmed seat index or nil. Driver is zero.
---tick, draw / ped.read
---@param ped Leonida.PedRef
---@return integer? value
---@return Leonida.Error? err
function L.Ped.seat(ped) end

---Stream a model and create a character on clear walkable ground within 150 m. Maximum 12 live per mod.
---tick / ped.spawn
---@param spec Leonida.PedSpawn
---@return Leonida.Task<Leonida.PedRef>? value
---@return Leonida.Error? err
function L.Ped.spawn(spec) end

---Read the occupied vehicle, or nil on foot or while changing seats.
---tick, draw / ped.read
---@param ped Leonida.PedRef
---@return Leonida.VehicleRef? value
---@return Leonida.Error? err
function L.Ped.vehicle(ped) end

---Read health and any available armour data in points.
---tick, draw / ped.read
---@param ped Leonida.PedRef
---@return Leonida.VitalStats? value
---@return Leonida.Error? err
function L.Ped.vitals(ped) end

---Motion snapshots and bounded simulation controls. Story characters cannot receive scripted forces.
---@class Leonida.PhysicsAPI
L.Physics = {}

---Apply up to 10000 N for 1–3000 ms. Acceleration is capped at 20 m/s². Default world.
---tick / physics.write
---@param entity Leonida.EntityRef
---@param force Leonida.Vec3
---@param durationMs integer
---@param space? Leonida.ForceSpace
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Physics.force(entity, force, durationMs, space) end

---Hold the current pose temporarily. Restore prior mobility without replaying saved velocity.
---tick / physics.write
---@param entity Leonida.EntityRef
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Physics.freeze(entity) end

---Set gravity multiplier 0–2 on one supported physical body.
---tick / physics.write
---@param entity Leonida.EntityRef
---@param scale number
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Physics.gravity(entity, scale) end

---Apply a centre-of-mass impulse in N·s. Maximum magnitude 10000 and predicted speed change 15 m/s. Default world.
---tick / physics.write
---@param entity Leonida.EntityRef
---@param impulse Leonida.Vec3
---@param space? Leonida.ForceSpace
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Physics.impulse(entity, impulse, space) end

---Read kilograms or nil for non-physical or unsupported entities.
---tick, draw / physics.read
---@param entity Leonida.EntityRef
---@return number? value
---@return Leonida.Error? err
function L.Physics.mass(entity) end

---Read motion and contact from the latest completed simulation step.
---tick, draw / physics.read
---@param entity Leonida.EntityRef
---@return Leonida.MotionState? value
---@return Leonida.Error? err
function L.Physics.motion(entity) end

---Set world velocity once. Maximum magnitude 60 m/s.
---tick / physics.write
---@param entity Leonida.EntityRef
---@param velocity Leonida.Vec3
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Physics.setVelocity(entity, velocity) end

---Local story character. Mutations bind to the character active at submission and cannot follow a character switch.
---@class Leonida.PlayerAPI
L.Player = {}

---End the current ordinary pursuit and clear its visible stars. Protected story pursuits are refused.
---tick / player.wanted
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Player.clearPursuit() end

---Enter a free seat of a mod-owned vehicle within 15 m, default driver 0. Check seat and occupancy again on arrival.
---tick / player.seat
---@param vehicle Leonida.VehicleRef
---@param seat? integer
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Player.enter(vehicle, seat) end

---True only while ordinary character controls are available. This is a snapshot, not an execution guarantee.
---tick, draw / player.read
---@return boolean? value
---@return Leonida.Error? err
function L.Player.hasControl() end

---Restore 1–100000 health points or fill to the current maximum when omitted. Never resurrect.
---tick / player.health
---@param points? integer
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Player.heal(points) end

---Suppress ordinary damage until release. Scripted story failures and transitions remain authoritative.
---tick / player.protect
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Player.invincible() end

---Exit a stopped vehicle onto verified walkable ground. No ejection or midair exit.
---tick / player.seat
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Player.leaveVehicle() end

---Cap new pursuit levels at 0 through the current story maximum. Does not erase existing pursuit history.
---tick / player.wanted
---@param maximum integer
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Player.limitWanted(maximum) end

---Return the active character or nil while unavailable.
---tick, draw / player.read
---@return Leonida.PedRef? value
---@return Leonida.Error? err
function L.Player.ped() end

---Read the current character position in metres, including while seated.
---tick, draw / player.read
---@return Leonida.Vec3? value
---@return Leonida.Error? err
function L.Player.position() end

---Read the current pursuit state or nil when no character is active.
---tick, draw / player.read
---@return Leonida.PursuitState? value
---@return Leonida.Error? err
function L.Player.pursuit() end

---Restore 1–100000 armour points, capped at the equipped maximum. Omit to fill. No armour is granted.
---tick / player.health
---@param points? integer
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Player.restoreArmour(points) end

---Block 1–5 distinct gameplay groups for 1–10000 ms or until release, whichever comes first.
---tick / player.control
---@param controls Leonida.PlayerControl[]
---@param durationMs integer
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Player.restrict(controls, durationMs) end

---Return the occupied seat index, zero for driver, or nil on foot or in transit.
---tick, draw / player.read
---@return integer? value
---@return Leonida.Error? err
function L.Player.seat() end

---Prevent new ordinary ragdolls until release. Existing falls are unaffected.
---tick / player.protect
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Player.suppressRagdoll() end

---Move to a verified dry floor near the supplied coordinates. Reject unsafe destinations, passenger seats and occupied passenger cabins.
---tick / player.teleport
---@param position Leonida.Vec3
---@param options? Leonida.TeleportOptions
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Player.teleport(position, options) end

---Travel to dry ground at the current waypoint within 2500 ms. Include a vehicle only when driving. Recheck the marker and occupant before moving.
---tick / player.teleport
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Player.teleportToWaypoint() end

---Return the vehicle occupied in the latest snapshot. Nil means no confirmed seat.
---tick, draw / player.read
---@return Leonida.VehicleRef? value
---@return Leonida.Error? err
function L.Player.vehicle() end

---Read local health and any available armour data. Returns nil without a usable sample.
---tick, draw / player.read
---@return Leonida.VitalStats? value
---@return Leonida.Error? err
function L.Player.vitals() end

---Navigation and display independent of the player’s map waypoint. Guidance never drives the vehicle.
---@class Leonida.RouteAPI
L.Route = {}

---Compute a route with 0–8 ordered intermediate stops. Default driving. Total straight-line legs must not exceed 20000 m.
---tick / route.plan
---@param origin Leonida.Vec3
---@param destination Leonida.Vec3
---@param mode? Leonida.RouteMode
---@param via? Leonida.Vec3[]
---@return Leonida.Task<Leonida.RoutePlan>? value
---@return Leonida.Error? err
function L.Route.plan(origin, destination, mode, via) end

---Read progress against the owned route from the latest position snapshot.
---tick, draw / route.display
---@param route Leonida.Lease
---@return Leonida.RouteProgress? value
---@return Leonida.Error? err
function L.Route.progress(route) end

---Recalculate from the player through remaining stops to the original destination. Keep the prior route on failure.
---tick / route.display
---@param route Leonida.Lease
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Route.reroute(route) end

---Display one verified route in the navigation layer. Use the host accent by default. Never overwrite an active story route.
---tick / route.display
---@param plan Leonida.RoutePlan
---@param color? Leonida.Color
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Route.show(plan, color) end

---Public host discovery. A capability and an implemented function are separate checks.
---@class Leonida.SDKAPI
L.SDK = {}

---True only for a currently granted capability in the manifest. Unknown names return false.
---start, tick, draw / baseline
---@param capability string
---@return boolean? value
---@return Leonida.Error? err
function L.SDK.has(capability) end

---Return lua or luau for this VM.
---start, tick, draw / baseline
---@return string? value
---@return Leonida.Error? err
function L.SDK.language() end

---Return this installed package's public manifest ID.
---start, tick, draw, stop / baseline
---@return string? value
---@return Leonida.Error? err
function L.SDK.modId() end

---Test a public operation such as Vehicle.speed for host support independently of grants. Unknown names return false.
---start, tick, draw / baseline
---@param operation string
---@return boolean? value
---@return Leonida.Error? err
function L.SDK.supports(operation) end

---Get the negotiated SDK version, not the mod version.
---start, tick, draw, stop / baseline
---@return string? value
---@return Leonida.Error? err
function L.SDK.version() end

---Private installed-package settings. A write is durable only after the task succeeds.
---@class Leonida.StorageAPI
L.Storage = {}

---Read a detached copy of the last committed value. Missing returns nil without error.
---start, tick / storage.read
---@param key string
---@return Leonida.Json? value
---@return Leonida.Error? err
function L.Storage.get(key) end

---List committed keys sorted by ascending ASCII bytes.
---start, tick / storage.read
---@return string[]? value
---@return Leonida.Error? err
function L.Storage.keys() end

---Atomically remove one key. Result false means it was already absent.
---tick / storage.write
---@param key string
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Storage.remove(key) end

---Atomically replace a value up to 64 KiB. Success returns true. Concurrent writes to the same key are refused.
---tick / storage.write
---@param key string
---@param value Leonida.Json
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Storage.set(key, value) end

---Nonblocking typed requests. A pending request does not imply a successful change.
---@class Leonida.TaskAPI
L.Task = {}

---Request cancellation before commit. False means completion or commit already won. Observe the terminal state.
---tick, stop / baseline
---@generic T
---@param task Leonida.Task<T>
---@return boolean? value
---@return Leonida.Error? err
function L.Task.cancel(task) end

---Consume one terminal result exactly once. Pending returns NOT_READY. Terminal errors propagate the originating operation's error.
---tick / baseline
---@generic T
---@param task Leonida.Task<T>
---@return T? value
---@return Leonida.Error? err
function L.Task.result(task) end

---Inspect without consuming. The latest 64 completed but unread results are retained per VM.
---tick / baseline
---@generic T
---@param task Leonida.Task<T>
---@return Leonida.TaskState? value
---@return Leonida.Error? err
function L.Task.status(task) end

---Package-local static images with explicit ownership. Source dimensions use pixels.
---@class Leonida.TextureAPI
L.Texture = {}

---Load an 8-bit RGB or RGBA PNG from assets/. Up to 8 MiB per file, 2048 pixels per axis and 16 MiB decoded across 16 textures per mod.
---start, tick / graphics.assets
---@param path string
---@return Leonida.Task<Leonida.TextureRef>? value
---@return Leonida.Error? err
function L.Texture.load(path) end

---Invalidate an owned image for future requests. Already accepted display lists retain it as needed.
---start, tick, stop / graphics.assets
---@param texture Leonida.TextureRef
---@return nil value
---@return Leonida.Error? err
function L.Texture.release(texture) end

---Read the original width and height in pixels of a loaded image.
---start, tick, draw / graphics.assets
---@param texture Leonida.TextureRef
---@return Leonida.TextureSize? value
---@return Leonida.Error? err
function L.Texture.size(texture) end

---Timers use active simulation time. Never busy-wait in a callback.
---@class Leonida.TimerAPI
L.Timer = {}

---Run once on the first eligible tick after 0 to 86400000 ms. Zero means the next tick.
---start, tick / baseline
---@param ms integer
---@param fn Leonida.TimerHandler
---@return Leonida.Subscription? value
---@return Leonida.Error? err
function L.Timer.after(ms, fn) end

---Repeat every 1 to 86400000 ms. Late intervals run once. Cancel with Events.off.
---start, tick / baseline
---@param ms integer
---@param fn Leonida.TimerHandler
---@return Leonida.Subscription? value
---@return Leonida.Error? err
function L.Timer.every(ms, fn) end

---Monotonic session milliseconds at callback entry. Not wall clock time.
---start, tick, draw, stop / baseline
---@return number? value
---@return Leonida.Error? err
function L.Timer.now() end

---Road vehicle creation, telemetry and temporary customization. Occupancy never changes ownership.
---@class Leonida.VehicleAPI
L.Vehicle = {}

---Read the vehicle family.
---tick, draw / vehicle.read
---@param vehicle Leonida.VehicleRef
---@return Leonida.VehicleClass? value
---@return Leonida.Error? err
function L.Vehicle.class(vehicle) end

---Read normalized condition and operational state.
---tick, draw / vehicle.read
---@param vehicle Leonida.VehicleRef
---@return Leonida.VehicleCondition? value
---@return Leonida.Error? err
function L.Vehicle.condition(vehicle) end

---Apply 1–16 distinct compatible customization slots atomically after loading their parts.
---tick / vehicle.appearance
---@param vehicle Leonida.VehicleRef
---@param parts Leonida.VehicleStyle[]
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Vehicle.customize(vehicle, parts) end

---Temporarily open or close a supported door, zero-based 0–15. Refuse during entry or exit.
---tick / vehicle.write
---@param vehicle Leonida.VehicleRef
---@param index integer
---@param open boolean
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Vehicle.door(vehicle, index, open) end

---Read the confirmed driver or nil if unoccupied or driverless.
---tick, draw / vehicle.read
---@param vehicle Leonida.VehicleRef
---@return Leonida.PedRef? value
---@return Leonida.Error? err
function L.Vehicle.driver(vehicle) end

---Request an engine state while the vehicle remains operable. Release when the engine fails.
---tick / vehicle.write
---@param vehicle Leonida.VehicleRef
---@param running boolean
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Vehicle.engine(vehicle, running) end

---Read whether the motor is running. Unsupported on unpowered vehicles.
---tick, draw / vehicle.read
---@param vehicle Leonida.VehicleRef
---@return boolean? value
---@return Leonida.Error? err
function L.Vehicle.engineRunning(vehicle) end

---Convert to a common reference.
---tick, draw / vehicle.read
---@param vehicle Leonida.VehicleRef
---@return Leonida.EntityRef? value
---@return Leonida.Error? err
function L.Vehicle.entity(vehicle) end

---Read current gear, −1 reverse, 0 neutral, positive forward, nil when unavailable.
---tick, draw / vehicle.read
---@param vehicle Leonida.VehicleRef
---@return integer? value
---@return Leonida.Error? err
function L.Vehicle.gear(vehicle) end

---Override headlights on a compatible vehicle.
---tick / vehicle.write
---@param vehicle Leonida.VehicleRef
---@param mode Leonida.LightMode
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Vehicle.lights(vehicle, mode) end

---Read public body paint or nil for an unpaintable vehicle.
---tick, draw / vehicle.read
---@param vehicle Leonida.VehicleRef
---@return Leonida.VehiclePaint? value
---@return Leonida.Error? err
function L.Vehicle.paint(vehicle) end

---Apply a complete temporary body paint to an owned vehicle.
---tick / vehicle.appearance
---@param vehicle Leonida.VehicleRef
---@param paint Leonida.VehiclePaint
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.Vehicle.paintBody(vehicle, paint) end

---Top up a compatible tank to a fraction from 0 to 1, default 1. Never removes existing fuel.
---tick / vehicle.write
---@param vehicle Leonida.VehicleRef
---@param fraction? number
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Vehicle.refuel(vehicle, fraction) end

---Repair engine, body and tyres when owned or driven by the local player. Confirm condition after the repair settles. Never refuel.
---tick / vehicle.repair
---@param vehicle Leonida.VehicleRef
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Vehicle.repair(vehicle) end

---List known seats in ascending index order, including empty seats.
---tick, draw / vehicle.read
---@param vehicle Leonida.VehicleRef
---@return Leonida.VehicleSeat[]? value
---@return Leonida.Error? err
function L.Vehicle.seats(vehicle) end

---Stream, create and confirm an unoccupied road vehicle within 150 m on clear dry ground. Maximum 8 live per mod.
---tick / vehicle.spawn
---@param spec Leonida.VehicleSpawn
---@return Leonida.Task<Leonida.VehicleRef>? value
---@return Leonida.Error? err
function L.Vehicle.spawn(spec) end

---Read nonnegative speed in metres per second from the current snapshot.
---tick, draw / vehicle.read
---@param vehicle Leonida.VehicleRef
---@return number? value
---@return Leonida.Error? err
function L.Vehicle.speed(vehicle) end

---List compatible public variants in stable name order. Unknown slot returns an empty list.
---tick, draw / vehicle.read
---@param vehicle Leonida.VehicleRef
---@param slot string
---@return string[]? value
---@return Leonida.Error? err
function L.Vehicle.styles(vehicle, slot) end

---Settle a stationary unoccupied road vehicle on its wheels at the current location. Refuse blocked surfaces.
---tick / vehicle.write
---@param vehicle Leonida.VehicleRef
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.Vehicle.upright(vehicle) end

---Public observations, environmental changes and bounded queries in story mode.
---@class Leonida.WorldAPI
L.World = {}

---Advance the story clock by 1–86400 seconds once, with day rollover. Refuse under a clock override.
---tick / world.time
---@param seconds integer
---@return Leonida.Task<boolean>? value
---@return Leonida.Error? err
function L.World.advance(seconds) end

---Read the current story clock.
---tick, draw / world.read
---@return Leonida.ClockTime? value
---@return Leonida.Error? err
function L.World.clock() end

---Set story time and optionally hold it. Default running. Release restores the prior clock advanced by ordinary elapsed game time.
---tick / world.time
---@param time Leonida.ClockTime
---@param frozen? boolean
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.World.clockAt(time, frozen) end

---Probe vertically downward from the given height. Timeout 100–5000 ms, default 1500. Reports water separately.
---tick / world.query
---@param position Leonida.Vec3
---@param timeoutMs? integer
---@return Leonida.Task<Leonida.ProbeResult>? value
---@return Leonida.Error? err
function L.World.ground(position, timeoutMs) end

---Read streamed public entities in distance order. The query centre must be within 150 m of the player.
---tick, draw / world.read
---@param query Leonida.SpatialQuery
---@return Leonida.EntityRef[]? value
---@return Leonida.Error? err
function L.World.nearby(query) end

---Return the first loaded collision along a bounded segment in the local streamed area.
---tick / world.query
---@param query Leonida.RayQuery
---@return Leonida.Task<Leonida.ProbeResult>? value
---@return Leonida.Error? err
function L.World.raycast(query) end

---Blend to a supported category over 0–60000 ms, default 1000. Complete when the transition is accepted.
---tick / world.weather
---@param weather Leonida.WeatherKind
---@param transitionMs? integer
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.World.setWeather(weather, transitionMs) end

---Temporarily scale simulation speed from 0.05 to 1. Host deadlines and callbacks use real time.
---tick / world.time
---@param scale number
---@return Leonida.Task<Leonida.Lease>? value
---@return Leonida.Error? err
function L.World.slowMotion(scale) end

---Read the effective simulation speed as a fraction of ordinary speed.
---tick, draw / world.read
---@return number? value
---@return Leonida.Error? err
function L.World.timeScale() end

---Read the active map marker or nil. Height is a hint and cannot establish a walkable surface.
---tick, draw / world.read
---@return Leonida.Vec3? value
---@return Leonida.Error? err
function L.World.waypoint() end

---Read current public weather and transition progress.
---tick, draw / world.read
---@return Leonida.WeatherState? value
---@return Leonida.Error? err
function L.World.weather() end

return L
