-- Runtime hook injected into Champions of Regnum's client gameplay Lua state.
--
-- The C preload library loads this file via LuaEntity::run_script(path), the
-- same mechanism used by clan_chest_hook.lua.  We wrap CraftingMain.update(dds):
-- the server sends the crafting recipe list when the Crafting window opens
-- (and refines it as the player selects individual recipes), and the official
-- update() unpacks it from the DynamicDataStruct.  We let the original update
-- run, then independently read "recipes" and "craftable_items" off the same
-- dds argument and append a snapshot of what we saw to a JSON array.
--
-- Unlike clan_chest_hook.lua (one chest opening returns everything, so it is
-- safe to overwrite the capture every time), a single CraftingMain.update may
-- not carry every recipe's full "needed_items" detail yet -- the player may
-- need to click through the recipe list for the server to fill it in.  This
-- hook does not attempt to merge across calls itself (that would need a JSON
-- parser on the Lua side); it just keeps every snapshot seen during this game
-- session in memory and writes them all out as an array.  tools/export_recipes.py
-- does the merging, across snapshots in one capture and across capture runs.
--
-- This file must be plain Lua 5.1 (LuaJIT).  It is deliberately idempotent:
-- the preload retries it until the marker file exists.

local function env(name, fallback)
    local v = os.getenv(name)
    if v and v ~= "" then return v end
    return fallback
end

local OUT_DIR = env("CLAN_CHEST_OUT_DIR", "data")
local CAPTURE_PATH = OUT_DIR .. "/crafting_capture.json"
-- Shared with clan_chest_hook.lua: native/clan_chest_hook.cpp checks this
-- exact filename to know a hook installed successfully, regardless of which
-- Lua source was injected.
local MARKER_PATH = OUT_DIR .. "/clan_chest_hook_installed.txt"
local LOG_PATH = OUT_DIR .. "/crafting_hook_lua.log"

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

if _G.__CRAFTING_CAPTURE_WRAPPED then
    mark_installed()
    return
end

if not (CraftingMain and type(CraftingMain.update) == "function") then
    -- The client scripts are not loaded into this state yet.  The preload
    -- retries every few seconds until this succeeds.
    return
end

----------------------------------------------------------------------------
-- JSON (same encoder as clan_chest_hook.lua)
----------------------------------------------------------------------------

local function json_string(s)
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
-- Resolve numeric IDs to the English names the client displays (result_item
-- only; needed_items are left raw since they are identified by template_id
-- and resolved later against data/item_catalog.json in tools/bom.py).
----------------------------------------------------------------------------

local function lookup(tbl, id)
    if not tbl or id == nil then return nil end
    local v = tbl[id]
    if v == nil then
        v = tbl[tostring(id)]
    end
    if type(v) == "string" and v:sub(1, 5) == "[err]" then
        return nil
    end
    return v
end

local function resolve_result_item(item)
    if type(item) ~= "table" then return item end
    local out = {}
    for k, v in pairs(item) do out[k] = v end

    if T then
        out.quality_name = lookup(T.item_quality, item.quality)
        out.material_name = lookup(T.item_material, item.material)
        out.subcategory_name = lookup(T.item_subcategory, item.subcategory)
        out.category_name = lookup(T.item_category, item.category)
    end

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
            out.rarity_name = rarity_name
        end
    end

    return out
end

----------------------------------------------------------------------------
-- Capture
----------------------------------------------------------------------------

local snapshot_texts = {}
local diagnostics_logged = false

-- The first live capture showed that CraftingMain.update's sole argument is
-- NOT a DynamicDataStruct: it is the CraftingMain window object itself (self)
-- -- hundreds of "__wxNNNN" widget handles plus named widget fields
-- (btn_craft_item, box_desc_recipe, ...) matching CraftingMain.xml 1:1. That
-- means the engine calls this as a method (self:update(dds)), so the real
-- dds is a later positional argument we were discarding into "...", and/or
-- the official update() stashes its resolved data onto self.data for later
-- use by other handlers. Search every argument we were actually given, and
-- one level into each argument's own table fields, instead of assuming which
-- position or field holds it.

local function is_noisy_key(k)
    -- wx widget handles: there are 1000+ of these on the window object and
    -- they are never where recipe data lives.
    return type(k) == "string" and k:match("^__wx%d+$") ~= nil
end

