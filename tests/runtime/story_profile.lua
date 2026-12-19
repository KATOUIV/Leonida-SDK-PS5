-- Check differences between the broad simulator and the story-v1 target.
return function(new)
    local r = new({"player.read","vehicle.repair","player.health","world.read"},
                  {hostProfile="story-v1"})
    local job
    assert(r.start(function(L)
        L.Events.onTick(function(t)
            assert(L.World.waypoint().z==0)
            local vehicle = assert(L.Player.vehicle())
            if t.sequence==1 then
                local value,err=L.Player.heal(5)
                assert(not value and err.code=="UNSUPPORTED")
                value,err=L.Vehicle.repair(vehicle)
                assert(not value and err.code=="NOT_OWNED")
            elseif t.sequence==2 then
                job=assert(L.Vehicle.repair(vehicle))
            elseif t.sequence==3 then
                local value,err=L.Task.result(job)
                assert(not value and err.code=="NOT_OWNED")
            end
        end)
    end))
    local function step(time,seat)
        local ok,err=r.tick(time,{player={id="p",vehicle="car",seat=seat},
            vehicles={car={speed=0}},world={waypoint={x=10,y=30,z=87}}})
        assert(ok,err)
    end
    step(0,1)
    step(40,0)
    step(80,1)
    r.stop()
end
