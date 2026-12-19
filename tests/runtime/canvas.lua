-- Shared and compact recorders must agree on geometry, cost and errors.
return function(new)
    for _,compact in ipairs({true,false}) do
        local r=new({"graphics.draw"},{canvas=true,compactHud=compact,singleLine=true})
        r.config.limits.draw.commands=48
        assert(r.start(function(L)
            local D,M=L.Draw,L.Math
            local a=L.Color.hex("#fF002288")
            local b=L.Color.hex("#0044aa")
            assert(a.r==255 and a.b==34 and a.a==136 and b.a==255)
            local function fails(code,v,err) assert(not v and err and err.code==code,code) end
            fails("INVALID_ARGUMENT",L.Color.hex("#0+ff00"))
            L.Events.onDraw(function()
                local box=M.rect(4,8,80,40)
                D.push()
                D.translate(M.vec2(10,12))
                D.scale(2,M.vec2(2,2))
                D.rect(box,a,2)
                D.text("test",M.vec2(4,8),b,{size=12})
                fails("INVALID_ARGUMENT",D.text("large",M.vec2(0,0),b,{size=160}))
                fails("INVALID_ARGUMENT",D.rect(M.rect(0,0,2000,10),b))
                D.pop()
                fails("UNSUPPORTED",D.line(M.vec2(1,2),M.vec2(2,3),a))
                fails("UNSUPPORTED",D.outline(box,a,2,2))
                D.line(M.vec2(44,20),M.vec2(4,20),b,4)
                D.outline(M.rect(0,0,40,4),b,2)
                D.outline(box,b,2)
                D.gradient(box,a,b)
                D.gradient(box,b,a,"horizontal")
                assert(L.Graphics.usage().commands==25)
                for _=1,17 do D.rect(box,b) end
                fails("LIMIT",D.gradient(box,b,a))
                assert(L.Graphics.usage().commands==42)
                D.outline(box,a,2)
                fails("LIMIT",D.outline(box,b,2))
                D.rect(box,a)
                D.rect(box,b)
                fails("LIMIT",D.rect(box,b))
                assert(L.Graphics.usage().commands==48)
                b.b=0
            end)
        end))
        r.tick(0,{})
        local list=r.draw(0,1920,1080)
        if r.state~="running" then
            for _,e in ipairs(r.events) do if e.kind=="fault" then error(e.data.message) end end
        end
        assert(#list==48)
        if compact then
            local box=list[1].rect
            assert(box.x==16 and box.y==26 and box.width==160 and box.height==80 and list[1].radius==4)
            assert(list[2].style.size==24 and list[2].position.x==16 and list[2].position.y==26)
        else
            local t=list[1].transform
            assert(t.a==2 and t.d==2 and t.tx==8 and t.ty==10)
        end
        assert(list[3].rect.width==40 and list[3].rect.y==18)
        assert(list[10].rect.height==5 and list[17].rect.y==43 and list[17].color.b==170)
        assert(list[18].rect.width==10 and list[25].rect.x==74 and list[25].color.a==136)
        assert(list[48].color.b==170)
        r.stop("stopped")
    end
end
