-- canvas-v1. Positions below are local to the panel, in reference points.
local L = require("@leonida/sdk")
local width, height = 472, 218

local function hex(code)
    local color, err = L.Color.hex(code)
    assert(color, err and err.message)
    return color
end

local function point(x, y)
    local value, err = L.Math.vec2(x, y)
    assert(value, err and err.message)
    return value
end

local function rect(x, y, w, h)
    local value, err = L.Math.rect(x, y, w, h)
    assert(value, err and err.message)
    return value
end

local shadow = hex("#030A1880")
local ink = hex("#101B2DF8")
local border = hex("#38506A")
local badge = hex("#20324A")
local white = hex("#F4FAFF")
local muted = hex("#B4C7DD")
local mint = hex("#68F5CC")
local blue = hex("#85ACFF")
local amber = hex("#FFCB77")

local function label(value, x, y, size, color)
    L.Draw.text(value, point(x, y), color, {size = size})
end

local function drawPanel(elapsed, running, connected)
    local area = L.Graphics.safeArea()
    if not area then return end
    local scale = math.min(1, area.width / (width + 32), area.height / (height + 32))
    if scale < 0.6 then return end

    local state, accent, action = "READY", blue, "Start"
    if not connected then
        state, accent = "NO INPUT", amber
    elseif running then
        state, accent, action = "RUNNING", mint, "Pause"
    elseif elapsed > 0 then
        state, accent, action = "PAUSED", amber, "Resume"
    end

    -- Split once so the seconds and hundredths roll over together.
    local total = math.floor(elapsed * 100 + 0.000001)
    local clock = string.format("%02d:%02d:%02d",
        math.floor(total / 360000), math.floor(total / 6000) % 60, math.floor(total / 100) % 60)
    local size = 72 * 8 / #clock

    local origin = L.Math.vec2(area.x + area.width - (width + 16) * scale, area.y + 16 * scale)
    if not origin then return end
    L.Draw.push()
    L.Draw.translate(origin)
    L.Draw.scale(scale)

    -- 12 rectangles including the four edges and the eight gradient strips,
    -- plus 4 fills, one moving line and up to 7 labels.
    local face = rect(0, 0, width, height)
    L.Draw.rect(rect(0, 7, width, height), shadow)
    L.Draw.rect(face, ink)
    L.Draw.outline(face, border, 2, 0)
    label("TIME TRIAL", 24, 21, 21, muted)
    L.Draw.rect(rect(320, 16, 128, 32), badge, 16)
    L.Draw.rect(rect(335, 27, 10, 10), accent, 5)
    label(state, 355, 23, 18, accent)

    label(clock, 22, 126 - size * 0.8, size, white)
    label(string.format(".%02d", total % 100), 375, 94, 40, accent)

    -- A sweep traverses the full rail once per minute.
    L.Draw.gradient(rect(24, 152, 424, 6), mint, blue, "horizontal")
    local cursor = 26 + 420 * (total % 6000) / 6000
    L.Draw.line(point(cursor, 146), point(cursor, 164), white, 4)

    if connected then
        label("L1 + R1", 24, 180, 17, accent)
        label("RIGHT  " .. action, 142, 180, 17, white)
        label("DOWN  Reset", 332, 180, 17, muted)
    else
        label("Waiting for controller input", 24, 180, 17, muted)
    end
    L.Draw.pop()
end

return drawPanel
