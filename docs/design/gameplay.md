# Gameplay in story mode

**Public beta 0.1.0 · PS5 story mode.** This design covers the full gameplay API for Lua 5.4 and Luau. Limits, timing and catalogue availability are design targets. The examples below illustrate the contract without using game files. Check the [Symbols v1 operation list](../../spec/symbols-v1.json) before planning a PS5 export. Pursuit v1 is simulation only.

Use the [gameplay declarations](../../spec/modules/gameplay.json) for exact signatures, types and per-operation permissions. The [profile](../../spec/profile.json) defines the common phases, errors and budgets. See [community packages](packages.md) for the manifest.

## Choose a small permission set

Each operation checks one capability. Acquiring a reference and using it can require separate permissions. For example, a speedometer asks for `player.read` to obtain the current vehicle and `vehicle.read` to measure it. It adds `graphics.draw` if it draws the result. A host must check both its own support and the user's grant for every command, including immediately before commit.

| Goal | Minimum calls | Permissions |
| --- | --- | --- |
| Read current health | `Player.vitals` | `player.read` |
| Create a bike and enter its empty driver seat | `Vehicle.spawn`, then `Player.enter` | `vehicle.spawn`, `player.seat` |
| Repair the current vehicle | `Player.vehicle`, `Vehicle.repair` | `player.read`, `vehicle.repair` |
| Travel to the current map pin | `Player.teleportToWaypoint` | `player.teleport` |
| Preview a pin and test the surface | `World.waypoint`, `World.ground` | `world.read`, `world.query` |
| Follow the player with an owned companion | `Ped.spawn`, `Player.ped`, `AI.follow` | `ped.spawn`, `player.read`, `ai.command` |
| Guide a driver along a planned path | `Route.plan`, `Route.show`, `Route.progress` | `route.plan`, `route.display` |
| Temporarily lend a tool to the player | `Player.ped`, `Inventory.lend` | `player.read`, `inventory.grant` |

A command can check safety internally without granting its caller new observation rights. For example, travel to a waypoint does not reveal the marker coordinates. To inspect them, request `world.read`. Use `L.SDK.supports("Vehicle.spawn")` for availability and `L.SDK.has("vehicle.spawn")` for the grant. If either is false, hide or disable the action. Never attempt the command repeatedly after denial.

## Values and snapshots

- All gameplay reads use the immutable snapshot assigned to the current tick or draw callback. Repeated reads in a callback agree. New observations arrive in later snapshots. A draw callback cannot request streaming, wait for a task or move a character.
- World distances are metres. Speed is m/s. Multiply by 3.6 for km/h. The world is right-handed with positive Z up. In an entity's local frame X is right, Y is forward and Z is up. At heading 0 the horizontal forward vector points along world +Y. At 90 degrees it points along −X.
- A pose uses degrees. Its rotation vector stores pitch about local X, roll about local Y and heading about Z. For column vectors apply the matrix `Rz(heading) · Rx(pitch) · Ry(roll)`. Headings wrap modulo 360. Use `Entity.offset` to avoid reconstructing orientations. Camera projection coordinates start at the upper left and increase down and right. Multiply normalized coordinates by `Frame.width` and `Frame.height` before drawing.
- Reject nonfinite components, fractional integers, sparse lists, unknown record fields, duplicate slots, invalid enum values and out-of-range quantities with `INVALID_ARGUMENT`. Explicit zero is a value. Omit a trailing optional argument or field to select its documented default. Optional read results can be absent even when every argument is valid.
- Public catalogue keys are case-sensitive symbolic names, 1–96 ASCII letters, digits, underscores, dots or hyphens. No paths or numerical lookups are accepted. A valid unknown key gives `NOT_FOUND`, an unsupported feature gives `UNSUPPORTED`, and protected resources give `DENIED`. Use `Catalog.browse` or `Catalog.find` in start or tick to discover names. Pass the returned `id`, never the display label. A missing catalogue entry returns nil from `Catalog.find`. This specification distributes no content list.
- Plain display strings use UTF-8. Count Unicode scalar values, reject control characters, and render markup as text. The host identifies the author of prompts. A mod cannot impersonate system notifications.
- Seats use zero for the driver and positive indices for passengers. Lists are dense and one-based. For example, `seats[1].index` can be zero. A missing occupant does not guarantee that the seat is available.

