-- Proposed API. Check the destination before requesting a one-shot move.
local L = require("@leonida/sdk")
local trip

L.Events.onTick(function()
    if trip then
        local state, err = L.Task.status(trip)
        if err then
            L.Debug.warn(err.code)
            trip = nil
        elseif state ~= "pending" then
            local moved, failure = L.Task.result(trip)
            trip = nil
            if failure then L.Debug.warn(failure.code)
            elseif moved then L.Debug.log("Arrived") end
        end
        return
    end
    if not L.SDK.has("input.read") or not L.SDK.has("world.read")
        or not L.SDK.has("player.teleport") then return end
    if not (L.Input.held("l1") and L.Input.held("r1") and L.Input.pressed("l3")) then return end
    local target, readError = L.World.waypoint()
    if not target then
        L.Debug.warn(readError and readError.code or "Set a map waypoint first")
        return
    end
    local request, errorInfo = L.Player.teleportToWaypoint()
    if request then trip = request
    elseif errorInfo then L.Debug.warn(errorInfo.code) end
end)

L.Events.onStop(function()
    if trip then L.Task.cancel(trip) end
end)
