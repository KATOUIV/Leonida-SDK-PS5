-- Regression for the desktop and compact single-line recording paths.
return function(new)
    for _,compact in ipairs({true,false}) do
        local r = new({"graphics.draw"}, {singleLine=true,compactHud=compact})
        assert(r.start(function(L)
            L.Events.onDraw(function()
                local p = L.Math.vec2(20,30)
                local box = L.Math.rect(40,50,180,60)
                local color = L.Color.rgba(175,200,220,128)
                local style = {size=28}
                local _,e = L.Draw.text("two\nlines",p,color,style)
                assert(e.code=="UNSUPPORTED")
                _,e = L.Draw.text("test",p,color,{maxLines=1})
                assert(e.code=="UNSUPPORTED")
                _,e = L.Draw.text(string.rep("a",80),p,color,style)
                assert(e.code=="LIMIT")
                _,e = L.Draw.rect(box,color,8)
                assert(not e)
                _,e = L.Draw.text(string.rep("a",79),p,color,style)
                assert(not e)
                p.x,box.width,color.a,style.size=100,0,0,5
            end)
        end))
        assert(r.tick(10,{}))
        local list = r.draw(11,1920,1080)
        assert(r.state=="running" and #list==2)
        assert(list[1].rect.width==180 and list[1].color.a==128)
        assert(list[2].position.x==20 and list[2].color.a==128)
        assert(list[2].style.size==28 and #list[2].text==79)
        assert(r.stop())
    end
end