## Request lifecycle

1. Read the current snapshot in a tick. Capture the intended action once, usually on a button edge.
2. Submit a command. An immediate rejection returns `nil, err` without creating a task. On acceptance the host copies arguments, reserves quota and binds references to their current generations. The returned task remains pending until at least the next tick.
3. Poll with `Task.status` once per tick. The host validates identity, permission, occupancy, ownership and clearance again before committing. Do not spin, sleep or yield in a callback. Pending operations and existing overrides have different failures. `BUSY` means an operation is pending. `CONFLICT` means an existing claim or changed precondition prevents the requested change.
4. Consume a terminal result exactly once with `Task.result`. A successful one-shot command returns true. Creation returns a typed handle. A reversible command returns a `Lease`. A command such as a fade can complete after the visible transition. A playback lease becomes available when playback begins.
5. On cancellation before commit, discard pending work, release reservations and remove temporary resources. If `Task.cancel` returns false, completion or commit already won. Read the terminal result. A deadline expiring during confirmation can leave an already committed action visible. Inspect the next snapshot before retrying a spawn, move or clock advance.

Durations and deadlines are in unscaled session milliseconds, measured with the host's monotonic clock. Simulation time scaling does not extend an outstanding streaming deadline. The default request deadline is 5000 ms unless the operation specifies one, or the requested duration plus 1000 ms when longer. Spawn has a 12000 ms deadline. Movement uses the requested travel timeout. An accepted loop's lifetime is independent of its start deadline.

Outside active story play, a new mutation must fail closed. Loading, cutscenes, character replacement and loss of control can interrupt in-flight work. Story ownership takes priority over mod actions. On leaving story mode, stop the mod, cancel pending work and retire its resources before entering another session. Ignore late completions from a previous mod generation.

## Identity, grants and cleanup

A reference represents one entity in one host generation, including when a pooled object is later replaced by an identical model. Never persist one in settings. `Entity.exists` returns false for an expired reference. Other operations on it return `STALE_HANDLE`. A failed cast on a live entity returns nil with no error. `Entity.same` compares identities across wrappers.

| Target | Authority | Expiration |
| --- | --- | --- |
| Local character | Use `Player`, `Animation.playLocal` and explicitly allowed inventory operations. General entity writes remain unavailable. | A switch or respawn makes old commands and character leases ineligible. |
| Borrowed vehicle | Observe it. Repair only while the player is its confirmed driver. The verified travel operation can take a driven vehicle with an empty passenger cabin. | Exiting, changing seats or replacing the vehicle invalidates driver-specific authority. |
| Public nearby character, prop or vehicle | Observe public state and optionally track it with a map marker. Casting never grants ownership. | Losing the streamed target ends tracking. |
| Entity spawned by this mod | Use permitted commands for its family. Another mod receives a borrowed reference if it sees the same entity. | Removal, unload, ownership transfer or host retirement ends control. |
| Camera, loop, prompt, blip, route or other override | Update only through the correctly typed operation and the original active lease from this VM. | Release, interruption, natural completion, consent withdrawal or host cleanup. |

The host associates every lease with an owner, target generation and affected properties. The first accepted writer wins each property. A later overlapping request receives `CONFLICT`, even from the same mod. Use a documented update operation or release the old lease before acquiring another. An update of the wrong lease kind is `INVALID_ARGUMENT`. A foreign lease gives `NOT_OWNED`.

An all-or-nothing request, such as a set of clothing slots, must reserve all required properties before committing any change. Disjoint properties can coexist. Body paint and engine state can have separate owners where authority permits. Freezing a body conflicts with scripted motion. Full-body animation conflicts with a walking directive and upper-body playback. A second camera, route, prompt or weather override competes for the same global channel. The story clock and slow motion occupy separate channels.

