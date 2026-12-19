-- Canvas v3 layout contract, including all-or-nothing draw list expansion.
return function(new)
    for _,compact in ipairs({true,false}) do
        local r=new({"graphics.draw"},{canvas=true,layout=true,compactHud=compact})
        r.config.limits.draw.commands=72
        assert(r.start(function(L)
            local p,c=L.Math.vec2,L.Color.hex("#4BCE99")
            local D,measure=L.Draw,L.Font.measure
            local function fails(code, result, err)
                assert(result==nil and err and err.code==code,code)
            end
            L.Events.onTick(function()
                for _=1,64 do assert(measure("ok").lines==1) end
                fails("LIMIT",measure("one too many"))
            end)
            L.Events.onDraw(function()
                local m=measure("é\r\n\nB",{size=10,lineHeight=12})
                assert(m.width==6 and m.height==36 and m.glyphs==2 and m.lines==3)
                assert(not m.truncated and L.Graphics.usage().measurements==1)
                local narrow={size=10,maxWidth=5,overflow="clip"}
                local cut=measure("a",narrow)
                assert(cut.truncated and cut.glyphs==0 and cut.width==0)
                D.text("a",p(0,0),c,narrow)
                D.text("",p(1,1),c)
                fails("INVALID_ARGUMENT",measure("a",{maxLines=9}))
                fails("LIMIT",measure(string.rep("é",40)))
                fails("LIMIT",D.text("ok\n"..string.rep("x",80),p(0,0),c))
                fails("INVALID_ARGUMENT",D.text("a\nb",p(0,16380),c))
                fails("INVALID_ARGUMENT",D.circle(p(0,0),0,c))
                fails("INVALID_ARGUMENT",D.polyline({p(0,0),p(10,0),p(10,10)},c,1,true))
                fails("INVALID_ARGUMENT",D.polyline({p(0,0),p(10,0),p(10,3000)},c))
                assert(L.Graphics.usage().commands==0)
                local opts={size=10,align="right",lineHeight=12}
                D.text("é\n\nB",p(100,50),c,opts)
                D.text("abcdef",p(0,0),c,{size=10,maxWidth=19,overflow="ellipsis"})
                D.polyline({p(0,0),p(10,0),p(10,10),p(0,10)},c,2,true)
                D.circle(p(120,50),8,c)
                assert(L.Graphics.usage().commands==8)
                for _=1,63 do D.circle(p(1,1),1,c) end
                fails("LIMIT",D.text("a\nb",p(0,0),c))
                fails("LIMIT",D.polyline({p(0,0),p(1,0),p(1,1)},c))
                assert(L.Graphics.usage().commands==71)
                D.text("last",p(2,2),c)
                c.a,opts.size=0,64
            end)
        end))
        for i=1,2 do assert(r.tick(i,{})) end
        local list=r.draw(3,1920,1080)
        if r.state~="running" then
            for _,e in ipairs(r.events) do if e.kind=="fault" then error(e.data.message) end end
        end
        assert(#list==72 and list[72].text=="last")
        assert(list[1].position.x==94 and list[2].position.y==74 and list[3].text=="ab…")
        assert(list[1].color.a==255 and list[1].style.size==10)
        assert(list[7].rect.x==-1 and list[8].radius==8 and list[8].rect.x==112)
        assert(r.stop())
    end
end
