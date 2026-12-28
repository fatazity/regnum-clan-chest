-- Runtime hook injected into Champions of Regnum's client gameplay Lua state.
--
-- The C preload library loads this file via LuaEntity::run_script(path), which
-- is the same state that defines ClanChest.  We wrap ClanChest.update(dds):
-- the server sends the complete clan chest data when the chest is opened, and
-- the official update() turns it into the global ClanChestItems array.  We let
-- the original update run, then serialise that array to JSON on disk.
--
-- This file must be plain Lua 5.1 (LuaJIT).  It is deliberately idempotent:
-- the preload retries it until the marker file exists.

local function env(name, fallback)
    local v = os.getenv(name)
    if v and v ~= "" then return v end
    return fallback
end

local OUT_DIR = env("CLAN_CHEST_OUT_DIR", "data")
local CAPTURE_PATH = OUT_DIR .. "/clan_chest_capture.json"
local MARKER_PATH = OUT_DIR .. "/clan_chest_hook_installed.txt"
local LOG_PATH = OUT_DIR .. "/clan_chest_hook_lua.log"

local function log(msg)
    local f = io.open(LOG_PATH, "a")
    if f then
        f:write(os.date("%Y-%m-%d %H:%M:%S ") .. tostring(msg) .. "\n")
        f:close()
    end
end

local function write_file(path, data)
    local f, err = io.open(path, "w")
    if not f then
        log("cannot open " .. tostring(path) .. ": " .. tostring(err))
        return false
    end
    f:write(data)
    f:close()
    return true
end

local function mark_installed()
    write_file(MARKER_PATH, "installed\n")
end

if _G.__CLAN_CHEST_CAPTURE_WRAPPED then
    mark_installed()
    return
end

if not (ClanChest and type(ClanChest.update) == "function") then
    -- The client scripts are not loaded into this state yet.  The preload
    -- retries every few seconds until this succeeds.
    return
end

----------------------------------------------------------------------------
-- JSON
----------------------------------------------------------------------------

local function json_string(s)
    -- Escape per JSON; bytes above 0x1f pass through untouched (Lua strings
    -- from the game are UTF-8 for the English client).
    s = s:gsub('[%z\1-\31\\"]', function(c)
        if c == '"' then return '\\"' end
        if c == '\\' then return '\\\\' end
        if c == '\n' then return '\\n' end
        if c == '\r' then return '\\r' end
        if c == '\t' then return '\\t' end
        return string.format("\\u%04x", string.byte(c))
    end)
    return '"' .. s .. '"'
end

local unsupported = {
    ["function"] = true,
    userdata = true,
    thread = true,
}

local MAX_DEPTH = 12

