# Native migration index

Each row describes a possible rewrite in story mode. A typed operation can have different inputs, units, ownership and timing. Game verification is pending.

Use the [migration guide](../docs/guides/migration.md) before porting. Only the discovery column refers to `Native.describe`. A dash means no experimental profile offers that feature.

| Symbol | Typed operation | Earliest profile | Discovery from | Scope |
| --- | --- | --- | --- | --- |
| `CLOCK.ADD_TO_CLOCK_TIME` | [World.advance](modules/World.md) | clock-v1 | — | Convert a forward interval to seconds. Only positive advances of at most one day are supported. |
| `MAP.BLIP_ADD_FOR_COORDS` | [Blip.place](modules/Blip.md) | map-v1 | canvas-v4 | Supply a position and a complete public style. Await the task and retain the resulting lease. |
| `MAP.BLIP_ADD_FOR_ENTITY` | [Blip.track](modules/Blip.md) | map-v1 | canvas-v4 | Select the occupied vehicle before tracking. Release the returned marker lease when finished. |
| `PLAYER.CLEAR_PLAYER_WANTED_LEVEL` | [Player.clearPursuit](modules/Player.md) | pursuit-v1 | — | Request a single change and check the returned task before assuming the pursuit ended. |
| `ENTITY.DELETE_ENTITY` | [Entity.remove](modules/Entity.md) | — | — | Remove only an owned and eligible unoccupied entity. Check completion. |
| `MAP.DOES_BLIP_EXIST` | [Lease.active](modules/Lease.md) | map-v1 | — | Check whether your own marker lease remains active. This cannot inspect other markers. |
| `ENTITY.DOES_ENTITY_EXIST` | [Entity.exists](modules/Entity.md) | status-v1 | status-v1 | Check a previously obtained SDK entity reference. Expired references return false. |
| `ENTITY.FREEZE_ENTITY_POSITION` | [Physics.freeze](modules/Physics.md) | — | — | Hold a freeze lease on an eligible entity. Release it to restore the prior state. |
| `CLOCK.GET_CLOCK_HOURS` | [World.clock](modules/World.md) | story-v1 | canvas-v4 | Read hour from the story clock, in the range 0 to 23. |
| `CLOCK.GET_CLOCK_MINUTES` | [World.clock](modules/World.md) | story-v1 | canvas-v4 | Read minute from the same clock snapshot as hour. |
| `CLOCK.GET_CLOCK_SECONDS` | [World.clock](modules/World.md) | story-v1 | canvas-v4 | Read second from the story clock. Use all three fields from a single read. |
| `PAD.GET_CONTROL_NORMAL` | [Input.stick](modules/Input.md) | analog-v1 | — | Only named stick axes are covered here. Select a component of the returned vector. |
| `VEHICLE.GET_DRIVER_OF_VEHICLE` | [Vehicle.driver](modules/Vehicle.md) | status-v1 | — | Only the local driver of the currently occupied vehicle is returned. A missing result gives no information about other occupants. |
| `ENTITY.GET_ENTITY_ANIM_CURRENT_TIME` | [Animation.current](modules/Animation.md) | motion-v1 | motion-v1 | Read progress for a recognized fullBody preset on the local character. It covers one cycle. |
| `ENTITY.GET_ENTITY_COORDS` | [Player.position](modules/Player.md) | hud-v1 | canvas-v4 | Read only the local character position in metres. Handle an absent character during transitions. |
| `ENTITY.GET_ENTITY_FORWARD_VECTOR` | [Entity.forward](modules/Entity.md) | — | — | Use a live entity reference and read its unit forward direction including pitch. |
| `ENTITY.GET_ENTITY_HEADING` | [Entity.pose](modules/Entity.md) | — | — | Read the orientation of a live entity. Check the documented rotation convention before deriving heading. |
| `ENTITY.GET_ENTITY_HEALTH` | [Player.vitals](modules/Player.md) | status-v1 | status-v1 | Read health from the local character snapshot if present. |
| `ENTITY.GET_ENTITY_MAX_HEALTH` | [Player.vitals](modules/Player.md) | status-v1 | status-v1 | Read maxHealth from the local character snapshot if present. |
| `ENTITY.GET_ENTITY_MODEL` | [Entity.model](modules/Entity.md) | — | — | Read a public model name if one exists. Uncatalogued models may have no name. |
| `ENTITY.GET_ENTITY_ROTATION` | [Entity.pose](modules/Entity.md) | — | — | Read rotation from the public pose. Use the SDK rotation convention. |
| `ENTITY.GET_ENTITY_ROTATION_VELOCITY` | [Physics.motion](modules/Physics.md) | — | — | Read angularVelocity in degrees per second from the completed simulation step. |
| `ENTITY.GET_ENTITY_SPEED` | [Vehicle.speed](modules/Vehicle.md) | hud-v1 | canvas-v4 | Use the currently occupied vehicle. The result is a nonnegative speed in metres per second. |
| `ENTITY.GET_ENTITY_TYPE` | [Entity.kind](modules/Entity.md) | status-v1 | — | Use a live entity reference. The result is a family name such as ped or vehicle. A numeric type code is unavailable. |
| `ENTITY.GET_ENTITY_VELOCITY` | [Physics.motion](modules/Physics.md) | — | — | Read velocity from the completed simulation step in metres per second. |
| `CAMERA.GET_FINAL_RENDERED_CAM_COORD` | [Camera.view](modules/Camera.md) | — | — | Read pose.position from the current public camera view. |
| `CAMERA.GET_FINAL_RENDERED_CAM_FOV` | [Camera.view](modules/Camera.md) | — | — | Read fov from the current public camera view. |
| `CAMERA.GET_FINAL_RENDERED_CAM_ROT` | [Camera.view](modules/Camera.md) | — | — | Read pose.rotation from the current public camera view. |
| `MISC.GET_GAME_TIMER` | [Timer.now](modules/Timer.md) | hud-v1 | — | Use differences between monotonic callback times in milliseconds. This clock can differ from simulated game time. |
| `MISC.GET_GROUND_Z_AND_NORMAL_FOR_3D_COORD` | [World.ground](modules/World.md) | — | — | Await a downward ground probe with a deadline. Inspect the returned surface before using the hit. |
| `VEHICLE.GET_IS_VEHICLE_ENGINE_RUNNING` | [Vehicle.engineRunning](modules/Vehicle.md) | — | — | Check engine state only on a compatible powered vehicle. |
| `PLAYER.GET_MAX_WANTED_LEVEL` | [Player.pursuit](modules/Player.md) | status-v1 | status-v1 | Read maximum from the local pursuit state when available. |
| `MISC.GET_MODEL_DIMENSIONS` | [Entity.bounds](modules/Entity.md) | — | — | Query local bounds of a live entity. A model identifier alone is insufficient. |
| `ENTITY.GET_OFFSET_FROM_ENTITY_IN_WORLD_COORDS` | [Entity.offset](modules/Entity.md) | — | — | Use local right, forward and up distances in metres to obtain a world point. |
| `ENTITY.GET_PED_INDEX_FROM_ENTITY_INDEX` | [Entity.asPed](modules/Entity.md) | status-v1 | — | Narrow a live entity to a character reference. Another entity family yields nil. A stale reference returns an error. |
| `VEHICLE.GET_PED_IN_VEHICLE_SEAT` | [Vehicle.seats](modules/Vehicle.md) | — | — | Find the logical seat index and inspect its occupant and availability separately. |
| `PED.GET_PED_MAX_HEALTH` | [Ped.vitals](modules/Ped.md) | status-v1 | — | Read maxHealth from the current local character. Keep a missing observation separate from zero health. |
| `PLAYER.GET_PLAYER_PED` | [Player.ped](modules/Player.md) | story-v1 | — | Only the local player is available. There is no player index argument. |
| `PLAYER.GET_PLAYER_WANTED_LEVEL` | [Player.pursuit](modules/Player.md) | status-v1 | status-v1 | Read level from the local pursuit state. Search activity may outlast visible stars. |
| `GRAPHICS.GET_SCREEN_COORD_FROM_WORLD_COORD` | [Graphics.project](modules/Graphics.md) | — | — | Project in a draw callback. The result uses logical points and may be absent outside the view. |
| `PED.GET_SEAT_PED_IS_USING` | [Ped.seat](modules/Ped.md) | rider-v1 | rider-v1 | Read the confirmed local seat. Driver is zero. Do not copy seat numbers from another interface. |
| `VEHICLE.GET_VEHICLE_BODY_HEALTH` | [Vehicle.condition](modules/Vehicle.md) | — | — | Read the normalized body value from vehicle condition. |
| `VEHICLE.GET_VEHICLE_CLASS` | [Vehicle.class](modules/Vehicle.md) | — | — | Read a broad vehicle family as a public enum. |
| `VEHICLE.GET_VEHICLE_ENGINE_HEALTH` | [Vehicle.condition](modules/Vehicle.md) | — | — | Read the normalized engine value if the vehicle exposes one. |
| `VEHICLE.GET_VEHICLE_NUMBER_OF_PASSENGERS` | [Vehicle.seats](modules/Vehicle.md) | — | — | Count occupied passenger seats. Exclude the driver and reserved empty seats. |
| `PED.GET_VEHICLE_PED_IS_USING` | [Player.vehicle](modules/Player.md) | hud-v1 | canvas-v4 | Only the local seated player is supported. There is no last vehicle fallback. |
| `PAD.IS_CONTROL_JUST_PRESSED` | [Input.pressed](modules/Input.md) | hud-v1 | canvas-v4 | Check a named controller button on its up to down transition in tick. |
| `PAD.IS_CONTROL_JUST_RELEASED` | [Input.released](modules/Input.md) | hud-v1 | canvas-v4 | Observe the down to up transition. Loss of input does not generate a release. |
| `PAD.IS_CONTROL_PRESSED` | [Input.held](modules/Input.md) | hud-v1 | canvas-v4 | Use a named button while input is available. The game also receives it. |
| `PAD.IS_CONTROL_RELEASED` | [Input.released](modules/Input.md) | hud-v1 | — | Read the up state of a routed button each tick using the second argument true. A disconnected or unrouted controller returns false. Use the just released adapter for an edge. |
| `ENTITY.IS_ENTITY_A_PED` | [Entity.asPed](modules/Entity.md) | status-v1 | status-v1 | Narrow a live reference. A successful result with no character denotes a different family. |
| `ENTITY.IS_ENTITY_A_VEHICLE` | [Entity.asVehicle](modules/Entity.md) | status-v1 | status-v1 | Narrow a live reference and check for a vehicle before using vehicle operations. |
| `ENTITY.IS_ENTITY_PLAYING_ANIM` | [Animation.current](modules/Animation.md) | motion-v1 | motion-v1 | Compare clip with a public preset ID. An absent sample gives no information about other animations. |
| `ENTITY.IS_ENTITY_VISIBLE` | [Entity.visible](modules/Entity.md) | — | — | Read the visibility flag. It says nothing about camera occlusion. |
| `PED.IS_PED_IN_ANY_VEHICLE` | [Player.vehicle](modules/Player.md) | hud-v1 | canvas-v4 | A current vehicle means the local player has a confirmed seat. Entering a vehicle is insufficient. |
| `PED.IS_PED_IN_VEHICLE` | [Entity.same](modules/Entity.md) | status-v1 | — | Compare the confirmed local occupant vehicle with a current VehicleRef. Use only handles from this player. A stale reference is an error. This does not test an attempted entry. |
| `PED.IS_PED_RAGDOLL` | [Ped.isRagdoll](modules/Ped.md) | rider-v1 | rider-v1 | Read the local character only. A missing sample has no confirmed ragdoll state. |
| `PED.IS_PED_SITTING_IN_ANY_VEHICLE` | [Ped.vehicle](modules/Ped.md) | status-v1 | — | Check whether the local character has a confirmed vehicle. This does not distinguish the driver from passengers or report entry progress. |
| `PLAYER.IS_PLAYER_CONTROL_ON` | [Player.hasControl](modules/Player.md) | — | — | Check the local character control state separately from SDK input availability. |
| `PLAYER.IS_PLAYER_WANTED_LEVEL_GREATER` | [Player.pursuit](modules/Player.md) | status-v1 | — | Compare the current local wanted level to an integer from zero to six. An unavailable reading returns nil. The comparison is strictly greater. |
| `MAP.IS_WAYPOINT_ACTIVE` | [World.waypoint](modules/World.md) | story-v1 | canvas-v4 | A successful read with a position means a waypoint exists. Handle errors separately from absence. |
| `PLAYER.PLAYER_PED_ID` | [Player.ped](modules/Player.md) | story-v1 | canvas-v4 | Obtain a temporary local character reference. Read it again after a character switch. |
| `MAP.REMOVE_BLIP` | [Lease.release](modules/Lease.md) | map-v1 | — | Release your own marker lease. The player waypoint and other mods remain untouched. |
| `MAP.SET_BLIP_COORDS` | [Blip.move](modules/Blip.md) | map-v1 | canvas-v4 | Move a fixed marker owned by this mod. Await the edit before sending another one. |
| `MAP.SET_BLIP_SPRITE` | [Blip.restyle](modules/Blip.md) | map-v1 | canvas-v4 | Replace the full style of an owned marker using a public icon. Keep the other style fields. |
| `CLOCK.SET_CLOCK_TIME` | [World.clockAt](modules/World.md) | — | — | Submit a complete story clock value and hold the override through a lease. |
| `ENTITY.SET_ENTITY_ALPHA` | [Entity.opacity](modules/Entity.md) | — | — | Use a temporary opacity lease. Restrictions apply while transporting the player. |
| `ENTITY.SET_ENTITY_COORDS` | [Entity.move](modules/Entity.md) | — | — | Submit a complete pose for an eligible owned entity near the player. Clearance checks apply. |
| `ENTITY.SET_ENTITY_HEALTH` | [Player.heal](modules/Player.md) | story-v1 | — | Only healing of the living local player is supported. Use a full heal on limited profiles. No absolute setter. |
| `ENTITY.SET_ENTITY_INVINCIBLE` | [Player.invincible](modules/Player.md) | story-v1 | — | Only local player protection is available in this workflow. Use a scoped lease. |
| `ENTITY.SET_ENTITY_VELOCITY` | [Physics.setVelocity](modules/Physics.md) | — | — | Use the bounded velocity task on an eligible owned entity and check its result. |
| `PLAYER.SET_MAX_WANTED_LEVEL` | [Player.limitWanted](modules/Player.md) | pursuit-v1 | — | Acquire a temporary cap for new pursuit levels. Existing pursuit history is retained. Release the lease to restore the prior ceiling. |
| `PED.SET_PED_CAN_RAGDOLL` | [Player.suppressRagdoll](modules/Player.md) | story-v1 | canvas-v4 | For the false case request a suppression lease on the local player. Release it to end suppression. |
| `PED.SET_PED_INTO_VEHICLE` | [Player.enter](modules/Player.md) | — | — | Request entry for the local player only. Check the task result and do not assume immediate entry. |
| `PLAYER.SET_PLAYER_INVINCIBLE` | [Player.invincible](modules/Player.md) | story-v1 | canvas-v4 | Request a protection lease for the local player. Release only the lease held by this mod. |
| `GRAPHICS.SET_SCRIPT_GFX_DRAW_ORDER` | [Draw.layer](modules/Draw.md) | hud-v1 | — | Select the layer for subsequent SDK drawing in this callback. The integer range is minus 128 to 127. Lower layers draw first. Check the second return for errors. Game HUD priority stays unchanged. |
| `MISC.SET_TIME_SCALE` | [World.slowMotion](modules/World.md) | story-v1 | canvas-v4 | Request a temporary multiplier from 0.05 to 1. Release the resulting lease to restore the prior state. |
| `VEHICLE.SET_VEHICLE_ENGINE_ON` | [Vehicle.engine](modules/Vehicle.md) | — | — | Request a temporary engine state for an operable vehicle. Release the lease when done. |
| `VEHICLE.SET_VEHICLE_FIXED` | [Vehicle.repair](modules/Vehicle.md) | story-v1 | canvas-v4 | Request a repair while driving the vehicle. Check the task result for confirmation. |
| `VEHICLE.SET_VEHICLE_LIGHTS` | [Vehicle.lights](modules/Vehicle.md) | — | — | Acquire a temporary headlight mode on a compatible vehicle. |
| `VEHICLE.SET_VEHICLE_ON_GROUND_PROPERLY` | [Vehicle.upright](modules/Vehicle.md) | — | — | Request an upright position only on clear ground for a stationary unoccupied road vehicle. |
| `TASK.TASK_ENTER_VEHICLE` | [AI.enter](modules/AI.md) | — | — | Request that an eligible character enter a free zero based seat. Await completion. |
| `TASK.TASK_LEAVE_VEHICLE` | [AI.leave](modules/AI.md) | — | — | Request that an eligible character leave a vehicle. Await completion. |
| `MAP._BLIP_SET_STYLE` | [Blip.restyle](modules/Blip.md) | map-v1 | — | Replace the complete style of an owned marker. Supply a BlipStyle record and wait for confirmation. This does not append a modifier. |
| `MAP._GET_ACTIVE_WAYPOINT_COORDS` | [World.waypoint](modules/World.md) | story-v1 | — | Read the active waypoint or nil when absent. On the story host z is zero because altitude is unknown. Use only x and y for navigation. |
| `ENTITY._GET_ENTITY_MASS` | [Physics.mass](modules/Physics.md) | — | — | Read mass in kilograms where available. Nonphysical entities may have no reported value. |
| `MISC._VECTOR_DISTANCE` | [Math.distance](modules/Math.md) | hud-v1 | — | Return the straight line distance between two Vec3 values in their original units. The vertical component counts. |
| `MISC._VECTOR_DOT` | [Math.dot](modules/Math.md) | hud-v1 | — | Return the scalar dot product of two Vec3 values. The vectors retain their original lengths. |
| `MISC._VECTOR_NORMALIZE` | [Math.normalize](modules/Math.md) | hud-v1 | — | Return a unit Vec3. Check the error before using the result. A zero vector has no direction. |

