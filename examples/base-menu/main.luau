-- Leonida SDK Community License 1.0 | Copyright (c) 2026 LeonidaSDK rights holders.
-- Keep this notice. Anyone may use and share included SDK code free of charge as part of this mod.
-- No paid mods, commercial use or separate SDK redistribution. Keep .grant files private.
-- The mod author's own rights and mandatory rights under applicable law remain unchanged.

-- Base Menu • Edit the theme, page tables and defaults below. No external assets.
-- Hold L1 and press R3 with R1 released. Circle returns or closes the menu.
local L = require("@leonida/sdk")
if not L.SDK.supports("Input.focus") or not L.SDK.supports("Draw.button") then return end

-- 1. Branding, layout and initial values. Positions use a 1920 x 1080 canvas.
local title, subtitle, link = "BASE MENU", "LeonidaSDK", "https://goodfeelings.cc"
local width, header, rowHeight, footer, visible = 536, 148, 53, 61, 10
local capture = true -- Reserve only the D-pad, Cross and Circle during navigation.
local function color(hex: string): L.Color
    return assert((L.Color.hex(hex)))
end
local white, black = color("#FFFFFF"), color("#0A0B0F")
local themes = {
    {name="Red",     bar=color("#F52535"), dark=color("#86191C"), light=color("#B33235")},
    {name="Blue",    bar=color("#227BED"), dark=color("#10336B"), light=color("#17579C")},
    {name="Emerald", bar=color("#00926E"), dark=color("#074338"), light=color("#106C57")},
    {name="Violet",  bar=color("#8952E6"), dark=color("#402365"), light=color("#66399B")},
    {name="Orange",  bar=color("#E05817"), dark=color("#772B10"), light=color("#A54921")}
}
local rates = {"Slow", "Normal", "Fast"}
local intervals = {205, 135, 95}
local durations = {226, 164, 112}
local function defaults()
    return {theme=1, opacity=80, smooth=true, rate=2, sounds=true, guide=true,
            glow=true, subtitle=true, size=48, right=false, x=16, y=16, scale=80}
end
local style = defaults()

-- 2. Add rows by key. Put a page name in 'page' to make a submenu.
type Row = {key:string, label:string, page:string?}
local pages: {[string]:{Row}} = {
    Main = {
        {key="header", label="Header style", page="Header"},
        {key="layout", label="Layout", page="Layout"},
        {key="theme", label="Accent color"},
        {key="opacity", label="Panel opacity"},
        {key="smooth", label="Smooth scrolling"},
        {key="rate", label="Scroll speed"},
        {key="sounds", label="Menu sounds"},
        {key="guide", label="Button guide"},
        {key="help", label="Controls", page="Controls"},
        {key="reset", label="Reset defaults"},
        {key="close", label="Close menu"}
    },
    Header = {
        {key="glow", label="Header gradient"},
        {key="subtitle", label="Subtitle"},
        {key="size", label="Title size"},
        {key="back", label="Back"}
    },
    Layout = {
        {key="side", label="Alignment"},
        {key="x", label="Horizontal inset"},
        {key="y", label="Vertical inset"},
        {key="scale", label="Menu scale"},
        {key="back", label="Back"}
    }
}
local page, selected, first = "Main", 1, 1
local savedRow, savedFirst = 1, 1
local focus: L.Lease? = nil
local pending: L.Task<L.Lease>? = nil
local connected, intro, idleUntil = false, 6000, 0
local message, messageUntil = "", 0

-- Animation is measured in milliseconds. Retarget from the current visual
-- position so a second press during a slide never jumps to the first target.
local originRow, originTop, started, entered = 1, 1, -1000, -1000
local glideMs = 0
local function ease(now: number, start: number, duration: number): number
    if not style.smooth then return 1 end
    local u = math.clamp((now - start) / duration, 0, 1)
    return 1 - (1 - u) ^ 3
end
local function positions(now: number): (number, number)
    -- Quick taps ease the highlight ahead of the rows. A held key moves
    -- at a constant speed instead of braking at every repeat boundary.
    local bar = ease(now, started, durations[style.rate])
    local scroll = ease(now, started, durations[style.rate]*1.8)
    if style.smooth and glideMs>0 then
        bar=math.clamp((now-started)/glideMs,0,1)
        scroll=bar
    end
    local top = originTop + (first-originTop)*scroll
    local cursor = originRow + (selected-originRow)*bar
    return math.clamp(cursor,top,top+visible-1), top
