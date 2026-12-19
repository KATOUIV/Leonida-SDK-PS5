-- Same observations through the restricted simulator and the story adapter.
return function(new)
    local function expect(code,v,e)
        assert(v==nil and e and e.code==code,"Expected "..code)
    end
    local function empty(v,e) assert(v==nil and e==nil) end
    local grants={"player.read","vehicle.read","entity.read","ped.read"}
    local foreign
    for _,simulated in ipairs({true,false}) do
        local r=new(grants,{simulated=simulated,story={map=function() error("Unexpected map operation") end}})
        local check,checks=nil,0
        local function read(L)
            check(L)
            checks=checks+1
        end
        local ok,err=r.start(function(L)
            assert(L.SDK.supports("Ped.vitals") and not L.SDK.supports("Player.clearPursuit"))
            assert(L.Native.describe("GET_ENTITY_HEALTH").capability=="player.read")
            expect("WRONG_PHASE",L.Player.vitals())
            L.Events.onTick(function() read(L) end)
            L.Events.onDraw(function() read(L) end)
        end)
        assert(ok,err and err.message)
        local function step(id,seat,h,m,w,cap,fn)
            local p={health=h,maxHealth=m,wanted=w,maxWanted=cap,armour=37,active=true}
            local s=p
            if simulated then
                p.id="actor"..id
                p.vehicle=seat and "car" or false
                p.seat=seat
                s={vehicles={car={}},player=id>0 and p or false}
            else
                p.ped,p.vehicle,p.driver=id,seat and 9 or 0,seat==0
            end
            check,checks=fn,0
            local success,fault=r.tick(r.time+100,s)
            assert(success,fault and fault.message)
            r.draw(r.time,1920,1080)
            assert(r.state=="running" and checks==2)
        end
        local ped,actor,car,entity
        step(1,0,84,120,3,6,function(L)
            if foreign then expect("STALE_HANDLE",L.Entity.exists(foreign)) end
            expect("STALE_HANDLE",L.Entity.exists({}))
            ped=assert(L.Player.ped())
            actor=assert(L.Ped.entity(ped))
            car=assert(L.Ped.vehicle(ped))
            assert(car==L.Player.vehicle() and L.Vehicle.driver(car)==ped)
            entity=assert(L.Vehicle.entity(car))
            assert(L.Entity.exists(actor) and L.Entity.exists(entity))
            assert(L.Entity.kind(actor)=="ped" and L.Entity.kind(entity)=="vehicle")
            assert(L.Entity.same(actor,L.Ped.entity(ped)) and not L.Entity.same(entity,actor))
            assert(L.Entity.asPed(actor)==ped and L.Entity.asVehicle(entity)==car)
            empty(L.Entity.asVehicle(actor))
            empty(L.Entity.asPed(entity))
            local v,q=L.Player.vitals(),L.Player.pursuit()
            assert(v.health==84 and v.maxHealth==120 and v.alive and v.armour==nil and v.maxArmour==nil)
            assert(q.level==3 and q.maximum==6 and q.active==nil and q.searching==nil)
            v.health,q.level=1,0
            assert(L.Ped.vitals(ped).health==84 and L.Player.pursuit().level==3)
        end)
        step(1,1,55,120,6,0,function(L)
            assert(ped==L.Player.ped() and car==L.Player.vehicle())
            assert(L.Entity.same(entity,L.Vehicle.entity(car)))
            empty(L.Vehicle.driver(car))
            assert(L.Player.pursuit().level==6 and L.Player.pursuit().maximum==0)
        end)
        local before,oldCar=actor,entity
        step(2,0,60,90,1,6,function(L)
            assert(L.Entity.exists(before)==false and L.Entity.exists(oldCar)==false)
            expect("STALE_HANDLE",L.Entity.kind(before))
            expect("STALE_HANDLE",L.Entity.same(oldCar,before))
            expect("STALE_HANDLE",L.Ped.vehicle(ped))
            expect("STALE_HANDLE",L.Vehicle.driver(car))
            assert(L.Player.ped()~=ped and L.Player.vehicle()~=car)
            actor=L.Ped.entity(L.Player.ped())
            entity=L.Vehicle.entity(L.Player.vehicle())
        end)
        step(2,nil,0,90,0,0,function(L)
            assert(L.Entity.exists(actor) and L.Entity.exists(entity)==false)
            assert(L.Player.vitals().alive==false and L.Player.vitals().health==0)
            assert(L.Player.pursuit().maximum==0)
            empty(L.Ped.vehicle(L.Player.ped()))
        end)
        r.setGrants({"player.read"})
        step(2,nil,50,nil,0,6,function(L)
            empty(L.Player.vitals())
            assert(L.Player.pursuit().level==0)
            expect("DENIED",L.Ped.vitals(L.Player.ped()))
            expect("DENIED",L.Entity.exists(entity))
        end)
        r.setGrants(grants)
        assert(r.suspend() and r.resume())
        step(2,nil,41,90,nil,6,function(L)
            assert(L.Entity.exists(actor)==false and L.Player.vitals().health==41)
            empty(L.Player.pursuit())
        end)
        for _,h in ipairs({-1,2.1,121,0/0,math.huge}) do
            step(2,nil,h,120,7,6,function(L)
                empty(L.Player.vitals())
                empty(L.Player.pursuit())
                expect("NOT_READY",L.Ped.vitals(L.Player.ped()))
            end)
        end
        step(0,nil,80,120,2,6,function(L)
            empty(L.Player.ped())
            empty(L.Player.vitals())
            empty(L.Player.pursuit())
        end)
        foreign=actor
        assert(r.stop())
    end
end