## Optional Luau framework spellings

Use `migrate --framework gta6`. The following workflows require a manual rewrite. Receiver types are assumptions. None of these spellings is a runtime alias.

| Source pattern | Suggested operation | Earliest profile | Scope |
| --- | --- | --- | --- |
| `game.Vehicle.spawn` | [Vehicle.spawn](modules/Vehicle.md) | — | Requires a complete public spawn specification and task confirmation. Model availability varies. |
| `game.clock.add` | [World.advance](modules/World.md) | clock-v1 | Convert hours, minutes and seconds to a single positive interval. |
| `game.clock.time` | [World.clock](modules/World.md) | story-v1 | Read hour, minute and second from one record with named fields. |
| `game.mod` | [Events.onStart](modules/Events.md) | hud-v1 | Create a manifest and an entry file. Register callbacks once and hold script state locally. |
| `game.player.clearWanted` | [Player.clearPursuit](modules/Player.md) | pursuit-v1 | Wait for confirmation before displaying success. |
| `game.player.maxWanted` | [Player.pursuit](modules/Player.md) | status-v1 | Read maximum only when the pursuit state exists. |
| `game.player.ped` | [Player.ped](modules/Player.md) | story-v1 | Obtain the current local character. Its reference can expire. |
| `game.player.ped():heal` | [Player.heal](modules/Player.md) | story-v1 | Request a full local heal and check the task result. Do not retain the old character. |
| `game.player.setMaxWanted` | [Player.limitWanted](modules/Player.md) | pursuit-v1 | Hold the cap as a lease. Release your own lease instead of writing a saved value. |
| `game.player.teleport` | [Player.teleport](modules/Player.md) | — | A free destination needs a supported teleport task. For travel to the active waypoint only, check Player.teleportToWaypoint separately. |
| `game.player.vehicle` | [Player.vehicle](modules/Player.md) | hud-v1 | Check for a confirmed seat before using an occupied vehicle. |
| `game.player.wantedLevel` | [Player.pursuit](modules/Player.md) | status-v1 | Read level only when the local pursuit state exists. |
| `game.world.findGround` | [World.ground](modules/World.md) | — | Start a downward query from a known position and check the result after completion. |
| `game.world.setTimeScale` | [World.slowMotion](modules/World.md) | story-v1 | Retain the temporary lease. Release it before changing scale or ending the effect. |
| `game.world.waypoint` | [World.waypoint](modules/World.md) | story-v1 | Check for absence. A waypoint height cannot establish a walkable surface. |
| `m.every` | [Timer.every](modules/Timer.md) | hud-v1 | Retain the subscription. Check local toggle state inside the handler. |
| `m.log` | [Debug.log](modules/Debug.md) | hud-v1 | Log short public messages without personal data. |
| `m.onHold` | [Input.heldMs](modules/Input.md) | hud-v1 | Fire once when held time reaches the threshold and reset on release or lost input. |
| `m.onKey` | [Input.pressed](modules/Input.md) | hud-v1 | Choose a named button or chord and check the transition during a tick. |
| `m.onRelease` | [Input.released](modules/Input.md) | hud-v1 | Cache hold duration before release and ignore input interruptions. |
| `m.onStop` | [Events.onStop](modules/Events.md) | story-v1 | Release effects during cleanup. Never submit new gameplay requests in the stop callback. |
| `m.toggle` | [Input.pressed](modules/Input.md) | hud-v1 | Keep a local boolean and explicitly implement both activation and cleanup. |
| `m.warn` | [Debug.warn](modules/Debug.md) | hud-v1 | Report the operation and its public error code. |
| `ped:equals` | [Entity.same](modules/Entity.md) | status-v1 | Compare live typed identities after converting both references. Reacquire stale references. |
| `ped:heading` | [Entity.pose](modules/Entity.md) | — | Obtain the rotation and check the orientation convention before deriving heading. |
| `ped:heal` | [Player.heal](modules/Player.md) | story-v1 | Only for the local player. Request full healing and check the task result. |
| `ped:health` | [Player.vitals](modules/Player.md) | status-v1 | For the local player read health after checking for an absent snapshot. |
| `ped:maxHealth` | [Player.vitals](modules/Player.md) | status-v1 | For the local player read maxHealth from the same vitals record. |
| `ped:offset` | [Entity.offset](modules/Entity.md) | — | Convert a local displacement to world coordinates for the referenced character. |
| `ped:position` | [Player.position](modules/Player.md) | hud-v1 | Only for the local player. Other characters require a separate entity workflow. |
| `ped:putInto` | [Player.enter](modules/Player.md) | — | Only for local player entry. Ensure a seat is available before submitting a request. |
| `ped:setCanRagdoll` | [Player.suppressRagdoll](modules/Player.md) | story-v1 | Only suppress new falls on the local character. Release the lease to allow falls again. |
| `ped:setInvincible` | [Player.invincible](modules/Player.md) | story-v1 | Only protect the local character. Keep the granted lease for as long as needed. |
| `ui.button` | [Draw.rect](modules/Draw.md) | hud-v1 | Implement focus and activation with local state. Render the label and background during draw. |
| `ui.checkbox` | [Draw.rect](modules/Draw.md) | hud-v1 | Manage selection and toggles during tick. Draw the checked state separately. |
| `ui.defer` | [Events.onTick](modules/Events.md) | hud-v1 | Queue a local action for a later tick. Check permissions again before submitting it. |
| `ui.onFrame` | [Events.onDraw](modules/Events.md) | hud-v1 | Register a draw callback. Prepare gameplay state during tick. |
| `ui.separator` | [Draw.rect](modules/Draw.md) | hud-v1 | Use a narrow solid rectangle for a horizontal or vertical rule. |
| `ui.text` | [Draw.text](modules/Draw.md) | hud-v1 | Render a cached label in logical points. Measure it when supported. |
| `ui.window` | [Draw.rect](modules/Draw.md) | hud-v1 | Build the frame and navigation yourself. Keep positions inside the safe area. |
| `vector.create` | [Math.vec3](modules/Math.md) | hud-v1 | Wrap three finite coordinates in a public vector record. |
| `veh:health` | [Vehicle.condition](modules/Vehicle.md) | — | Separate body and engine condition. The normalized values differ from health points. |
| `veh:maxHealth` | [Vehicle.condition](modules/Vehicle.md) | — | The condition fields are normalized. Do not compare them with absolute health points. |
| `veh:repair` | [Vehicle.repair](modules/Vehicle.md) | story-v1 | Confirm the local player is driving and wait for the repair result. |
