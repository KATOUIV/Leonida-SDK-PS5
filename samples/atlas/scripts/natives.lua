-- Leonida SDK Community License 1.0 | Copyright (c) 2026 LeonidaSDK rights holders.
-- Keep this notice. Anyone may use and share included SDK code free of charge as part of this mod.
-- No paid mods, commercial use or separate SDK redistribution. Keep .grant files private.
-- The mod author's own rights and mandatory rights under applicable law remain unchanged.
-- SDK signatures and local story scope only. Review each permission and phase.
local L = require("@leonida/sdk")
local N = {}

local function extra(op)
    return nil, {code="INVALID_ARGUMENT", operation=op, retryable=false, message="Too many arguments"}
end

-- BLIP_ADD_FOR_COORDS(position:Vec3, style:BlipStyle) -> Task<Lease>, Error?
-- Supply a position and a complete public style. Await the task and retain the resulting lease.
function N.BLIP_ADD_FOR_COORDS(position, style, ...)
    if select("#", ...) > 0 then return extra("Blip.place") end
    return L.Blip.place(position, style)
end

-- DOES_BLIP_EXIST(lease:Lease) -> boolean, Error?
-- Check whether your own marker lease remains active. This cannot inspect other markers.
function N.DOES_BLIP_EXIST(lease, ...)
    if select("#", ...) > 0 then return extra("Lease.active") end
    return L.Lease.active(lease, "Blip")
end

-- GET_CLOCK_HOURS() -> integer, Error?
-- Read hour from the story clock, in the range 0 to 23.
function N.GET_CLOCK_HOURS(...)
    if select("#", ...) > 0 then return extra("World.clock") end
    local value, err = L.World.clock()
    if err then return nil, err end
    return value and value.hour, nil
end

-- GET_CLOCK_MINUTES() -> integer, Error?
-- Read minute from the same clock snapshot as hour.
function N.GET_CLOCK_MINUTES(...)
    if select("#", ...) > 0 then return extra("World.clock") end
    local value, err = L.World.clock()
    if err then return nil, err end
    return value and value.minute, nil
end

-- GET_ENTITY_COORDS() -> Vec3?, Error?
-- Read only the local character position in metres. Handle an absent character during transitions.
function N.GET_ENTITY_COORDS(...)
    if select("#", ...) > 0 then return extra("Player.position") end
    return L.Player.position()
end

-- REMOVE_BLIP(lease:Lease) -> boolean, Error?
-- Release your own marker lease. The player waypoint and other mods remain untouched.
function N.REMOVE_BLIP(lease, ...)
    if select("#", ...) > 0 then return extra("Lease.release") end
    return L.Lease.release(lease, "Blip")
end

-- SET_BLIP_SPRITE(marker:Lease, style:BlipStyle) -> Task<boolean>, Error?
-- Replace the full style of an owned marker using a public icon. Keep the other style fields.
function N.SET_BLIP_SPRITE(marker, style, ...)
    if select("#", ...) > 0 then return extra("Blip.restyle") end
    return L.Blip.restyle(marker, style)
end

return N
