return function(new)
    local function expect(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code)
    end
    local function close(value,want)
        assert(math.abs(value-want)<0.000001)
    end
    local r=new({"input.read"})
    local s={}
    assert(r.start(function(L)
        local I=L.Input
        assert(L.SDK.supports("Input.stick") and L.SDK.supports("Input.trigger"))
        expect("WRONG_PHASE",I.stick("left"))
        expect("WRONG_PHASE",I.trigger("r2"))
        L.Events.onTick(function()
            if not L.SDK.has("input.read") then
                expect("DENIED",I.stick("left"))
                expect("DENIED",I.trigger("r2"))
                s=nil
                return
            end
            expect("INVALID_ARGUMENT",I.trigger("l1"))
            expect("INVALID_ARGUMENT",I.stick("l2"))
            expect("INVALID_ARGUMENT",I.stick("right",-0.001))
            expect("INVALID_ARGUMENT",I.stick("left",0.951))
            expect("INVALID_ARGUMENT",I.stick("left",0/0))
            s={ok=I.available(),a=I.stick("left"),b=I.stick("right",0),
               c=I.stick("left",0.95),l=I.trigger("l2"),r=I.trigger("r2"),
               down=I.pressed("l2"),up=I.released("l2"),held=I.held("l2")}
            s.b.x=9
            s.b=I.stick("right",0)
        end)
    end))
    local sample={left={x=0.15,y=0},right={x=-1,y=1},l2=0,r2=0.125}
    local function tick(time,taken)
        r.config.owners["input.focus"]=taken
        assert(r.tick(time,{input=sample}))
    end
    tick(0)
    assert(s.ok and s.a.x==0 and s.a.y==0 and s.r==0.125)
    close(s.b.x,-math.sqrt(0.5))
    close(s.b.y,math.sqrt(0.5))
    sample.left.x=0.575
    sample.l2=0.55
    tick(10)
    close(s.a.x,0.5)
    assert(s.c.x==0 and s.held and s.down and not s.up)
    sample.l2=0.46
    tick(20)
    assert(s.held and not s.down and not s.up)
    sample.l2=0.45
    tick(30)
    assert(not s.held and s.up)
    sample.l2=1.5
    sample.r2=-0.3
    tick(40,true)
    assert(not s.ok and s.l==0 and s.r==0 and s.a.x==0 and s.b.y==0)
    tick(50)
    assert(s.ok and not s.down and not s.held and s.l==1 and s.r==0)
    sample.available=false
    tick(60)
    assert(not s.ok and s.l==0 and s.b.x==0)
    sample.available=true
    r.setGrants({})
    tick(70)
    assert(s==nil)
    r.setGrants({"input.read"})
    tick(80)
    assert(s.ok and not s.down and s.l==1)
    assert(r.stop())
end
