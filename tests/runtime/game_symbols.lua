-- Symbols v1, both display list formats. No controller or graphics assets are needed.
return function(new)
    local function ok(_,err) assert(not err,err and err.code) end
    local function fails(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code)
    end
    local function point(x,y) return {x=x,y=y} end
    local buttons={"cross","circle","square","triangle","dpadUp","dpadRight","dpadDown","dpadLeft",
                   "l1","r1","l2","r2","l3","r3","touchpad"}
    for _,compact in ipairs({true,false}) do
        local r=new({"graphics.draw"},{compactHud=compact})
        local D,usage,action
        local center=point(200,200)
        assert(r.config.gameSymbols and #r.config.blipKinds==1609)
        assert(r.start(function(L)
            D,usage=L.Draw,L.Graphics.usage
            assert(L.SDK.supports("Draw.button") and L.SDK.supports("Draw.blip"))
            assert(not L.SDK.has("graphics.assets") and not L.SDK.has("input.read"))
            fails("WRONG_PHASE",D.button("cross",center,16))
            fails("WRONG_PHASE",D.blip("blip.1160",center,16))
            L.Events.onDraw(function() action() end)
        end))
        assert(r.tick(0,{}))
        local frame=0
        local function render(count,fn)
            action=fn
            frame=frame+1
            local list=r.draw(frame,1920,1080)
            for _,e in ipairs(r.events) do
                if e.kind=="fault" then error(e.data.message) end
            end
            assert(r.state=="running" and #list==count,"Wrong command count in frame "..frame)
            for i,c in ipairs(list) do
                assert(c.order==i and c.color.r==255 and c.color.g==255 and c.color.b==255 and c.color.a==255)
                assert((c.transform==nil)==compact)
            end
            return list
        end
        local function budget(n)
            local u=usage()
            assert(u.commands==n and u.points==4*n and u.glyphs==0 and u.measurements==0)
        end
        local list=render(#buttons+2,function()
            for _,name in ipairs(buttons) do ok(D.button(name,center,8)) end
            ok(D.blip("blip.0001",center,256))
            ok(D.blip("blip.1609",center,8))
            budget(#buttons+2)
        end)
        for i,name in ipairs(buttons) do assert(list[i].op=="button" and list[i].name==name) end
        assert(list[#buttons+1].name=="blip.0001" and list[#list].name=="blip.1609")
        render(0,function()
            fails("INVALID_ARGUMENT",D.button("Cross",center,32))
            fails("INVALID_ARGUMENT",D.button("cross",{x=0},32))
            for _,id in ipairs({"blip.0000","blip.1610","blip.1","Blip.0001","blip.0-01","blip.1160 "}) do
                fails("INVALID_ARGUMENT",D.blip(id,center,32))
            end
            for _,id in ipairs({"blip.0006","blip.0110"}) do
                fails("UNSUPPORTED",D.blip(id,center,32))
            end
            ok(D.scale(2))
            fails("INVALID_ARGUMENT",D.button("cross",center,7.99))
            fails("INVALID_ARGUMENT",D.blip("blip.1160",center,129))
            ok(D.scale(0.25))
            fails("INVALID_ARGUMENT",D.button("cross",center,15))
            fails("INVALID_ARGUMENT",D.blip("blip.1160",center,257))
            ok(D.rotate(90))
            fails("UNSUPPORTED",D.button("cross",center,32))
            fails("UNSUPPORTED",D.blip("blip.1160",center,32))
            budget(0)
        end)
        local transformed=render(1,function()
            local at=point(100,110)
            ok(D.translate(point(25,35)))
            ok(D.scale(2))
            ok(D.opacity(0.5))
            ok(D.blip("blip.1160",at,20))
            at.x=999
            budget(1)
        end)[1]
        local t=transformed.transform or {a=1,tx=0,ty=0}
        local box=transformed.rect
        assert(transformed.op=="blip" and transformed.name=="blip.1160" and transformed.opacity==0.5)
        assert(box.x*t.a+t.tx==205 and box.y*t.a+t.ty==235)
        assert(box.width*t.a==40 and box.height*t.a==40)
        local clipped=render(2,function()
            ok(D.button("l1",point(1,1),20))
            ok(D.push())
            ok(D.clip({x=190,y=190,width=20,height=20}))
            ok(D.blip("blip.1160",point(201,200),20))
            ok(D.button("cross",center,20))
            ok(D.pop())
            ok(D.blip("blip.1160",point(201,200),20))
            budget(4)
        end)
        assert(clipped[1].name=="cross" and clipped[2].name=="blip.1160")
        render(72,function()
            for i=1,72 do ok(D.button("cross",center,32)) end
            fails("LIMIT",D.button("square",center,32))
            fails("LIMIT",D.blip("blip.1160",center,32))
            budget(72)
        end)
        r.setGrants({})
        render(0,function()
            fails("DENIED",D.button("cross",center,32))
            fails("DENIED",D.blip("blip.1160",center,32))
        end)
        r.setGrants({"graphics.draw"})
        render(1,function() ok(D.button("circle",center,32)) budget(1) end)
        r.stop("manual")
    end
end
