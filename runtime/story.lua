-- Story profile for an external host. Install before gameplay.lua, in place of sim_world.
-- The host owns the action queue, confirmation, cross-mod arbitration and final rollback.
-- Only the public dispatcher sees the read functions and prepared job closures.
return function(R)
    local host=R.config.story
    if R.config.simulated or type(host)~="table" then return end
    local reads,commands={},{}
    local registry=R.config.registry
    local function read(name,fn)
        if registry[name] then reads[name]=fn end
    end
    local function whole(n)
        return R.finite(n) and n>=0 and n<=9007199254740991 and n%1==0
    end
    local function positive(n) return whole(n) and n>0 end
    local function absent() return R.fail("NOT_READY") end
    local function stale() return R.fail("STALE_HANDLE") end
    local function alive()
        local s=R.snapshot
        return positive(s.ped) and R.finite(s.health) and s.health>0
    end
    local function marker()
        local s=R.snapshot
        if s.waypointX==nil and s.waypointY==nil then return nil end
        if not R.finite(s.waypointX) or not R.finite(s.waypointY) then return absent() end
        return {x=s.waypointX,y=s.waypointY,z=0}
    end

    local ped,vehicle,pedId,vehicleId
    local held={}
    local function observe()
        local s=R.snapshot
        local nextPed=positive(s.ped) and s.ped or nil
        local nextVehicle=nextPed and positive(s.vehicle) and s.vehicle or nil
        if pedId~=nextPed or not alive() then
            for i=#held,1,-1 do R.release(held[i]) end
        end
        -- A seat reference cannot survive a character replacement, an exit or a gap
        -- in observation, even if a later snapshot reuses the same host number.
        if pedId~=nextPed or vehicleId~=nextVehicle then
            if vehicle then R.invalidate(vehicle) end
            vehicleId=nextVehicle
            vehicle=vehicleId and R.handle("VehicleRef",{}) or nil
        end
        if pedId~=nextPed then
            if ped then R.invalidate(ped) end
            pedId=nextPed
            ped=pedId and R.handle("PedRef",{}) or nil
        end
    end
    R.hook("beforeTick",observe)
    R.hook("suspend",observe) -- the core clears its snapshot before this hook

    read("Player.ped",function() return ped end)
    if R.config.motion then
        read("Animation.current",function(h,layer)
            if h~=ped then return stale() end
            if not alive() or R.snapshot.vehicle~=0 then return nil end
            return R.config.motion(R.snapshot.animation,layer)
        end)
    end
    read("Player.vehicle",function() return vehicle end)
    read("Player.position",function()
        if not ped then return nil end
        local s=R.snapshot
        if not (R.finite(s.x) and R.finite(s.y) and R.finite(s.z)) then return absent() end
        return {x=s.x,y=s.y,z=s.z}
    end)
    read("Vehicle.speed",function(h)
        if h~=vehicle then return stale() end
        local value=R.snapshot.speed
        if not R.finite(value) or value<0 then return absent() end
        return value
    end)
    read("World.waypoint",marker)
    read("World.clock",function()
        local s=R.snapshot
        if not (whole(s.hour) and s.hour<24 and whole(s.minute) and s.minute<60 and whole(s.second) and s.second<60) then
            return absent()
        end
        return {hour=s.hour,minute=s.minute,second=s.second}
    end)

    -- Only public errors cross the boundary. Never relay an arbitrary host diagnostic.
    local codes={
        INVALID_ARGUMENT=true,WRONG_PHASE=true,UNSUPPORTED=true,DENIED=true,NOT_READY=true,
        STALE_HANDLE=true,NOT_FOUND=true,NOT_OWNED=true,LIMIT=true,BUSY=true,
        CANCELLED=true,TIMEOUT=true,CONFLICT=true,IO=true,INTERNAL=true
    }
    local function failed(code)
        return R.fail(codes[code] and code or "INTERNAL")
    end
    -- Map hosts reserve capacity on submission. Only confirmed markers get leases.
    -- The seat reference expires on exit, while an accepted track follows the car.
    if type(host.map)=="function" then
        local map=host.map
        local markers={}
        local entity,seat
        local function observeMap()
            local ready=alive()
            if entity and (not ready or seat~=vehicle) then
                R.invalidate(entity)
                entity,seat=nil,nil
            end
            for token,item in pairs(markers) do
                if not ready or item.actor~=ped or not map("alive",item.id) then R.release(token) end
            end
        end
        R.hook("beforeTick",observeMap)
        R.hook("suspend",observeMap)
        read("Vehicle.entity",function(h)
            if h~=vehicle then return stale() end
            if not alive() then return absent() end
            if not entity then entity,seat=R.handle("EntityRef",{}),vehicle end
            return entity
        end)

        local function own(id,tracked)
            local token,err
            local item={id=id,actor=ped,tracked=tracked}
            token,err=R.lease("story.blip."..R.config.id.."."..id,function()
                -- A release can race an unconfirmed move or style change.
                if item.cancel then item.cancel() end
                markers[token]=nil
                map("release",id)
            end)
            if not token then
                map("release",id)
                return nil,err
            end
            markers[token]=item
            return token
        end

        local function styleError(style)
            if style.sprite and host.sprites==false then return "UNSUPPORTED" end
            local label,scale=style.label,style.scale or 1
            if #label==0 or utf8.len(label)>48 or scale<0.5 or scale>2 then return "INVALID_ARGUMENT" end
            local unsupported=style.nearbyOnly or style.color.a~=255
            for i=1,#label do
                local b=string.byte(label,i)
                if b<32 or b==127 or (b>=128 and b<160 and string.byte(label,i-1)==194) then
                    return "INVALID_ARGUMENT"
                end
                if b>=126 or b==60 or b==62 then unsupported=true end
            end
            if unsupported then return "UNSUPPORTED" end
        end
        local function prepare(op,args)
            if not alive() then return absent() end
            local target,point,style,item=0
            if op=="place" then
                point,style=args[1],args[2]
            elseif op=="track" then
                if not entity or args[1]~=entity then return stale() end
                target,style=vehicleId,args[2]
            else
                if not R.active(args[1]) then return stale() end
                item=markers[args[1]]
                if not item then return R.fail("INVALID_ARGUMENT") end
                if item.cancel then return R.fail("BUSY") end
                target=item.id
                if op=="move" then
                    if item.tracked then return R.fail("UNSUPPORTED") end
                    point=args[2]
                else
                    style=args[2]
                end
            end
            local x,y,z=0,0,0
            if point then
                x,y,z=point.x,point.y,point.z
                if x < -100000 or x>100000 or y < -100000 or y>100000 or z < -10000 or z>10000 then
                    return R.fail("INVALID_ARGUMENT")
                end
            end
            local id,err
            if style then
                local code=styleError(style)
                if code then return R.fail(code) end
                local c=style.color
                id,err=map(op,target,x,y,z,style.sprite or style.icon,style.label,c.r,c.g,c.b,style.scale or 1)
            else
                id,err=map(op,target,x,y,z)
            end
            if not positive(id) then return failed(err) end

            local actor,waiting=ped,true
            local function detach()
                waiting=false
                if item then item.cancel=nil end
            end
            local function cancel()
                if not waiting then return end
                detach()
                map("cancel",id)
            end
            if item then item.cancel=cancel end
            local function poll()
                if not waiting or actor~=ped then return stale() end
                if not alive() then return absent() end
                local done,reason=map("poll",id)
                if done==nil and reason==nil then return nil end
                detach() -- A terminal reply already committed or rolled back this change.
                if done~=true or reason~=nil then return failed(reason) end
                if item then return true end
                return own(id,op=="track")
            end
            return {poll=poll,cancel=cancel,timeoutMs=5000}
        end
        for _,op in ipairs({"place","track","move","restyle"}) do
            local name="Blip."..op
            if registry[name] then commands[name]=function(args) return prepare(op,args) end end
        end
    end

    local function grant(name,id)
        local token,err
        token,err=R.lease("story."..name,function()
            for i=#held,1,-1 do
                if held[i]==token then table.remove(held,i) break end
            end
            host.release(id)
        end)
        if not token then
            -- The host accepted the change, but this VM has no capacity to own it.
            host.release(id)
            return nil,err
        end
        held[#held+1]=token
        return token
    end
    local checkSeat=R.config.installStatus and registry["Player.seat"]
    local function driving(s)
        return s.driver==true and (not checkSeat or s.seat==0)
    end
    local function action(name,lease)
        if not registry[name] or type(host.submit)~="function" or type(host.poll)~="function"
            or type(host.cancel)~="function" or (lease and type(host.release)~="function") then return end
        local move=name=="Player.teleportToWaypoint"
        local repair=name=="Vehicle.repair"
        commands[name]=function(args)
            local number
            if name=="Player.heal" and args[1]~=nil then return R.fail("UNSUPPORTED") end
            if name=="World.slowMotion" then
                number=args[1]
                if number<0.05 or number>1 then return R.fail("INVALID_ARGUMENT") end
            elseif name=="World.advance" then
                number=args[1]
                if not positive(number) or number>86400 then return R.fail("INVALID_ARGUMENT") end
            end
            if not alive() then return absent() end
            if (repair or move) and not whole(R.snapshot.vehicle) then return absent() end
            if repair and args[1]~=vehicle then return stale() end
            if repair and not driving(R.snapshot) then return R.fail("NOT_OWNED") end
            if move and vehicle and not driving(R.snapshot) then return R.fail("DENIED") end
            local dest
            if move then
                local err
                dest,err=marker()
                if err then return nil,err end
                if not dest then return R.fail("NOT_FOUND") end
            end
            local actor,car=ped,vehicle
            local id
            local function cancel()
                if id then
                    local request=id
                    id=nil
                    host.cancel(request)
                end
            end
            local function poll()
                if actor~=ped then return stale() end
                if not alive() then return absent() end
                local s=R.snapshot
                if repair or move then
                    if not whole(s.vehicle) then return absent() end
                    if car~=vehicle then return stale() end
                    if car and not driving(s) then return R.fail(repair and "NOT_OWNED" or "CONFLICT") end
                end
                local missing=false
                if dest then
                    local current,err=marker()
                    if err then return nil,err end
                    if not current then
                        -- The map can clear the marker on arrival before the position
                        -- sample catches up. Only the host can confirm an accepted move.
                        if not id then return R.fail("CONFLICT") end
                        missing=true
                    elseif current.x~=dest.x or current.y~=dest.y then
                        return R.fail("CONFLICT")
                    end
                end
                if not id then
                    local request,err=host.submit(name,number)
                    if not positive(request) then return failed(err) end
                    id=request
                    return nil
                end
                local done,err=host.poll(id)
                if done==nil and err==nil then
                    if missing then return R.fail("CONFLICT") end
                    return nil
                end
                local request=id
                id=nil -- terminal host reply, never cancel or resubmit this request
                if done~=true or err~=nil then return failed(err) end
                if lease then return grant(name,request) end
                return true
            end
            return {poll=poll,cancel=cancel,timeoutMs=move and 2500 or 5000}
        end
    end
    action("Player.teleportToWaypoint",false)
    action("Vehicle.repair",false)
    action("Player.heal",false)
    action("Player.invincible",true)
    action("Player.suppressRagdoll",true)
    action("World.slowMotion",true)
    if R.config.advanceClock and host.advanceClock==true then action("World.advance",false) end
    if R.config.pursuit and type(host.pursuit)=="function" then
        host.pursuit(R,commands)
    end
    R.gameplay={reads=reads,commands=commands}
end

