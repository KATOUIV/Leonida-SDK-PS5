probe(speedometer, function(L, callbacks)
    local car, label = nil, nil
    L.Player = {vehicle = function() return car end}
    L.Vehicle = {speed = function() return 10 end}
    L.Graphics = {safeArea = function() return {x=20,y=10,width=1800,height=960} end}
    L.Math = {rect = function() return {} end, vec2 = function() return {} end,
              clamp = function(n) return n end}
    L.Draw = {rect = function() end, text = function(value) label = value end}
    callbacks.tick()
    callbacks.draw()
    assert(label == nil)
    car = {}
    callbacks.tick()
    callbacks.draw()
    assert(label == "036 km/h")
    car, label = nil, nil
    callbacks.tick()
    callbacks.draw()
    assert(label == nil)
end)
