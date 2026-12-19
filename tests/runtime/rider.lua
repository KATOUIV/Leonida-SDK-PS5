-- Match the public simulator against the restricted story adapter.
return function(new)
    local function expect(code,v,e) assert(v==nil and e and e.code==code,code) end
    for _,simulated in ipairs({true,false}) do
        local grants={"player.read","ped.read","vehicle.read"}
        local r=new(grants,{simulated=simulated,story={map=function() error("Unexpected map operation") end}})
        local test,count
        local function check(L) test(L) count=count+1 end
        local ok,err=r.start(function(L)
            assert(L.Native.describe("GET_SEAT_PED_IS_USING").operation=="Ped.seat")
            assert(L.Native.describe("IS_PED_RAGDOLL").capability=="ped.read")
            assert(not L.SDK.supports("Vehicle.seats"))
            expect("WRONG_PHASE",L.Player.seat())
            L.Events.onTick(function() check(L) end)
            L.Events.onDraw(function() check(L) end)
        end)
        assert(ok,err and err.message)
        local old,car
        local function sample(id,driving,seat,ragdoll,more)
            local p={seat=seat,ragdoll=ragdoll,health=90,maxHealth=100}
            local snap=p
            if simulated then
                p.id="actor"..id
                p.vehicle=driving and "car" or false
                snap={player=p,vehicles={car={}}}
            else
                p.ped,p.vehicle,p.driver=id,driving and 8 or 0,seat==0
            end
            test=function(L)
                local ped=assert(L.Player.ped())
                local v,e=L.Player.seat()
                assert(not e and v==seat)
                local other,err=L.Ped.seat(ped)
                assert(not err and other==seat)
                if ragdoll==nil then expect("NOT_READY",L.Ped.isRagdoll(ped))
                else
                    local falling,reason=L.Ped.isRagdoll(ped)
                    assert(falling==ragdoll and not reason)
                end
                local vehicle=L.Player.vehicle()
                assert((vehicle~=nil)==driving)
                if driving then
                    assert(L.Vehicle.driver(vehicle)==(seat==0 and ped or nil))
                end
                if more then more(L,ped,vehicle) end
            end
            count=0
            local success,fault=r.tick(r.time+100,snap)
            assert(success,fault and fault.message)
            r.draw(r.time,1920,1080)
            assert(count==2 and r.state=="running")
        end
        sample(1,false,nil,false,function(_,ped) old=ped end)
        sample(1,true,0,false,function(_,_,v) car=v end)
        sample(1,true,nil,nil,function(_,p,v) assert(p==old and v==car) end)
        sample(1,true,1,false)
        sample(1,true,15,false)
        sample(1,false,nil,true)
        sample(2,false,nil,nil,function(L)
            expect("STALE_HANDLE",L.Ped.seat(old))
            expect("STALE_HANDLE",L.Ped.isRagdoll(old))
        end)
        sample(2,true,2,false,function(_,p) old=p end)
        r.suspend()
        r.resume()
        sample(2,true,0,false,function(L)
            expect("STALE_HANDLE",L.Ped.seat(old))
            expect("STALE_HANDLE",L.Ped.isRagdoll(old))
        end)
        r.setGrants({"player.read"})
        test=function(L)
            local p=assert(L.Player.ped())
            expect("DENIED",L.Ped.seat(p))
            expect("DENIED",L.Ped.isRagdoll(p))
        end
        assert(r.tick(r.time+10,simulated and {player={id="actor2"}} or {ped=2,vehicle=0,health=90}))
        r.setGrants({})
        test=function(L) expect("DENIED",L.Player.seat()) end
        assert(r.tick(r.time+10,{}))
        r.stop()
        -- A previously observed driver must not keep authority after losing the seat.
        local function unexpected() error("unknown or passenger seat submitted a repair") end
        local probe=new({"player.read","vehicle.repair"},{simulated=simulated,
            story={map=unexpected,submit=unexpected,poll=unexpected,cancel=unexpected}})
        local checks=0
        assert(probe.start(function(L)
            L.Events.onTick(function()
                local v=assert(L.Player.vehicle())
                if checks==0 then assert(L.Player.seat()==0)
                else expect("NOT_OWNED",L.Vehicle.repair(v)) end
                checks=checks+1
            end)
        end))
        for i=1,3 do
            local seat=({0,1})[i]
            local sample=simulated and {player={id="a",vehicle="v",seat=seat},vehicles={v={}}}
                or {ped=1,vehicle=8,health=90,seat=seat,driver=true}
            local success,fault=probe.tick(i*50,sample)
            assert(success,fault and fault.message)
        end
        assert(checks==3)
        probe.stop()
    end
end