end
local function snap(now: number)
    originRow, originTop, started, entered, glideMs = selected, first, now-1000, now, 0
end
local function move(step: number, now: number, held: number)
    local count = #pages[page]
    originRow, originTop = positions(now)
    glideMs = held>=340 and intervals[style.rate] or 0
    -- Use the repeat clock, including any fractional step missed between samples.
    started = now
    if glideMs>0 then
        local phase = (held-340) % glideMs
        if math.abs(originRow-selected)<0.25 then
            originRow, originTop, started = selected, first, now-phase
        end
    end
    selected = (selected - 1 + step) % count + 1
    first = math.max(selected-visible+1, math.min(first, selected))
    -- Wrap directly instead of scrolling past every item in a long list.
    if math.abs(selected-originRow) > 2 then snap(now) end
end
local function close()
    if focus then L.Lease.release(focus) end
    focus, page, selected, first, messageUntil = nil, "Main", 1, 1, 0
end
local function back(now: number)
    if page=="Main" then
        close()
        return
    end
    page, selected, first = "Main", savedRow, savedFirst
    snap(now)
end
local function change(step: number, now: number)
    local row = pages[page][selected]
    local key = row.key
    local function toggle(value: boolean): boolean
        if step==0 then return not value end
        return step>0
    end
    local function cycle(value: number, count: number): number
        return (value-1+(step==0 and 1 or step)) % count + 1
    end
    local function slider(value: number, lo: number, hi: number, by: number): number
        if step==0 then return value==hi and lo or value+by end
        return math.clamp(value+step*by,lo,hi)
    end
    if key=="theme" then style.theme=cycle(style.theme,#themes)
    elseif key=="opacity" then style.opacity=slider(style.opacity,40,100,5)
    elseif key=="smooth" then style.smooth=toggle(style.smooth)
    elseif key=="rate" then style.rate=cycle(style.rate,#rates)
    elseif key=="guide" then style.guide=toggle(style.guide)
    elseif key=="sounds" then
        style.sounds=toggle(style.sounds)
        message, messageUntil="Applies on next open",now+1600
    elseif key=="glow" then style.glow=toggle(style.glow)
    elseif key=="subtitle" then style.subtitle=toggle(style.subtitle)
    elseif key=="size" then style.size=slider(style.size,34,60,2)
    elseif key=="side" then style.right=not style.right
    elseif key=="x" then style.x=slider(style.x,0,240,8)
    elseif key=="y" then style.y=slider(style.y,0,160,8)
    elseif key=="scale" then style.scale=slider(style.scale,65,120,5)
    elseif step~=0 then return
    elseif row.page then
        savedRow, savedFirst = selected, first
        page, selected, first = row.page, 1, 1
        snap(now)
    elseif key=="reset" then
        style=defaults()
        selected, first, message, messageUntil=1,1,"Defaults restored",now+1500
        snap(now)
    elseif key=="back" then back(now)
    elseif key=="close" then close() end
end

-- 3. Focus belongs to the panel, including all of its submenus.

local function granted()
    return L.SDK.has("graphics.draw") and L.SDK.has("input.read") and L.SDK.has("input.focus")
end

local function collect()
    if not pending then return end
    local state, err = L.Task.status(pending)
    if err then
        pending = nil
        L.Debug.warn(err.code)
        return
    end
    if state == "pending" then return end
    local lease, failure = L.Task.result(pending)
    pending = nil
    if lease then
        focus, intro = lease, 0
    elseif failure and failure.code ~= "CANCELLED" and failure.code ~= "DENIED" then
        L.Debug.warn(failure.code)
    end
end
local function scaleFor(area: L.Rect): number
    local height = header + visible*rowHeight + footer
    return math.min(style.scale/100, (area.width-12)/width, (area.height-12)/height)
end
L.Events.onTick(function(tick)
    local area=L.SDK.has("graphics.draw") and L.Graphics.safeArea()
    connected=granted() and L.Input.available() and area and scaleFor(area)>=0.65 or false
    local interrupted=not connected or tick.delta==0
    if pending and interrupted then L.Task.cancel(pending) end
    local opening=pending~=nil
    collect()
    if interrupted then
        close()
        return
    end
    if not focus then
        intro=math.max(0,intro-tick.delta*1000)
        if not pending and L.Input.held("l1") and not L.Input.held("r1") and L.Input.pressed("r3") then
            local task,err=L.Input.focus({capture=capture, sounds=style.sounds})
            pending=task
            idleUntil=tick.time+60000
            if err then L.Debug.warn(err.code) end
        end
        return
    end
    if not L.Lease.active(focus) or not L.Input.focused() or tick.time>=idleUntil then
        close()
        return
    end
    if opening then snap(tick.time) end
    local now=tick.time
    local speed=intervals[style.rate]
    if L.Input.pressed("circle") then back(now)
    elseif L.Input.pressed("cross") then
        if page=="Controls" then back(now) else change(0,now) end
    elseif page~="Controls" then
        local up=L.Input.repeatPressed("dpadUp",340,speed)
        local down=L.Input.repeatPressed("dpadDown",340,speed)
        local left=L.Input.repeatPressed("dpadLeft",340,speed)
        local right=L.Input.repeatPressed("dpadRight",340,speed)
        if up~=down then
            local key:L.PadButton=if down then "dpadDown" else "dpadUp"
            move(down and 1 or -1,now,L.Input.heldMs(key) or 0)
        elseif left~=right then change(right and 1 or -1,now)
        else return end
    else return end
    idleUntil=now+60000
end)
L.Events.onStop(function()
    if pending then L.Task.cancel(pending) end
    close()
end)

-- 4. Drawing. All geometry is local to the panel, including the scroll clip.
local function box(x:number,y:number,w:number,h:number,c:L.Color)
    L.Draw.rect({x=x,y=y,width=w,height=h},c)
end
local function text(value:string,x:number,y:number,size:number,c:L.Color,align:L.TextAlign?)
    L.Draw.text(value,{x=x,y=y},c,{size=size,align=align or "left"})
end
local function button(name:L.PadButton,x:number,y:number,size:number?)
    L.Draw.button(name,{x=x,y=y},size or 29)
end
local function alpha(c:L.Color,a:number): L.Color
    return assert((L.Color.withAlpha(c,math.floor(a+0.5))))
end
local function caption(key:string):string
    local function on(value:boolean):string return value and "ON" or "OFF" end
    if key=="theme" then return themes[style.theme].name
    elseif key=="smooth" then return on(style.smooth)
    elseif key=="sounds" then return on(style.sounds)
    elseif key=="guide" then return on(style.guide)
    elseif key=="glow" then return on(style.glow)
    elseif key=="subtitle" then return on(style.subtitle)
    elseif key=="rate" then return rates[style.rate]
    elseif key=="side" then return style.right and "Right" or "Left"
    elseif key=="opacity" then return tostring(style.opacity).."%"
    elseif key=="scale" then return tostring(style.scale).."%"
    elseif key=="x" then return tostring(style.x)
    elseif key=="y" then return tostring(style.y)
    elseif key=="size" then return tostring(style.size) end
    return ""
end
local function drawHeader()
    local theme=themes[style.theme]
    box(0,0,width,header,alpha(theme.dark,243))
    if style.glow then
        L.Draw.gradient({x=0,y=0,width=width,height=header},alpha(theme.light,38),alpha(theme.light,145),"horizontal")
    end
    local sub=page~="Main" or style.subtitle
    local y=(sub and 50 or header/2)-style.size*0.625
    text(title,width/2+1,y+2,style.size,alpha(black,180),"center")
    text(title,width/2,y,style.size,white,"center")
    if sub then text(page=="Main" and subtitle or page,width/2,93,26,white,"center") end
end
-- Game font ink sits two canvas units below its line-box center.
-- Use one optical center for both columns. Selection changes only X.
local function rowText(value:string,x:number,center:number,size:number,align:L.TextAlign?)
    text(value,x,center-size*0.625-2,size,white,align)
end
local function drawRows(now:number,count:number)
    local bar=themes[style.theme].bar
    local cursor,top=positions(now)
    local _,err=L.Draw.push()
    if err then return end
    L.Draw.clip({x=0,y=header,width=width,height=count*rowHeight})
    box(0,header+(cursor-top)*rowHeight,width,rowHeight,bar)
    for i=math.floor(top), math.min(#pages[page],math.ceil(top)+count-1) do
        local row=pages[page][i]
        local y=header+(i-top)*rowHeight
        local center=y+rowHeight/2
        local inset=math.max(0,1-math.abs(i-cursor))
        rowText(row.label,21+13*inset,center,26)
        if row.page then
            -- Three simple chevrons, independent of the installed text font.
            for j=0,2 do
                local x=width-68+j*16+4*inset
                L.Draw.polyline({{x=x,y=center-8},{x=x+8,y=center},{x=x,y=center+8}},white,4)
            end
        else
            local value=caption(row.key)
            if value~="" then
                if row.key=="opacity" or row.key=="scale" then
                    local fraction=row.key=="opacity" and (style.opacity-40)/60 or (style.scale-65)/55
                    box(width-265,center-2,76,4,alpha(white,68))
                    if fraction>0 then box(width-265,center-2,76*fraction,4,white) end
                end
                -- Give both arrows fixed anchors. A wider value stays centered.
                local cx=width-91
                if value~="ON" and value~="OFF" then
                    for direction=-1,1,2 do
                        local x=cx+direction*60
                        L.Draw.polyline({{x=x,y=center-6},{x=x+direction*6,y=center},{x=x,y=center+6}},white,3)
                    end
                end
                rowText(value,cx,center,22,"center")
            elseif row.key=="close" or row.key=="back" then button("circle",width-37,center)
            else button("cross",width-37,center) end
        end
    end
    L.Draw.pop()
end
local help={"Move through the list","Adjust a setting","Select or confirm","Back or close","Open with R1 released"}
local function drawHelp()
    for i,label in ipairs(help) do
        local y=header+(i-0.5)*rowHeight
        if i==1 then
            button("dpadUp",35,y)
            button("dpadDown",69,y)
        elseif i==2 then
            button("dpadLeft",35,y)
            button("dpadRight",69,y)
        elseif i==3 then button("cross",35,y)
        elseif i==4 then button("circle",35,y)
        else
            button("l1",35,y)
            text("+",58,y-12,20,white)
            button("r3",89,y)
        end
        text(label,128,y-14,22,white)
    end
end
L.Events.onDraw(function(frame)
    if not connected or not granted() then return end
    local area=L.Graphics.safeArea()
    if not area then return end
    local scale=scaleFor(area)
    if scale<0.65 then return end
    local theme=themes[style.theme]
    if not focus then
        if intro>0 then
            local x,y=area.x+16,area.y+16
            box(x,y,305,56,alpha(black,210))
            box(x,y,4,56,theme.bar)
            text("Base Menu",x+17,y+14,22,white)
            button("l1",x+201,y+28)
            text("+",x+232,y+15,20,white,"center")
            button("r3",x+267,y+28)
        end
        return
    end
    if not L.Lease.active(focus) then return end
    local count=page=="Controls" and #help or math.min(visible,#pages[page])
    local bottom=header+count*rowHeight
    local inset=math.min(style.x,area.width-width*scale)
    local x=area.x+(style.right and area.width-inset-width*scale or inset)
    local y=area.y+math.min(style.y,area.height-(header+visible*rowHeight+footer)*scale)
    local enter=ease(frame.time,entered,180)
    local _,err=L.Draw.push()
    if err then return end
    L.Draw.translate({x=x,y=y-10*(1-enter)})
    L.Draw.scale(scale)
    L.Draw.opacity(0.82+0.18*enter)
    drawHeader()
    box(0,header,width,bottom-header,alpha(black,255*style.opacity/100))
    if page=="Controls" then drawHelp() else drawRows(frame.time,count) end
    box(0,bottom,width,footer,alpha(black,238))
    box(0,bottom,width,4,theme.bar)
    local center=bottom+32
    text(frame.time<messageUntil and message or link,14,center-16,20,white)
    if style.guide then
        button("dpadUp",304,center,24)
        button("dpadDown",329,center,24)
        button("dpadLeft",354,center,24)
        button("dpadRight",379,center,24)
        button("cross",404,center,24)
        button("circle",429,center,24)
    end
    local counter=page=="Controls" and "1 / 1" or selected.." / "..#pages[page]
    text(counter,width-14,center-14,18,theme.bar,"right")
    L.Draw.pop()
end)

