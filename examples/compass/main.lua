-- Canvas v6. All directions refer to the left stick in screen space.
local L = require("@leonida/sdk")
if not L.SDK.supports("Input.stick") or not L.SDK.supports("Draw.rotate") then return end

local rim = L.Color.hex("#485470")
local panel = L.Color.hex("#111A2CFB")
local face = L.Color.hex("#080F1D")
local scale = L.Color.hex("#344560")
local muted = L.Color.hex("#A8BBD3")
local white = L.Color.hex("#F3F8FF")
local mint = L.Color.hex("#66F4D6")
local jade = L.Color.hex("#1BAF9E")
local ember = L.Color.hex("#FF9668")
local rust = L.Color.hex("#BF5941")
local atan2 = math.atan2 or math.atan
local sectors = {"UP", "UP RIGHT", "RIGHT", "DOWN RIGHT", "DOWN", "DOWN LEFT", "LEFT", "UP LEFT"}
local sample

local function enabled()
    return L.SDK.has("graphics.draw") and L.SDK.has("input.read")
end

L.Events.onTick(function()
    sample = nil
    if not enabled() then return end
    -- A disconnected or temporarily unavailable controller has no measured travel.
    if not L.Input.available() then
        sample = {name = "NO INPUT", value = "--", color = ember}
        return
    end
    local stick, err = L.Input.stick("left", 0.10)
    if err or not stick then return end
    local length = math.min(1, math.sqrt(stick.x * stick.x + stick.y * stick.y))
    if length == 0 then
        sample = {name = "CENTERED", value = "0%", color = muted}
        return
    end

    -- Screen Y grows downward. Up is zero degrees and right is 90.
    -- Only the caption snaps to a sector. The needle tracks the exact angle.
    local angle = math.deg(atan2(stick.x, -stick.y)) % 360
    local sector = math.floor((angle + 22.5) / 45) % 8 + 1
    sample = {
        angle = angle, travel = length, name = sectors[sector], color = mint,
        value = string.format("%d%%", math.floor(length * 100 + 0.5))
    }
end)

L.Events.onDraw(function()
    if not sample or not enabled() then return end
    local area, err = L.Graphics.safeArea()
    if err or not area or area.width < 376 or area.height < 440 then return end
    local x, y = area.x + 20, area.y + area.height - 420
    local cx, cy = x + 168, y + 190
    local center = L.Math.vec2(cx, cy)
    local function point(dx, dy) return L.Math.vec2(cx + dx, cy + dy) end

    L.Draw.rect(L.Math.rect(x, y, 336, 400), rim, 24)
    L.Draw.rect(L.Math.rect(x + 2, y + 2, 332, 396), panel, 22)
    L.Draw.circle(center, 142, scale)
    L.Draw.circle(center, 140, face)
    for i = 0, 3 do
        L.Draw.arc(center, 136, i * 90 + 5, 80, scale, 3)
    end
    for i = 0, 15 do
        local angle = i * math.pi / 8
        local dx, dy = math.cos(angle), math.sin(angle)
        local major = i % 4 == 0
        local inner = major and 91 or 98
        L.Draw.line(point(dx * inner, dy * inner), point(dx * 105, dy * 105),
            major and white or muted, major and 4 or 2)
    end

    -- Build the needle upright in two facets per end, then rotate it as a unit.
    if sample.angle ~= nil then
        local _, pushError = L.Draw.push()
        if pushError then return end
        local _, turnError = L.Draw.rotate(sample.angle, center)
        if not turnError then
            local tip, tail = point(0, -85), point(0, 65)
            local left, right = point(-15, 0), point(15, 0)
            L.Draw.arc(center, 136, 257, 26, mint, 6)
            L.Draw.polygon({tip, center, left}, mint)
            L.Draw.polygon({tip, right, center}, jade)
            L.Draw.polygon({tail, left, center}, ember)
            L.Draw.polygon({tail, center, right}, rust)
            L.Draw.rect(L.Math.rect(cx - 5, cy + 33, 10, 4), face)
        end
        L.Draw.pop()
    end
    L.Draw.circle(center, 17, panel)
    L.Draw.circle(center, 12, sample.color)
    L.Draw.circle(center, 6, face)

    -- The face and its labels stay fixed while the needle turns.
    local function text(value, dx, dy, size, color, align)
        L.Draw.text(value, L.Math.vec2(x + dx, y + dy), color, {size = size, align = align})
    end
    text("COMPASS", 22, 14, 21, white, "left")
    text("LEFT STICK", 314, 18, 16, muted, "right")
    text("U", 168, 58, 18, white, "center")
    text("R", 289, 179, 18, white, "center")
    text("D", 168, 300, 18, white, "center")
    text("L", 47, 179, 18, white, "center")
    text(sample.name, 22, 343, 22, sample.color, "left")
    text(sample.value, 314, 343, 22, white, "right")
    L.Draw.rect(L.Math.rect(x + 22, y + 378, 292, 5), scale, 2)
    if sample.travel then
        local width = 292 * sample.travel
        L.Draw.rect(L.Math.rect(x + 22, y + 378, width, 5), mint, math.min(2, width / 2))
    end
end)
