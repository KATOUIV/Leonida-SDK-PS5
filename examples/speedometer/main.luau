-- Proposed API. Keep UI independent from the host menu and from game writes.
local L = require("@leonida/sdk")
local bg = L.Color.rgba(12, 21, 33, 224)
local ink = L.Color.rgba(233, 245, 255)
local accent = L.Color.rgba(88, 229, 189)
assert(bg and ink and accent, "Invalid speedometer palette")
local kmh: number? = nil

L.Events.onTick(function()
    kmh = nil
    if not L.SDK.has("player.read") or not L.SDK.has("vehicle.read") then return end
    local vehicle = L.Player.vehicle()
    if not vehicle then return end
    local speed = L.Vehicle.speed(vehicle)
    if speed then kmh = math.floor(speed * 3.6 + 0.5) end
end)

L.Events.onDraw(function()
    if not kmh or not L.SDK.has("graphics.draw") then return end
    local safe = L.Graphics.safeArea()
    if not safe or safe.width < 228 or safe.height < 88 then return end
    local x = safe.x + safe.width - 228
    local y = safe.y + safe.height - 88
    local panel = L.Math.rect(x, y, 228, 88)
    local position = L.Math.vec2(x + 16, y + 10)
    if not panel or not position then return end
    L.Draw.rect(panel, bg, 14)
    L.Draw.text(string.format("%03d km/h", kmh), position, ink, {size = 32})
    local ratio = L.Math.clamp(kmh / 240, 0, 1)
    if ratio and ratio > 0 then
        local bar = L.Math.rect(x + 16, y + 66, 196 * ratio, 6)
        if bar then L.Draw.rect(bar, accent, 3) end
    end
end)
