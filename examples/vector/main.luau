-- Analog v1. Read the routed controller without requesting focus.
local L = require("@leonida/sdk")
if not L.SDK.supports("Input.stick") or not L.SDK.supports("Input.trigger") then return end

local width, height = 384, 270
local deadZone = 0.10

local function hex(code: string): L.Color
    local color, err = L.Color.hex(code)
    assert(color, err and err.message)
    return color
end

local function point(x: number, y: number): L.Vec2
    local value, err = L.Math.vec2(x, y)
    assert(value, err and err.message)
    return value
end

local function rect(x: number, y: number, w: number, h: number): L.Rect
    local value, err = L.Math.rect(x, y, w, h)
    assert(value, err and err.message)
    return value
end

local rim = hex("#586984")
local panel = hex("#121B2BFA")
local well = hex("#0A111F")
local grid = hex("#354660")
local white = hex("#F3F7FF")
local muted = hex("#B1BFD6")
local aqua = hex("#58E7DA")
local gold = hex("#FFBD69")
local sample: {left: L.Vec2, right: L.Vec2, l2: number, r2: number}? = nil

local function enabled()
    return L.SDK.has("graphics.draw") and L.SDK.has("input.read")
end

L.Events.onTick(function()
    -- Publish both sides together. A lost controller must not leave a frozen reading.
    sample = nil
    if not enabled() or not L.Input.available() then return end
    local left, leftError = L.Input.stick("left", deadZone)
    local right, rightError = L.Input.stick("right", deadZone)
    local l2, l2Error = L.Input.trigger("l2")
    local r2, r2Error = L.Input.trigger("r2")
    if leftError or rightError or l2Error or r2Error then return end
    if not left or not right or l2 == nil or r2 == nil then return end
    sample = {left = left, right = right, l2 = l2, r2 = r2}
end)

local function label(value: string, x: number, y: number, color: L.Color, size: number, align: L.TextAlign?)
    L.Draw.text(value, point(x, y), color, {size = size, align = align or "left"})
end

local function scope(x: number, y: number, stick: L.Vec2, trigger: number, name: string, accent: L.Color)
    local center = point(x, y)
    L.Draw.circle(center, 62, grid)
    L.Draw.circle(center, 60, well)
    L.Draw.rect(rect(x - 50, y - 1, 100, 2), grid)
    L.Draw.rect(rect(x - 1, y - 50, 2, 100), grid)

    -- Input.stick already rescales the radial range. Positive Y points down.
    local marker = point(x + 50 * stick.x, y + 50 * stick.y)
    L.Draw.circle(marker, 9, accent)
    L.Draw.circle(marker, 3, well)

    label(name, x - 72, y + 83, accent, 20)
    label(string.format("%d%%", math.floor(100 * trigger + 0.5)), x + 72, y + 83, white, 20, "right")
    L.Draw.rect(rect(x - 72, y + 118, 144, 10), grid, 5)
    -- Only the label is rounded. Even very short travel keeps a valid corner radius.
    if trigger > 0 then
        local fill = 144 * trigger
        L.Draw.rect(rect(x - 72, y + 118, fill, 10), accent, math.min(5, fill / 2))
    end
end

L.Events.onDraw(function()
    if not sample or not enabled() then return end
    local safe, err = L.Graphics.safeArea()
    if err or not safe or safe.width < width + 32 or safe.height < height + 32 then return end
    local x, y = safe.x + 16, safe.y + safe.height - height - 16
    L.Draw.rect(rect(x, y, width, height), rim, 20)
    L.Draw.rect(rect(x + 2, y + 2, width - 4, height - 4), panel, 18)
    label("VECTOR", x + 32, y + 17, white, 20)
    label("10% DEAD ZONE", x + width - 32, y + 19, muted, 16, "right")
    L.Draw.rect(rect(x + 191, y + 58, 2, 188), grid)
    scope(x + 104, y + 118, sample.left, sample.l2, "L2", aqua)
    scope(x + 280, y + 118, sample.right, sample.r2, "R2", gold)
end)
