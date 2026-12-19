-- SDK entry for a compatible Lua4u host. This file runs after the reviewed runtime modules.
-- A standalone Lua interpreter should use the simulator instead.
local frame,paint,pause,clock=sdk_frame,sdk_draw,wait,now
sdk_frame,sdk_draw,wait,now=nil,nil,nil,nil
local masks={l3=2,r3=4,dpadUp=16,dpadRight=32,dpadDown=64,dpadLeft=128,l2=256,r2=512,
    l1=1024,r1=2048,triangle=4096,circle=8192,cross=16384,square=32768,touchpad=1048576}
local function host(R)
    local vehicle,serial,owner
    R.hook("beforeTick",function()
        local s=R.snapshot
        if owner~=s.ped or serial~=s.vehicle then
            if vehicle then R.invalidate(vehicle) end
            owner,serial=s.ped,s.vehicle
            vehicle=serial~=0 and R.handle("VehicleRef",serial) or nil
        end
    end)
    R.gameplay={commands={},reads={
        ["Player.position"]=function()
            local s=R.snapshot
            return {x=s.x,y=s.y,z=s.z}
        end,
        ["Player.vehicle"]=function() return vehicle end,
        ["Vehicle.speed"]=function(ref)
            if ref~=vehicle then return R.fail("STALE_HANDLE") end
            local speed=R.snapshot.speed
            if not R.finite(speed) or speed<0 then return R.fail("NOT_READY") end
            return speed
        end
    }}
end
local buttonNumber={dpadUp=1,dpadDown=2,dpadLeft=3,dpadRight=4,cross=5,circle=6,square=7,
    triangle=8,l1=9,l2=10,l3=11,r1=12,r2=13,r3=14,touchpad=15}
local function present(d)
    local c=d.color
    local a=math.floor(c.a*d.opacity+0.5)
    if a==0 then return end
    if d.op=="rect" then
        local r=d.rect
        paint(1,r.x,r.y,r.width,r.height,d.radius or 0,c.r,c.g,c.b,a)
    elseif d.op=="button" or d.op=="blip" then
        -- v13 carries a closed symbol tag in the unused text geometry fields.
        -- The menu accepts only a validated logical index. No class names or URLs.
        local r=d.rect
        local button=d.op=="button"
        local index=button and buttonNumber[d.name] or tonumber(d.name:sub(6))
        paint(2,r.x,r.y,index,button and 1 or 2,r.width,255,255,255,a,"\1")
    elseif d.op=="image" then
        local r,image=d.rect,config.assets[d.texture]
        paint(5,r.x,r.y,r.width,r.height,0,255,255,255,a,image.rgba,image.width,image.height)
    elseif d.op=="text" then
        paint(2,d.position.x,d.position.y,d.boxWidth or 0,d.anchor or 0,d.style.size,c.r,c.g,c.b,a,d.text)
    elseif d.op=="polyline" or d.op=="polygon" then
        paint(d.op=="polyline" and 3 or 4,#d.points,0,0,0,d.width or 0,c.r,c.g,c.b,a,d.points)
    end
end
config.emit=function(e)
    if e.kind=="log" or e.kind=="warn" or e.kind=="fault" then print(e.data.message) end
end
-- Each frame is a fresh table owned by this adapter. No shared references to package data.
config.compactHud=true
config.ownedSnapshot=true
local analog=config.registry["Input.stick"]~=nil
local rider=config.registry["Player.seat"]~=nil
local initial=config.registry["Blip.place"] and frame()
if config.motion then
    if config.textures then assert(initial.textures,"Texture host unavailable") end
    if analog then assert(initial.analog,"Analog host unavailable") end
    if config.paths then assert(initial.paths,"Path renderer unavailable") end
    if rider then assert(initial.rider,"Rider host unavailable") end
    if config.advanceClock then assert(initial.advanceClock,"Clock host unavailable") end
    config.catalogGeneration=assert(initial.generation,"Motion host unavailable")
    if config.installStatus then
        config.weakHandles=assert(initial.weakHandles,"Status host unavailable")
    end
    if config.registry["Input.focus"] then
        assert(initial.controls,"Controls host unavailable")
        for _,name in ipairs(config.grants) do
            if name=="input.focus" then config.focusRoute=assert(sdk_focus,"Focus unavailable") end
        end
    end
end
sdk_focus=nil
local onStop=sdk_on_stop
sdk_on_stop=nil
if installStory then
    config.story={submit=sdk_submit,poll=sdk_poll,cancel=sdk_cancel,release=sdk_release,map=sdk_map,
        sprites=initial~=nil and initial.sprites==true,
                  advanceClock=config.advanceClock}
    if config.registry["Vehicle.entity"] and not config.story.map then
        -- Vehicle.entity is a read operation and is independent of permission to mark a car.
        config.story.map=function() return nil,"DENIED" end
    end
    sdk_map=nil
    sdk_submit,sdk_poll,sdk_cancel,sdk_release=nil,nil,nil,nil
end
local r=create(config,{graphics,installStory or host,gameplay})
if installStory then
    onStop(function() r.stop("stopped") end)
end
assert(r.start(entry(r,factories),clock()))
local last,previousButtons,controller
local safe={x=60,y=45,width=1800,height=990}
local nextReport=clock()+60000
while true do
    local s=frame(last,rider)
    if s then
        last=s.sequence
        if s.ped and s.ped~=0 then
            if r.state=="suspended" then r.resume() end
            if r.grants["input.read"] and previousButtons~=s.buttons then
                previousButtons=s.buttons
                local buttons={}
                for name,mask in pairs(masks) do buttons[name]=math.floor(s.buttons/mask)%2==1 end
                controller={buttons=buttons,available=s.buttons<2147483648}
            end
            -- Axis travel can change without a single digital edge.
            if analog and controller and controller.available then
                controller.left={x=s.lx,y=s.ly}
                controller.right={x=s.rx,y=s.ry}
                controller.l2,controller.r2=s.l2,s.r2
            end
            s.input=controller
            s.safeArea=safe
            assert(r.tick(s.time,s))
            local list=r.draw(s.time,1920,1080)
            assert(r.state=="running","Draw failed")
            for _,item in ipairs(list) do present(item) end
            if s.time>=nextReport then
                print("HUD tick "..r.sequence.." draw "..#list)
                nextReport=s.time+60000
            end
        elseif r.state=="running" then
            r.suspend()
        end
    end
    pause(0)
end