Release restores a previous value only while the lease still owns the change and its target remains valid. A manual selection, story takeover or loss of grant revokes the relevant lease. Never restore an old value over newer user input. An expired or explicitly released lease is inactive. Repeated release returns false. Health already restored, elapsed time, travel, physical motion and consumed items are committed events. Releasing an override does not reverse those events.

On stop, cancel producers first, then release views, prompts, attached effects, AI, animation and physical constraints. Detach child props before retiring parents. Remove unoccupied temporary entities. If someone remains seated, defer retirement until safe or relinquish the vehicle to ordinary game cleanup. Never eject a character, delete a borrowed object or promote a temporary entity into a saved asset. The host must enforce cleanup even after a fault with no stop callback.

## Domain rules

### Travel and world queries

`World.nearby` returns only streamed public entities in range. Order by distance from the query origin, using a stable per-session tie break. The requested limit intentionally truncates the result. Protected or unstreamed actors are absent. A loaded ray or ground query with no matching surface yields a successful `ProbeResult` with no hit. A region that cannot be checked in time yields `TIMEOUT`. Water is a reported surface and cannot serve as dry ground.

`Player.teleportToWaypoint` captures the active marker, character and occupied seat at submission. A missing marker gives `NOT_FOUND`. Confirm a stable dry floor, collision coverage, clearance for the whole character or vehicle, and a safe trailer destination if coupled. Recheck the marker and occupant immediately before travel. A marker change, changed passenger list or different seat gives `CONFLICT`. A replacement character gives `STALE_HANDLE`. No preliminary move is permitted while probing. If a valid landing cannot be established within 2500 ms, restore streaming focus and leave the player in place.

On commit, preserve heading unless explicitly set, remove dangerous residual velocity and confirm arrival. The marker may clear naturally after arrival. Verify the destination already captured. Re-reading a completed task must never move the player twice. A failed landing check after the move requires a safe fallback at the last verified position and a terminal error. `Player.teleport` uses its supplied height to distinguish nearby floors. Reject an unsafe height instead of selecting an unrelated roof.

`World.clockAt` restores the old schedule on release, including ordinary passage of time when the clock had been running. `World.advance` is a single committed change with normal day rollover. Neither changes stored save data directly. Stop weather blending on revocation and yield to scripted conditions. An unavailable weather category cannot silently become a different category.

### Characters, vehicles and props

Spawn binds a public model and world point before streaming, reserves a live entity slot and checks space again after streaming. Never identify success merely by proximity to another entity of the same model. Only the handle belonging to this request can satisfy it. Do not delete the previous spawn, inherit unrelated styling, take a seat automatically or remove an occupant. Late creations after cancellation are retired without seating the player.

Use `Player.enter` after a successful spawn. Treat a seat as confirmed only when both the vehicle and its seating record agree. On failure keep the current seat or return safely on foot. An unrelated vehicle appearing during loading must remain untouched. `Vehicle.repair` checks the same generation at execution and confirmation. Body, motor and fuel are separate normalized values. An absent motor is valid for an unpowered vehicle. A repair never fills the tank.

`Player.limitWanted` caps future pursuit escalation. It cannot erase a scripted pursuit or restore stars that ended naturally. Use `Player.clearPursuit` separately to end an ordinary pursuit. Invincibility can expire independently of ragdoll suppression. Restoring armour does not create missing equipment. Prop attachments reject cycles, cross-owner parents and a fifth link. Release detaches at the last resolved world pose without replaying motion accumulated during attachment.

### Animation, physics and AI

The host loads a clip before acquiring its playback channel. A failed load changes no pose. Clip progress covers one cycle, and looping wraps to zero. A facial track may run alongside an upper-body clip when supported by the model. The player can interrupt a local animation through ordinary movement. No clip can lock escape controls.

Physical writes require a free dynamic prop or an empty owned vehicle. Reject unsupported bodies, occupied vehicles, attachments under conflicting control and unsafe velocities. Impulses take effect once at the centre of mass. Force leases integrate over the active interval and stop on occupancy change. Releasing a freeze restores mobility at the current pose. Never reapply pre-freeze speed.

