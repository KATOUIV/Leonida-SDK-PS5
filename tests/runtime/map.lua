-- Synthetic map host. Exercise the external adapter, not sim_world's marker model.
return function(new)
    local grants={"player.read","vehicle.read","blip.write"}
    local function expect(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code..", got "..tostring(err and err.code))
    end
    local function style(label)
        return {icon="flag",label=label or "Site",color={r=20,g=80,b=240,a=255}}
    end
    local function point() return {x=-100000,y=100000,z=10000} end

    local function fake()
        local h={slots={},serial=100,cancels=0,releases=0,polls=0}
        function h.map(op,id,...)
            local slot=h.slots[id]
            if op=="alive" then return slot~=nil and not slot.lost end
            if op=="release" then
                assert(slot and slot.confirmed and not slot.pending)
                h.slots[id]=nil
                h.releases=h.releases+1
                return
            end
            if op=="poll" or op=="cancel" then
                assert(slot and slot.pending)
                if op=="poll" then
                    h.polls=h.polls+1
                    if h.wait then return nil end
                else
                    h.cancels=h.cancels+1
                end
                local edit=slot.pending
                slot.pending=nil
                if op=="cancel" or h.failure then
                    if not slot.confirmed then h.slots[id]=nil end
                    return nil,h.failure
                end
                slot.confirmed=edit
                return true
            end
            if h.reject then return nil,h.reject end
            if op=="place" or op=="track" then
                local count=0
                for _ in pairs(h.slots) do count=count+1 end
                if count>=24 then return nil,"LIMIT" end
                h.serial=h.serial+1
                slot={target=id}
                id=h.serial
                h.slots[id]=slot
            else
                assert((op=="move" or op=="restyle") and slot and slot.confirmed)
                if slot.pending then return nil,"BUSY" end
            end
            assert(select("#",...)==(op=="move" and 3 or 9))
            slot.pending={...}
            return id
        end
        return h
    end

    local function run(test,opts)
        local h=fake()
        opts=opts or {}
        opts.simulated,opts.story=false,h
        local r=new(grants,opts)
        local handler
        assert(r.start(function(L)
            L.Events.onTick(function() if handler then handler(L) end end)
        end))
        local function step(fn,snapshot,ms)
            handler=fn
            local ok,err=r.tick(r.time+(ms or 20),snapshot or {ped=7,vehicle=12,health=90})
            if not ok then error(tostring(err and err.message or err)) end
        end
        test(r,h,step)
        if r.state~="stopped" then assert(r.stop("stopped")) end
        assert(not next(h.slots) and not next(r.config.owners))
        for _,e in ipairs(r.events) do assert(e.kind~="cleanupError") end
    end

    -- The adapter requires the callback and each operation's registry entry.
    local plain=new(grants,{simulated=false,story={}})
    assert(not plain.L.Blip and not plain.L.Vehicle.entity)
    local small={}
    for _,name in ipairs({"Events.onTick","SDK.supports","Blip.place"}) do
        small[name]=assert(plain.config.registry[name])
    end
    run(function(_,_,step)
        step(function(L)
            assert(L.SDK.supports("Blip.place") and not L.SDK.supports("Blip.track"))
            assert(not L.Blip.move and not L.Blip.restyle and not L.Vehicle)
        end)
    end,{restricted=true,registry=small})

    run(function(_,h,step)
        local create,follow,seat,entity,fixed,tracked,move,restyle
        local walk={ped=7,vehicle=0,health=90}
        step(function(L)
            seat=assert(L.Player.vehicle())
            entity=assert(L.Vehicle.entity(seat))
            assert(entity==L.Vehicle.entity(seat) and type(entity)=="table" and not next(entity))
            expect("STALE_HANDLE",L.Blip.track(seat,style()))
            expect("STALE_HANDLE",L.Blip.track(12,style()))
            local p,s=point(),style()
            create=assert(L.Blip.place(p,s))
            s.label,p.x="Changed",0
            follow=assert(L.Blip.track(entity,style("Car")))
            assert(h.serial==102 and h.polls==0 and h.slots[101].target==0 and h.slots[102].target==12)
            local a,b=h.slots[101].pending,h.slots[102].pending
            assert(a[1]==-100000 and a[2]==100000 and a[3]==10000 and a[4]=="flag" and a[5]=="Site")
            assert(a[6]==20 and a[7]==80 and a[8]==240 and a[9]==1)
            assert(b[1]==0 and b[2]==0 and b[3]==0 and b[5]=="Car")
        end)
        h.wait=true
        step(function(L)
            expect("NOT_READY",L.Task.result(create))
            expect("STALE_HANDLE",L.Vehicle.entity(seat))
            expect("STALE_HANDLE",L.Blip.track(entity,style()))
        end,walk)
        h.wait=false
        step(function(L)
            fixed=assert(L.Task.result(create))
            tracked=assert(L.Task.result(follow))
            assert(type(fixed)=="table" and not next(fixed) and L.Lease.active(tracked))
            expect("UNSUPPORTED",L.Blip.move(tracked,point()))
            move=assert(L.Blip.move(fixed,{x=3,y=4,z=-10000}))
            expect("BUSY",L.Blip.restyle(fixed,style()))
            local s=style("Van")
            s.scale=2
            restyle=assert(L.Blip.restyle(tracked,s))
            local a,b=h.slots[101].pending,h.slots[102].pending
            assert(a[1]==3 and a[2]==4 and a[3]==-10000)
            assert(b[1]==0 and b[2]==0 and b[3]==0 and b[5]=="Van" and b[9]==2)
        end,walk)
        step(function(L)
            assert(L.Task.result(move)==true and L.Task.result(restyle)==true)
            assert(L.Vehicle.entity(L.Player.vehicle())~=entity)
            expect("STALE_HANDLE",L.Blip.track(entity,style()))
            local task=assert(L.Blip.restyle(tracked,style("Rollback")))
            assert(L.Task.cancel(task))
            expect("CANCELLED",L.Task.result(task))
            assert(h.slots[102].confirmed[5]=="Van" and not h.slots[102].pending)
            move=assert(L.Blip.move(fixed,point()))
            expect("INVALID_ARGUMENT",L.Lease.release(fixed,"Player"))
            assert(L.Lease.active(fixed,"Blip") and L.Lease.active(tracked,"Blip"))
            assert(L.Lease.release(fixed,"Blip") and not L.Lease.release(fixed,"Blip"))
            assert(not L.Lease.active(fixed,"Blip"))
            expect("STALE_HANDLE",L.Blip.move(fixed,point()))
        end)
        h.slots[102].lost=true
        step(function(L)
            expect("STALE_HANDLE",L.Task.result(move))
            assert(not L.Lease.active(tracked))
            assert(h.releases==2 and h.cancels==2)
        end)
    end)

    run(function(_,h,step)
        local task
        step(function(L)
            for _,s in ipairs({"",string.rep("x",49),"line\nbreak","a\194\133b",string.char(127)}) do
                expect("INVALID_ARGUMENT",L.Blip.place(point(),style(s)))
            end
            for _,s in ipairs({"~","<",">","Café"}) do
                expect("UNSUPPORTED",L.Blip.place(point(),style(s)))
            end
            local s=style()
            s.nearbyOnly=true
            expect("UNSUPPORTED",L.Blip.place(point(),s))
            s.nearbyOnly=false
            s.color.a=254
            expect("UNSUPPORTED",L.Blip.place(point(),s))
            s.color.a,s.scale=255,0.49
            expect("INVALID_ARGUMENT",L.Blip.place(point(),s))
            expect("INVALID_ARGUMENT",L.Blip.place({x=0,y=0,z=10001},style()))
            assert(h.serial==100)
            h.reject="host details"
            expect("INTERNAL",L.Blip.place(point(),style()))
            h.reject=nil
            s.label,s.scale=string.rep("x",48),0.5
            task=assert(L.Blip.place(point(),s))
        end)
        h.failure="host details"
        step(function(L)
            expect("INTERNAL",L.Task.result(task))
            assert(h.cancels==0)
            task=assert(L.Blip.place(point(),style()))
        end)
        step(function(L)
            expect("TIMEOUT",L.Task.result(task))
            assert(h.cancels==1)
        end,nil,5000)
    end)

    for _,reason in ipairs({"missing","changed","dead","suspend","stop","grant"}) do
        run(function(r,h,step)
            local task,lease
            step(function(L) task=assert(L.Blip.place(point(),style())) end)
            step(function(L)
                lease=assert(L.Task.result(task))
                assert(L.Blip.move(lease,point()))
                assert(L.Blip.place(point(),style()))
            end)
            if reason=="stop" then assert(r.stop("reload"))
            elseif reason=="suspend" then assert(r.suspend())
            elseif reason=="grant" then r.setGrants({"player.read","vehicle.read"})
            elseif reason=="missing" then step(nil,{})
            elseif reason=="changed" then step(nil,{ped=8,health=100})
            else step(nil,{ped=7,health=0}) end
            assert(h.cancels==2 and h.releases==1 and not next(h.slots))
        end)
    end

    run(function(_,h,step)
        step(function(L)
            for _=1,24 do assert(L.Blip.place(point(),style())) end
            expect("LIMIT",L.Blip.place(point(),style()))
            assert(h.serial==124)
        end)
    end)

    -- Host reservations must not leak on either core admission failure.
    local limits=plain.copy(plain.config.limits)
    limits.script.activeTasks,limits.script.leases=1,1
    run(function(_,h,step)
        local first,second
        step(function(L)
            first=assert(L.Blip.place(point(),style()))
            expect("LIMIT",L.Blip.place(point(),style()))
            assert(h.cancels==1)
        end)
        step(function(L)
            assert(L.Task.result(first))
            second=assert(L.Blip.place(point(),style()))
        end)
        step(function(L)
            expect("LIMIT",L.Task.result(second))
            assert(h.releases==1)
        end)
    end,{limits=limits})
end