local function json_value(v, depth, seen)
    local tv = type(v)
    if v == nil then return "null" end
    if tv == "boolean" then return v and "true" or "false" end
    if tv == "number" then
        if v ~= v then return "null" end -- NaN
        if v == math.huge or v == -math.huge then return "null" end
        return tostring(v)
    end
    if tv == "string" then return json_string(v) end
    if tv ~= "table" then return "null" end
    if depth >= MAX_DEPTH then return '"<max-depth>"' end
    if seen[v] then return '"<cycle>"' end

    -- Work out whether this is an array (keys 1..#t, no other keys).
    local n, max, is_array = 0, 0, true
    for k in pairs(v) do
        n = n + 1
        if type(k) == "number" and k > 0 and math.floor(k) == k then
            if k > max then max = k end
        else
            is_array = false
        end
    end
    if n == 0 then return "{}" end

    seen[v] = true
    local out
    if is_array and max == n then
        local parts = {}
        for i = 1, max do
            parts[i] = json_value(v[i], depth + 1, seen)
        end
        out = "[" .. table.concat(parts, ",") .. "]"
    else
        local keys = {}
        for k in pairs(v) do
            if not unsupported[type(v[k])] then
                keys[#keys + 1] = k
            end
        end
        table.sort(keys, function(a, b)
            return tostring(a) < tostring(b)
        end)
        local parts = {}
        for _, k in ipairs(keys) do
            parts[#parts + 1] = json_string(tostring(k)) .. ":"
                .. json_value(v[k], depth + 1, seen)
        end
        out = "{" .. table.concat(parts, ",") .. "}"
    end
    seen[v] = nil
    return out
end

----------------------------------------------------------------------------
-- Resolve numeric IDs to the English names the client displays.
----------------------------------------------------------------------------

local function lookup(tbl, id)
    if not tbl or id == nil then return nil end
    local v = tbl[id]
    if v == nil then
        v = tbl[tostring(id)]
    end
    -- The game's text manager returns strings such as
    -- "[err][item_quality][-1]" for unknown ids.  Do not store those in the
    -- capture; the web app already treats missing values as unknown.
    if type(v) == "string" and v:sub(1, 5) == "[err]" then
        return nil
    end
    return v
end

local KIND_NAMES = {
    [1] = "Common",
    [2] = "Special",
    [3] = "Magical",
    [4] = "Epic",
    [5] = "Legendary",
    [6] = "Unique",
}

local function resolve_names(item)
    local out = {}
    for k, v in pairs(item) do out[k] = v end

    if T then
        out.quality_name   = lookup(T.item_quality, item.quality)
        out.material_name  = lookup(T.item_material, item.material)
        out.subcategory_name = lookup(T.item_subcategory, item.subcategory)
        out.category_name  = lookup(T.item_category, item.category)

        if type(item.required_classes) == "table" then
            local names = {}
            for i, cid in ipairs(item.required_classes) do
                local ui = T.ui_elements
                names[i] = (ui and ui["class_id_" .. tostring(cid)])
                    or tostring(cid)
            end
            out.required_class_names = names
        end
        if item.required_subclass ~= nil and T.ui_elements then
            out.required_subclass_name =
                T.ui_elements["subclass_" .. tostring(item.required_subclass)]
        end

    end

    -- Modifiers: wrap each entry so the web app gets the English label and
    -- still sees the raw category/type/value fields.  The game's modifier
    -- labels are keyed by "<category>_<type>" in T.modifiers.
    if type(item.modifiers) == "table" then
        local mods = {}
        local rarity_id, rarity_name = nil, nil
        local modifier_table = T and T.modifiers

        for i, m in ipairs(item.modifiers) do
            if type(m) == "table" then
                local copy = {}
                for k, v in pairs(m) do copy[k] = v end

                if m.category ~= nil and m.type ~= nil and modifier_table then
                    local key = tostring(m.category) .. "_" .. tostring(m.type)
                    copy.name = lookup(modifier_table, key)
                end

                -- Category 31 is the item's rarity/kind modifier
                -- (Common, Special, Magical, Epic, Legendary, Unique).
                -- The tooltip shows this at the bottom of the item panel and
                -- colours the item name by it.
                if m.category ~= nil and tonumber(m.category) == 31 then
                    rarity_id = m.type
                    rarity_name = copy.name
                end
                mods[i] = copy
            else
                mods[i] = m
            end
        end

        out.modifiers = mods
        if rarity_id ~= nil then
            out.rarity_id = rarity_id
            out.rarity_name = rarity_name or KIND_NAMES[tonumber(rarity_id)]
        end
    end

    return out
end

----------------------------------------------------------------------------
-- Capture
----------------------------------------------------------------------------

local function write_capture(dds)
    local items = {}
    local src = ClanChestItems
    if type(src) == "table" then
        for i = 1, #src do
            local item = src[i]
            if type(item) == "table" then
                items[i] = resolve_names(item)
            end
        end
    end

    local meta = {
        captured_at = os.date("!%Y-%m-%dT%H:%M:%SZ"),
        source = "ClanChest.update(dds) runtime hook",
        item_count = #items,
        max_capacity = dds and dds.max_capacity or nil,
        canadmin = dds and dds.canadmin or nil,
    }

    local payload = {
        schema = "clan-chest-capture/1",
        meta = meta,
        items = items,
    }

    local json = json_value(payload, 0, {})
    local tmp = CAPTURE_PATH .. ".tmp"
    if write_file(tmp, json) then
        local ok, err = os.rename(tmp, CAPTURE_PATH)
        if not ok then
            -- os.rename may be unavailable/denied; fall back to direct write.
            write_file(CAPTURE_PATH, json)
            os.remove(tmp)
            log("rename failed: " .. tostring(err))
        end
        log("captured " .. tostring(#items) .. " item(s) -> " .. CAPTURE_PATH)
    end
end

local original_update = ClanChest.update

local function hooked_update(dds, ...)
    local result = original_update(dds, ...)
    -- Never let a serialisation failure break the official UI.
    local ok, err = pcall(write_capture, dds)
    if not ok then
        log("capture error: " .. tostring(err))
    end
    return result
end

ClanChest.update = hooked_update
_G.__CLAN_CHEST_CAPTURE_WRAPPED = true
mark_installed()
log("installed runtime hook on ClanChest.update")
