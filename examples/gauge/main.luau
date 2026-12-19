-- Canvas v5. The needle and the illuminated track share one angle in degrees.
local L = require("@leonida/sdk")
if not L.SDK.supports("Draw.arc") or not L.SDK.supports("Draw.polygon") then return end

local function hex(value: string): L.Color
    local color = L.Color.hex(value)
    return assert(color, "Invalid palette color")
end

local start, travel, limit = 135, 270, 240
local rim = hex("#59738A")
local face = hex("#091626FA")
local track = hex("#2A4054")
local scale = hex("#BDD1E5")
local white = hex("#F6FAFF")
local mint = hex("#52EED1")
local amber = hex("#FFAA49")
local kmh: number? = nil

local function enabled()
    return L.SDK.has("graphics.draw") and L.SDK.has("player.read") and L.SDK.has("vehicle.read")
end

L.Events.onTick(function()
    kmh = nil
    if not enabled() then return end
    local vehicle, err = L.Player.vehicle()
    if err or not vehicle then return end
    local speed, speedError = L.Vehicle.speed(vehicle)
    if speedError or speed == nil then return end
    kmh = speed * 3.6
end)

local function point(x: number, y: number): L.Vec2
    return assert((L.Math.vec2(x, y)))
end

local function label(value: string, x: number, y: number, color: L.Color, size: number)
    L.Draw.text(value, point(x, y), color, {size = size, align = "center"})
end

-- Positive Y points down. A positive angle turns clockwise from three o'clock.
local function direction(degrees: number)
    local radians = degrees * math.pi / 180
    return math.cos(radians), math.sin(radians)
end

L.Events.onDraw(function()
    local speed = kmh
    if speed == nil or not enabled() then return end
    local safe, err = L.Graphics.safeArea()
    if err or not safe or safe.width < 352 or safe.height < 352 then return end
    local x, y = safe.x + safe.width - 176, safe.y + safe.height - 176
    local center = point(x, y)
    local sweep = travel * math.min(speed / limit, 1)
    local accent = speed > limit and amber or mint

    L.Draw.circle(center, 156, rim)
    L.Draw.circle(center, 154, face)
    L.Draw.arc(center, 138, start, travel, track, 12)
    if sweep > 0 then L.Draw.arc(center, 138, start, sweep, accent, 12) end

    -- One tick every 20 km/h. Only the longer marks carry numbers.
    for i = 0, 12 do
        local dx, dy = direction(start + travel * i / 12)
        local major = i % 3 == 0
        local inner = major and 114 or 121
        local a = point(x + dx * inner, y + dy * inner)
        local b = point(x + dx * 127, y + dy * 127)
        L.Draw.line(a, b, major and white or scale, major and 4 or 2)
        if major then
            label(tostring(i * 20), x + dx * 91, y + dy * 91 - 10, scale, 16)
        end
    end

    -- A short triangular pointer leaves the digital readout clear at every speed.
    local dx, dy = direction(start + sweep)
    local bx, by = x + dx * 110, y + dy * 110
    L.Draw.polygon({
        point(x + dx * 149, y + dy * 149),
        point(bx - dy * 10, by + dx * 10),
        point(bx + dy * 10, by - dx * 10)
    }, amber)

    label(tostring(math.floor(speed + 0.5)), x, y - 42, white, 62)
    label("km/h", x, y + 28, accent, 20)
    label("GAUGE", x, y + 96, scale, 16)
end)
