-- Playback speed in steps of 0.25: ] faster, [ slower, Backspace back to 1.
-- Forced bindings, because Celluloid's own [ ] (10% steps) win over input.conf.
local function show()
    local t = string.format("%.2f", mp.get_property_number("speed")):gsub("0+$", ""):gsub("%.$", "")
    mp.osd_message("Speed " .. t .. "×", 1.2)
end

local function step(d)
    local s = mp.get_property_number("speed", 1)
    -- snap to the 0.25 grid, so 1.1 from Celluloid's keys goes to 1.25 and not 1.35
    if d > 0 then s = (math.floor(s / 0.25 + 1e-6) + 1) * 0.25 else s = (math.ceil(s / 0.25 - 1e-6) - 1) * 0.25 end
    s = math.max(0.25, math.min(4, s))
    mp.set_property_number("speed", s)
    show()
end

mp.add_forced_key_binding("]", "speed-up", function() step(1) end, {repeatable = true})
mp.add_forced_key_binding("[", "speed-down", function() step(-1) end, {repeatable = true})
mp.add_forced_key_binding("BS", "speed-reset", function() mp.set_property_number("speed", 1); show() end)
