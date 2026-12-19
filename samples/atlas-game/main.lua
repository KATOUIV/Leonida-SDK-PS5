-- Symbols v1. Only a deliberate R1 + Cross can create a marker.
local L = require("@leonida/sdk")
local N = require("./scripts/natives")
local paper = assert((L.Color.hex("#F3F8FF")))
local dim = assert((L.Color.hex("#ADBED8")))
local mint = assert((L.Color.hex("#69E9D1")))
local panel = assert((L.Color.hex("#0E182BFA")))
local ink = assert((L.Color.hex("#16273F")))
local file, assetError = L.Texture.load("assets/dial.png")
local image, pending, pin
local selected, confirmed = 1160, nil
local clock, warning = "--:--", nil
local function digits(n, width)
    local s = tostring(math.floor(n))
    return ("0000"):sub(1, width - #s) .. s
end
local function id()
    return "blip." .. digits(selected, 4)
end
local function drop()
    if pending then L.Task.cancel(pending) end
    if pin then N.REMOVE_BLIP(pin) end
    pin, pending, confirmed, warning = nil, nil, nil, nil
end
L.Events.onTick(function()
    if file and L.Task.status(file) ~= "pending" then
        image, assetError = L.Task.result(file)
        file = nil
        -- The host cancels pending requests if the game suspends during startup.
        if assetError and assetError.code == "CANCELLED" and L.SDK.has("graphics.assets") then
            file, assetError = L.Texture.load("assets/dial.png")
        end
    end
    local h, m = N.GET_CLOCK_HOURS(), N.GET_CLOCK_MINUTES()
    clock = h and m and (digits(h,2) .. ":" .. digits(m,2)) or "--:--"
    if pending and L.Task.status(pending) ~= "pending" then
        local result, err = L.Task.result(pending)
        pending = nil
        if result then
            if not pin then pin = result end
            confirmed = selected
        else
            warning = err and err.code or "Unavailable"
        end
    end
    if pin and not N.DOES_BLIP_EXIST(pin) then pin, confirmed = nil, nil end
    if not L.SDK.has("input.read") or not L.Input.held("r1") then return end
    if L.Input.pressed("circle") then drop() return end
    if pending then return end
    local step = L.Input.pressed("dpadLeft") and -1 or L.Input.pressed("dpadRight") and 1
        or L.Input.pressed("dpadUp") and 100 or L.Input.pressed("dpadDown") and -100 or 0
    selected = 1 + (selected - 1 + step) % 1609
    if step ~= 0 then warning = nil end
    if not L.Input.pressed("cross") then return end
    local style = {icon="flag",sprite=id(),label="Atlas "..digits(selected,4),color=mint}
    local err
    if pin then
        pending, err = N.SET_BLIP_SPRITE(pin, style)
    else
        local pos, problem = N.GET_ENTITY_COORDS()
        if not pos then warning = problem and problem.code or "No position" return end
        -- Keep the preview clear of the player arrow.
        pending, err = N.BLIP_ADD_FOR_COORDS({x=pos.x-10,y=pos.y+12,z=pos.z}, style)
    end
    warning = err and err.code or nil
end)
L.Events.onDraw(function()
    if not L.SDK.has("graphics.draw") then return end
    local area = L.Graphics.safeArea()
    if not area or area.width < 516 or area.height < 284 then return end
    local x, y = area.x + 16, area.y + 24
    local function label(text, dx, dy, size, color)
        L.Draw.text(text,{x=x+dx,y=y+dy},color,{size=size})
    end
    local function button(name, dx)
        L.Draw.button(name,{x=x+dx,y=y+191},34)
    end
    L.Draw.rect({x=x,y=y,width=482,height=230},panel,20)
    if image then L.Draw.image(image,{x=x+25,y=y+25,width=64,height=64}) end
    label("ATLAS",108,25,26,paper)
    label(assetError and assetError.code or "MAP SPRITES",109,60,15,mint)
    label(clock,374,32,22,dim)
    L.Draw.rect({x=x+23,y=y+105,width=436,height=50},ink,10)
    L.Draw.blip(id(),{x=x+52,y=y+130},38)
    label(id(),85,116,22,paper)
    local status = warning or (pending and "Pending") or (confirmed == selected and "On map")
        or (pin and "Change") or "Ready"
    label(status,254,119,17,mint)
    button("r1",39)
    label("+",62,178,18,dim)
    button("dpadLeft",98)
    button("dpadRight",132)
    label("ID",154,180,16,dim)
    button("cross",217)
    label(pin and "Apply" or "Place",241,180,16,paper)
    button("circle",354)
    label("Clear",378,180,16,paper)
end)
L.Events.onStop(function()
    drop()
    if image then L.Texture.release(image) end
end)
