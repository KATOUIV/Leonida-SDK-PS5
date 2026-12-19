-- Canvas v4 must make identical visibility decisions before either renderer.
return function(new)
    local function rejects(code, value, err)
        assert(value==nil and err and err.code==code,code)
    end
    for _,compact in ipairs({true,false}) do
        local r=new({"graphics.draw"},{compactHud=compact})
        assert(r.start(function(L)
            local D,G,p,b=L.Draw,L.Layout,L.Math.vec2,L.Math.rect
            local c=L.Color.hex("#F2AB12")
            assert(L.SDK.supports("Draw.clip") and L.SDK.supports("Animation.current"))
            assert(not L.SDK.supports("Draw.rotate"))
            local area=b(10,20,80,40)
            assert(G.contains(area,p(10,20)) and not G.contains(area,p(90,20)))
            assert(not G.contains(area,p(10,60)))
            local centre=G.point(area,0.5,0.5)
            assert(centre.x==50 and centre.y==40)
            local inset=G.inset(area,4,50)
            assert(inset.width==72 and inset.y==40 and inset.height==0)
            assert(not G.contains(inset,centre))
            local square=G.fit(area,1)
            assert(square.x==30 and square.y==20 and square.width==40 and square.height==40)
            assert(G.intersect(area,b(90,20,50,40))==nil)
            local overlap=G.intersect(area,b(80,10,20,20))
            assert(overlap.width==10 and overlap.height==10)
            rejects("INVALID_ARGUMENT",G.inset(area,-1))
            rejects("INVALID_ARGUMENT",G.fit(area,0))
            rejects("INVALID_ARGUMENT",G.point(area,0,1.1))
            rejects("INVALID_ARGUMENT",G.point(b(1e308,1,1e308,1),1,0))
            rejects("WRONG_PHASE",D.clip(area))
            L.Events.onDraw(function()
                D.push()
                D.translate(p(10,20))
                D.scale(2)
                D.clip(b(0,0,40,20))
                D.translate(p(-5,0))
                -- Screen area 10..90 x 20..60 stays fixed.
                D.rect(b(0,-10,60,50),c)
                D.rect(b(0,0,6,6),c,2)
                D.circle(p(5,5),4,c)
                D.circle(p(10,5),4,c)
                D.push()
                D.clip(b(10,0,20,20))
                D.line(p(-4,10),p(80,10),c,2)
                D.text("top\nlow\nout",p(10,0),c,{size=8,lineHeight=10})
                D.text("cut",p(29,0),c,{size=8})
                D.pop()
                D.clip(b(100,100,2,2))
                D.rect(b(1,1,20,20),c)
                D.pop()
                D.rect(b(1,1,2,2),c)
                assert(L.Graphics.usage().commands==11)
                D.clip(b(0,0,0,0))
                for i=1,60 do D.rect(area,c) end
                rejects("LIMIT",D.outline(area,c))
                assert(L.Graphics.usage().commands==71)
                D.rect(area,c)
                rejects("LIMIT",D.rect(area,c))
            end)
        end))
        assert(r.tick(0,{}))
        for frame=1,2 do
            local list=r.draw(frame,1920,1080)
            if r.state~="running" then
                for _,e in ipairs(r.events) do if e.kind=="fault" then error(e.data.message) end end
            end
            assert(#list==6)
            for i,op in ipairs(list) do
                assert(op.order==i)
                if not compact then assert(op.clip.x==0 and op.clip.width==1920 and op.clip.height==1080) end
            end
            local function bounds(i,x,y,w,h)
                local d=list[i]
                local t=d.transform or {a=1,tx=0,ty=0}
                assert(d.rect.x*t.a+t.tx==x and d.rect.y*t.a+t.ty==y)
                assert(d.rect.width*t.a==w and d.rect.height*t.a==h)
            end
            bounds(1,10,20,80,40)
            bounds(2,12,22,16,16)
            bounds(3,20,38,40,4)
            assert(list[4].text=="top" and list[5].text=="low")
            bounds(6,1,1,2,2)
        end
        assert(r.stop())
    end
    local denied=new({})
    assert(denied.start(function(L)
        -- All reviewed metadata is discoverable without gameplay grants.
        local total=0
        for name,info in pairs(denied.config.aliases) do
            local copy=assert(L.Native.describe(name))
            assert(copy.name==name and copy.operation==info.operation and copy.capability==info.capability)
            assert(L.SDK.supports(copy.operation) and not L.SDK.has(copy.capability))
            copy.operation="changed"
            assert(L.Native.describe(name).operation==info.operation)
            total=total+1
        end
        assert(total==22)
        assert(table.concat(L.Native.aliases("World.clock"),",")=="GET_CLOCK_HOURS,GET_CLOCK_MINUTES,GET_CLOCK_SECONDS")
        assert(not L.Native.describe("GET_ENTITY_HEALTH") and not L.Native.describe("GET_GAME_TIMER"))
        assert(not L.Native.describe("ENTITY.GET_ENTITY_SPEED") and not L.Native.describe("get_entity_speed"))
        L.Events.onTick(function()
            rejects("DENIED",L.Player.vehicle())
            rejects("DENIED",L.World.clock())
        end)
        L.Events.onDraw(function()
            local box=L.Math.rect(0,0,32,32)
            assert(L.Layout.fit(box,1).width==32)
            rejects("DENIED",L.Draw.clip(box))
        end)
    end))
    assert(denied.tick(0,{}))
    assert(#denied.draw(1,1920,1080)==0 and denied.state=="running")
    assert(denied.stop())
end
