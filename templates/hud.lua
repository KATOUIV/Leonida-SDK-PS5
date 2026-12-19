-- A small HUD for Lua and Luau. Try changing the accent or the greeting.
local L = require("@leonida/sdk")
local shadow = L.Color.rgba(6, 18, 40, 64)
local panel = L.Color.rgba(18, 32, 53, 244)
local accent = L.Color.rgba(102, 246, 207)
local ink = L.Color.rgba(246, 250, 255)
if not (shadow and panel and accent and ink) then return end

L.Events.onDraw(function()
    if not L.SDK.has("graphics.draw") then return end
    local area, err = L.Graphics.safeArea()
    if err or not area or area.width < 224 or area.height < 120 then return end

    -- The safe area uses reference points on a canvas 1080 points high.
    local x, y = area.x + 24, area.y + 24
    local base = L.Math.rect(x, y + 4, 176, 68)
    local card = L.Math.rect(x, y, 176, 68)
    local left = L.Math.rect(x + 22, y + 25, 5, 18)
    local center = L.Math.rect(x + 31, y + 16, 5, 36)
    local right = L.Math.rect(x + 40, y + 22, 5, 24)
    local label = L.Math.vec2(x + 64, y + 19)
    if not (base and card and left and center and right and label) then return end
    L.Draw.rect(base, shadow, 14)
    L.Draw.rect(card, panel, 14)
    L.Draw.rect(left, accent, 2)
    L.Draw.rect(center, accent, 2)
    L.Draw.rect(right, accent, 2)
    L.Draw.text("HELLO", label, ink, {size = 30})
end)