One character can follow only one movement directive at a time. Follow and patrol return leases when the directive starts. Walking, entering, leaving and driving return completion tasks that resolve at the requested destination or seat. Blocked movement waits only until the travel deadline. A route that cannot be planned gives `NOT_FOUND`. Reaching a navigation timeout must not warp the character to finish the task. Losing a target stops a follow lease. An AI directive cannot conscript an ambient driver.

### Camera, sound, particles and markers

Camera ownership begins only after validation. Reject camera positions inside solid geometry or outside the 100 m local radius. Interpolate path positions and field of view linearly between keys and use the shortest orientation arc. Abort a path that would cross an obstruction. The user can leave a scripted camera at any time. Restore the ordinary active view and release input restrictions independently.

Audio and particles use public, host-provided effects only. A 3D loop stops when its target disappears or moves outside the allowed radius. Loops consume capacity until released, including silent loops. Particle tint on an incompatible effect returns `UNSUPPORTED`. Effects must respect user volume, mute and accessibility preferences. They cannot inflict damage or alter weather.

A tracking blip cannot be moved manually. Releasing a blip leaves the player's waypoint untouched. Prompts cannot cover protected instructions. A HUD visibility override ends on protected story takeover. For a custom overlay, use the drawing API from a draw callback. Never issue a HUD task per rendered frame.

### Inventory and navigation

An inventory loan records the quantity it contributes separately from the player's stock. Consume only units on the specified loan. When its balance reaches zero the lease expires. Releasing a partly spent loan removes the remaining portion only. Equip leases expire on player choice, item removal or invalidation. The host must refuse unsupported items if it cannot isolate loans from sale, transfer, storage and save persistence. Currency, progression, collectibles and story keys are outside this contract.

Route planning produces detached geometry and estimates. Display revalidates the public plan, profile and points. It cannot grant access to unloaded geometry or bypass blocked navigation. A displayed route tracks the nearest forward segment, marks arrival within 5 m of the final stop and reports off-route beyond 25 m from its path. Keep the final state readable until release. Rerouting preserves remaining intermediate stops. On failure retain the previous route. Guidance and AI driving are separate operations.

## Proposed limits

Limits are per running mod unless the table names a shared channel. Both reservations and active resources count. Enforce the tighter of a domain limit and a [shared budget](../../spec/profile.json). A reservation that fails must return its quota. A rolling interval includes the current request and requests newer than its lower boundary.

| Resource | Limit |
| --- | --- |
| Commands, live tasks, unread terminal results and active leases | 32 commands per tick, 32 active tasks, latest 64 unread results, 64 active leases |
| Spawned entities | 12 characters, 8 vehicles and 48 props, with 2 concurrent creation requests across families |
| Spatial queries | 4 pending ground or ray probes combined, 64 results per nearby query |
| Attachments and customized slots | 4 links per chain, 16 distinct slots per outfit or customization request |
| Map and navigation | 24 blips, 8 via points per plan, 256 points per returned polyline, 1 shared displayed route |
| Camera and HUD | 1 shared camera, 1 shared prompt, 3 notices per 10 s, 4 prompt updates per second |
| Audio | 8 concurrent one-shots and 4 loops |
| Particles | 8 bursts per second and 8 loops |
| Inventory | 128 public entries per enumeration, 99 units per loan |
| Character control | 1 movement directive per character, 10 s maximum control restriction per grant |

An unread terminal task can age out of retention and then returns `STALE_HANDLE`. Consume creation and lease results promptly. Eviction must not transfer ownership to another mod. Stop remains the final cleanup boundary.

## Example — one travel request per deliberate press

Request `input.read` and `player.teleport`. The user holds L3 and presses Down. The mod ignores additional presses until it has consumed the result. It never needs the coordinates.