local function summarize_table(t)
    local keys = {}
    local noisy = 0
    local nested = {}
    local ok = pcall(function()
        for k, v in pairs(t) do
            if is_noisy_key(k) then
                noisy = noisy + 1
            else
                keys[#keys + 1] = tostring(k) .. "(" .. type(v) .. ")"
                if type(v) == "table" then
                    nested[#nested + 1] = k
                end
            end
        end
    end)
    if not ok then return "(pairs() iteration failed)", {} end
    table.sort(keys)
    local summary = table.concat(keys, ", ")
    if noisy > 0 then
        summary = summary .. (summary ~= "" and ", " or "") .. "(+" .. noisy .. " __wx* widget handles omitted)"
    end
    return summary ~= "" and summary or "(none)", nested
end

local function log_table_diagnostics(label, t)
    log(label .. ": type=" .. type(t) .. " tostring=" .. tostring(t))
    if type(t) ~= "table" then return end
    local summary, nested = summarize_table(t)
    log(label .. " fields: " .. summary)
    for _, key in ipairs(nested) do
        local nested_summary = select(1, summarize_table(t[key]))
        log(label .. "." .. tostring(key) .. " fields: " .. nested_summary)
    end
    local mt = getmetatable(t)
    if mt then
        log(label .. " has a metatable")
    end
end

local function log_all_diagnostics(args)
    if diagnostics_logged then return end
    diagnostics_logged = true
    log("update was called with " .. #args .. " argument(s)")
    for i, a in ipairs(args) do
        log_table_diagnostics("arg" .. i, a)
    end
end

local function try_field(container, name)
    if type(container) ~= "table" then return nil end
    local v = container[name]
    if type(v) == "table" then return v end
    return nil
end

local function try_method_or_global(container, name)
    if type(container) ~= "table" then return nil end
    if type(container.get_dynamic_data_struct_array_var) == "function" then
        local ok, result = pcall(container.get_dynamic_data_struct_array_var, container, name)
        if ok and result ~= nil then return result end
    end
    if type(_G.get_dynamic_data_struct_array_var) == "function" then
        local ok, result = pcall(_G.get_dynamic_data_struct_array_var, container, name)
        if ok and result ~= nil then return result end
    end
    return nil
end

-- Search every argument, each argument's own "data" table (the field we saw
-- the window object expose), then fall back to method/global-function calls.
local function find_array(args, name)
    for _, a in ipairs(args) do
        local v = try_field(a, name)
        if v ~= nil then return v end
    end
    for _, a in ipairs(args) do
        local v = try_field(try_field(a, "data") or {}, name)
        if v ~= nil then return v end
    end
    for _, a in ipairs(args) do
        local v = try_method_or_global(a, name)
        if v ~= nil then return v end
    end
    return nil
end

local function snapshot_recipe(recipe)
    if type(recipe) ~= "table" then return recipe end
    local out = {}
    for k, v in pairs(recipe) do out[k] = v end
    if recipe.result_item then
        out.result_item = resolve_result_item(recipe.result_item)
    end
    return out
end

local function write_capture(args)
    local recipes_raw = find_array(args, "recipes")
    local craftable_raw = find_array(args, "craftable_items")

    if recipes_raw == nil and craftable_raw == nil then
        log_all_diagnostics(args)
    end

    local recipes = {}
    if type(recipes_raw) == "table" then
        for i = 1, #recipes_raw do
            recipes[i] = snapshot_recipe(recipes_raw[i])
        end
    end

    local snapshot = {
        captured_at = os.date("!%Y-%m-%dT%H:%M:%SZ"),
        recipes = recipes,
        craftable_items = craftable_raw,
    }

    snapshot_texts[#snapshot_texts + 1] = json_value(snapshot, 0, {})

    local meta = {
        source = "CraftingMain.update(dds) runtime hook",
        snapshot_count = #snapshot_texts,
        last_captured_at = snapshot.captured_at,
    }

    local payload = '{"schema":"crafting-capture/1","meta":'
        .. json_value(meta, 0, {})
        .. ',"snapshots":[' .. table.concat(snapshot_texts, ",") .. "]}"

    local tmp = CAPTURE_PATH .. ".tmp"
    if write_file(tmp, payload) then
        local ok, err = os.rename(tmp, CAPTURE_PATH)
        if not ok then
            write_file(CAPTURE_PATH, payload)
            os.remove(tmp)
            log("rename failed: " .. tostring(err))
        end
        log("captured " .. tostring(#recipes) .. " recipe(s) (snapshot "
            .. tostring(#snapshot_texts) .. ") -> " .. CAPTURE_PATH)
    end
end

local original_update = CraftingMain.update

local function hooked_update(...)
    local args = {...}
    local result = original_update(...)
    local ok, err = pcall(write_capture, args)
    if not ok then
        log("capture error: " .. tostring(err))
    end
    return result
end

CraftingMain.update = hooked_update
_G.__CRAFTING_CAPTURE_WRAPPED = true
mark_installed()
log("installed runtime hook on CraftingMain.update")
