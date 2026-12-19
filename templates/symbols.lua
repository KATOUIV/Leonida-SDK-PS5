-- A two-page reference card. Keep scripts/symbols and replace the layout freely.
local L = require("@leonida/sdk")
local S = require("./scripts/symbols")
local panel = assert((L.Color.hex("#0E182BF7")))
local white = assert((L.Color.hex("#F3F8FF")))
local muted = assert((L.Color.hex("#B6C7E0")))
local aqua = assert((L.Color.hex("#75EDD8")))
local gold = assert((L.Color.hex("#FFC577")))
local buttons = true
assert((L.Timer.every(5000, function() buttons = not buttons end)))

L.Events.onDraw(function()
    if not L.SDK.has("graphics.draw") then return end
    local area = L.Graphics.safeArea()
    if not area or area.width < 700 or area.height < 472 then return end
    local x = area.x + (area.width - 660) / 2
    local y = area.y + (area.height - 432) / 2
    local list = buttons and S.buttons or S.icons
    local accent = buttons and aqua or gold
    L.Draw.rect({x=x,y=y,width=660,height=432},panel,22)
    L.Draw.rect({x=x+30,y=y+29,width=5,height=24},accent,2)
    L.Draw.text(buttons and "CONTROLLER" or "INTERFACE",{x=x+50,y=y+25},white,{size=25})
    L.Draw.text(buttons and "01 / 02" or "02 / 02",{x=x+541,y=y+28},accent,{size=19})
    L.Draw.rect({x=x+28,y=y+78,width=604,height=2},muted,1)
    for i, name in ipairs(list) do
        assert(type(name) == "string")
        local cx = x + 84 + ((i-1) % 5) * 123
        local cy = y + 134 + math.floor((i-1) / 5) * 106
        local ok = S.draw(name, cx, cy, 44, accent, panel)
        if not ok then break end
        L.Draw.text(name,{x=cx,y=cy+31},white,{size=17,align="center"})
    end
end)
