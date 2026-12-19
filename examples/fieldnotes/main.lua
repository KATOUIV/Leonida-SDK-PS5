-- Field Notes for Map v1 and the full simulator. The game still receives these buttons.
-- Hold L1 + L2 with R1 released and tap Square at a promising site. Tap Square again to move it.
-- Cross switches between a candidate and base camp. Triangle tags the car you
-- are sitting in or removes its tag. Circle clears both notes, leaving your waypoint.
local L = require("@leonida/sdk")
local scout = {icon = "flag", label = "Scout site", color = L.Color.hex("#FFB54A")}
local camp = {icon = "star", label = "Base camp", color = L.Color.hex("#42D6A4"), scale = 1.25}
local car = {icon = "car", label = "Field car", color = L.Color.hex("#80AFFF"), scale = 1.1}

local site, vehicle
local confirmed = false
local pending, action

-- Only one edit at a time. Store a lease or change status after success.
local function submit(kind, task, err)
    if err then L.Debug.warn(err.code) return end
    pending, action = task, kind
end

local function collect()
    if not pending then return end
    local status, err = L.Task.status(pending)
    if err then
        L.Debug.warn(err.code)
    elseif status == "pending" then
        return
    else
        local result, failure = L.Task.result(pending)
        if failure then
            L.Debug.warn(failure.code)
        elseif action == "place" then
            site, confirmed = result, false
        elseif action == "track" then
            vehicle = result
        elseif action == "restyle" and result then
            confirmed = not confirmed
        end
        -- A move keeps the original marker lease and its current style.
    end
    pending, action = nil, nil
end

local function clear()
    if site then L.Lease.release(site) end
    if vehicle then L.Lease.release(vehicle) end
    site, vehicle, confirmed = nil, nil, false
end

local function toggleCar()
    if vehicle then
        L.Lease.release(vehicle)
        vehicle = nil
        return
    end
    if not L.SDK.has("vehicle.read") or not L.SDK.supports("Blip.track") then return end
    local occupied, err = L.Player.vehicle()
    if err then L.Debug.warn(err.code) return end
    if not occupied then L.Debug.warn("Get in a car to tag it first.") return end
    local target, lookupError = L.Vehicle.entity(occupied)
    if lookupError then L.Debug.warn(lookupError.code) return end
    submit("track", L.Blip.track(target, car))
end

L.Events.onTick(function()
    collect()
    if site and not L.Lease.active(site) then site, confirmed = nil, false end
    if vehicle and not L.Lease.active(vehicle) then vehicle = nil end
    if not L.SDK.has("blip.write") or not L.SDK.has("input.read") then
        clear()
        return
    end
    -- Dial opens on L1 + R1 + Square before its input reservation takes effect.
    if pending or L.Input.held("r1") or not (L.Input.held("l1") and L.Input.held("l2")) then return end

    if L.Input.pressed("circle") then
        clear()
    elseif L.Input.pressed("cross") and site then
        submit("restyle", L.Blip.restyle(site, confirmed and scout or camp))
    elseif L.Input.pressed("square") and L.SDK.has("player.read") then
        local here, err = L.Player.position()
        if err then L.Debug.warn(err.code) return end
        if not here then return end
        if site then
            submit("move", L.Blip.move(site, here))
        else
            submit("place", L.Blip.place(here, scout))
        end
    elseif L.Input.pressed("triangle") and L.SDK.has("player.read") then
        toggleCar()
    end
end)

L.Events.onStop(function()
    if pending then L.Task.cancel(pending) end
    clear()
end)
