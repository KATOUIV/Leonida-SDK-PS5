-- The host and the restricted simulator use the same local-only observations.
return function(R,reads)
    local getPed,getCar=reads["Player.ped"],reads["Player.vehicle"]
    local convert,seat=reads["Vehicle.entity"],reads["Vehicle.driver"]
    local ped,car,pedEntity,carEntity,vitals,pursuit,driver
    local rider=R.config.registry["Player.seat"]~=nil
    local seatIndex,ragdoll
    local function stale() return R.fail("STALE_HANDLE") end
    local function integer(v,limit)
        return R.finite(v) and v%1==0 and v>=0 and v<=limit
    end
    local function update(p,c,data)
        if p~=ped and pedEntity then
            R.invalidate(pedEntity)
            pedEntity=nil
        end
        if carEntity and (p~=ped or c~=car or not R.get(carEntity,"EntityRef")) then
            R.invalidate(carEntity)
            carEntity=nil
        end
        ped,car=p,c
        vitals,pursuit,driver=nil,nil,nil
        seatIndex,ragdoll=nil,nil
        if not ped then return end
        if car then
            if R.config.simulated then
                if seat(car)==ped then driver=ped end
            elseif data.driver==true then driver=ped end
        end
        if rider then
            if type(data)=="table" then
                if type(data.ragdoll)=="boolean" then ragdoll=data.ragdoll end
                if car and integer(data.seat,15) and (data.seat==0)==(driver~=nil) then
                    seatIndex=math.floor(data.seat)
                end
            end
            if seatIndex~=0 then driver=nil end
        end
        if type(data)~="table" then return end
        local h,m=data.health,data.maxHealth
        if integer(m,2147483647) and m>0 and integer(h,m) then
            vitals={health=h,maxHealth=m,alive=h>0}
        end
        if integer(data.wanted,6) and integer(data.maxWanted,6) then
            pursuit={level=data.wanted,maximum=data.maxWanted}
        end
    end
    R.hook("beforeTick",function()
        local data=R.snapshot
        if R.config.simulated then data=data.player end
        update(getPed(),getCar(),data)
    end)
    R.hook("suspend",function() update(nil,nil,nil) end)

    reads["Player.vitals"]=function() return vitals end
    if rider then
        reads["Player.seat"]=function() return seatIndex end
        reads["Ped.seat"]=function(h)
            if h~=ped then return stale() end
            return seatIndex
        end
        reads["Ped.isRagdoll"]=function(h)
            if h~=ped then return stale() end
            if ragdoll==nil then return R.fail("NOT_READY") end
            return ragdoll
        end
    end
    -- The pursuit simulator also tracks a reversible cap and committed clears.
    if not (R.config.simulated and R.config.pursuit) then
        reads["Player.pursuit"]=function() return pursuit end
    end
    reads["Ped.vitals"]=function(h)
        if h~=ped then return stale() end
        if not vitals then return R.fail("NOT_READY") end
        return vitals
    end
    reads["Ped.vehicle"]=function(h)
        if h~=ped then return stale() end
        return car
    end
    reads["Vehicle.driver"]=function(h)
        if h~=car then return stale() end
        return driver
    end
    reads["Ped.entity"]=function(h)
        if h~=ped then return stale() end
        if not pedEntity then pedEntity=R.handle("EntityRef",{}) end
        return pedEntity
    end
    -- Share the seat token with the map adapter so Blip.track still accepts it.
    reads["Vehicle.entity"]=function(h)
        if h~=car then return stale() end
        if not convert then return R.fail("NOT_READY") end
        local value,err=convert(h)
        if value then carEntity=value end
        return value,err
    end
    local function current(h) return h==pedEntity or h==carEntity end
    reads["Entity.exists"]=current
    reads["Entity.same"]=function(a,b)
        if not current(a) or not current(b) then return stale() end
        return a==b
    end
    reads["Entity.kind"]=function(h)
        if not current(h) then return stale() end
        return h==pedEntity and "ped" or "vehicle"
    end
    reads["Entity.asPed"]=function(h)
        if not current(h) then return stale() end
        if h==pedEntity then return ped end
        return nil
    end
    reads["Entity.asVehicle"]=function(h)
        if not current(h) then return stale() end
        if h==carEntity then return car end
        return nil
    end
end