```lua
local L = require("@leonida/sdk")
local travel

L.Events.onTick(function()
    if travel then
        local state, err = L.Task.status(travel)
        if err then
            L.Debug.warn(err.code)
            travel = nil
        elseif state ~= "pending" then
            local ok, failure = L.Task.result(travel)
            travel = nil
            if not ok then
                L.Debug.warn(failure.code)
            end
        end
        return
    end

    if not L.SDK.has("input.read") or not L.SDK.has("player.teleport") then
        return
    end
    if not L.SDK.supports("Player.teleportToWaypoint") then
        return
    end
    if L.Input.held("l3") and L.Input.pressed("dpadDown") then
        local request, err = L.Player.teleportToWaypoint()
        if request then
            travel = request
        else
            L.Debug.warn(err.code)
        end
    end
end)

L.Events.onStop(function()
    if travel then
        L.Task.cancel(travel)
    end
end)
```

## Example — a temporary weather preview

Request only `world.weather`. This example tries once, holds a successful override for ten seconds and releases it even when the mod stops early. A second preview cannot silently take ownership.

```lua
local L = require("@leonida/sdk")
local attempted = false
local pending, preview, expires

L.Events.onTick(function(tick)
    if preview then
        if tick.time >= expires then
            L.Lease.release(preview)
            preview = nil
        end
        return
    end

    if pending then
        local state, err = L.Task.status(pending)
        if err then
            L.Debug.warn(err.code)
            pending = nil
        elseif state ~= "pending" then
            local lease, failure = L.Task.result(pending)
            pending = nil
            if lease then
                preview, expires = lease, tick.time + 10000
            else
                L.Debug.warn(failure.code)
            end
        end
        return
    end

    if attempted then return end
    attempted = true
    if L.SDK.has("world.weather") and L.SDK.supports("World.setWeather") then
        local request, err = L.World.setWeather("cloudy", 800)
        if request then
            pending = request
        else
            L.Debug.warn(err.code)
        end
    end
end)

L.Events.onStop(function()
    if pending then L.Task.cancel(pending) end
    if preview then L.Lease.release(preview) end
end)
```

## Host acceptance scenarios

These are proposed conformance checks. They do not report console results.

| Scenario | Expected observation |
| --- | --- |
| Read vehicle speed twice during a single draw while the next simulation step changes speed | Both values match. The next snapshot reflects the change. |
| Read a missing vehicle, then use an old vehicle reference after replacement by the same model | The first result is nil without an error. The old reference yields `STALE_HANDLE`. |
| Queue a repair, then change driver before commit | The new vehicle remains untouched. Authority over the former vehicle is checked again. |
| Cancel an in-flight spawn and deliver its result late | No seat transfer or deletion of earlier spawns. The host retires the late entity and releases quota. |
| Drive with a passenger, move a marker during streaming, or target water | Test each independently. No preview move occurs, and no disallowed travel completes. |
| Complete one trip and replay its completion twice | One move only. The consumed task returns `STALE_HANDLE` on a second result request. |
| Acquire a weather lease, then request weather from a second mod and slow motion from the first | Weather conflicts. Slow motion succeeds independently. Releasing the first weather lease yields control. |
| Switch character while protected or while a clip is loading | The replacement gains no old protections or animations. Pending work terminates. |
| Attach a prop to its descendant or add a fifth link | Refuse before changing any transform. |
| Freeze an empty vehicle, then seat the player | End the physical override without restoring old speed or evicting the player. |
| Follow an owned character that disappears or request unreachable navigation | End follow cleanly. The unreachable request fails without forced relocation. |
| Start a scripted camera and an attached particle loop, then leave story mode | Restore the ordinary view, end the loop and discard late updates. |
| Lend four items on top of three existing items, consume one loaned item and release the loan | Three original items remain. Releasing twice cannot remove another item. |
| Show a route and force a failed reroute | The previous path remains active. The user's map waypoint is unchanged. |
| Exhaust task, blip, sound or probe quotas | The first excess request returns `LIMIT`. Releasing or draining the relevant resource permits another request. |

## Boundaries

The proposal excludes multiplayer, persistence of spawned entities, account services, direct save editing, unbounded streaming, arbitrary engine calls and private resource lookup. It provides no guarantee that a given model, animation, weather category, item, seat or effect is available in every host. Unsupported hosts must report the gap explicitly. An author should offer a usable fallback or disable that action. A package that validates offline still needs testing against an implemented host.
