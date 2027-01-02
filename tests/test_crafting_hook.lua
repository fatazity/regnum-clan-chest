-- Offline test for crafting_hook.lua, run with:
--   CLAN_CHEST_OUT_DIR=/tmp/crafting_test luajit tests/test_crafting_hook.lua
local outdir = os.getenv("CLAN_CHEST_OUT_DIR")
assert(outdir, "set CLAN_CHEST_OUT_DIR")

T = {
  item_quality = {[15] = "Common"},
  item_material = {},
  item_subcategory = {[47] = "Long bows"},
  item_category = {},
  modifiers = {["31_4"] = "Epic"},
}

-- First snapshot: recipe is known but needed_items has not been captured yet
-- (simulates the player opening the window without selecting the recipe).
local first_recipes = {
  {
    recipe_id = 80101,
    ctype = "weapon",
    required_level = 40,
    result_item = {
      template_id = 80001,
      name = "Sample Long Bow",
      quality = 15,
      subcategory = 47,
      modifiers = {{category = 31, type = 4}},
    },
    needed_items = {},
  },
}

-- Second snapshot: the player selected the recipe, needed_items is now filled in.
local second_recipes = {
  {
    recipe_id = 80101,
    ctype = "weapon",
    required_level = 40,
    result_item = {
      template_id = 80001,
      name = "Sample Long Bow",
      quality = 15,
      subcategory = 47,
      modifiers = {{category = 31, type = 4}},
    },
    needed_items = {
      {template_id = 80010, needed_qty = 2},
      {template_id = 80011, needed_qty = 1},
    },
  },
}

local call_count = 0

CraftingMain = {}
CraftingMain.update = function(...)
  call_count = call_count + 1
  local self_arg = select(1, ...)
  assert(self_arg.marker == "test-self")
end

-- A live capture showed CraftingMain.update's real first argument is the
-- window object itself (hundreds of "__wxNNNN" widget handles, plus named
-- widget fields), not a DynamicDataStruct -- and it exposes a plain "data"
-- table. This mock matches that shape.
local function make_self_with_data(recipes)
  return {
    marker = "test-self",
    data = {
      recipes = recipes,
      craftable_items = {},
    },
  }
end

dofile("scripts/crafting_hook.lua")
assert(_G.__CRAFTING_CAPTURE_WRAPPED, "hook was not installed")

CraftingMain.update(make_self_with_data(first_recipes))
CraftingMain.update(make_self_with_data(second_recipes))
assert(call_count == 2, "original update was not called both times")

local capture_path = outdir .. "/crafting_capture.json"
local f = assert(io.open(capture_path, "r"), "capture file was not written")
local content = f:read("*a")
f:close()

assert(content:find('"snapshot_count":2'), "expected two snapshots recorded")
assert(content:find('"recipe_id":80101'), "missing recipe_id in capture")
assert(content:find('"template_id":80010'), "missing first needed_items entry")
assert(content:find('"template_id":80011'), "missing second needed_items entry")
assert(content:find('"name":"Sample Long Bow"'), "result_item name missing")
assert(content:find('"rarity_name":"Epic"'), "result_item rarity was not resolved from modifiers")
-- Both snapshots must be present (the first one's empty needed_items too),
-- proving the hook appends rather than overwrites within one session.
-- (The shared JSON encoder serializes an empty Lua table as "{}", since an
-- empty table is ambiguous between an empty array and an empty object.)
assert(content:find('"needed_items":{}'), "first snapshot's empty needed_items should still be present")

-- Fallback path: a second positional argument exposing the old
-- dds:get_dynamic_data_struct_array_var(name) method should still be found,
-- in case the engine calls update(self, dds) instead of data living on
-- self.data (we cannot be 100% sure which until more captures come in).
local third_recipes = {
  {
    recipe_id = 80102,
    ctype = "material",
    result_item = {template_id = 80010, name = "Sample Bowstring"},
    needed_items = {{template_id = 80012, needed_qty = 3}},
  },
}
local junk_self = {marker = "test-self"}
local method_dds = {
  get_dynamic_data_struct_array_var = function(self, name)
    if name == "recipes" then return third_recipes end
    if name == "craftable_items" then return {} end
    error("unexpected dds field: " .. tostring(name))
  end,
}
CraftingMain.update(junk_self, method_dds)
assert(call_count == 3, "original update was not called a third time")

f = assert(io.open(capture_path, "r"), "capture file was not rewritten")
content = f:read("*a")
f:close()
assert(content:find('"snapshot_count":3'), "expected a third snapshot recorded")
assert(content:find('"recipe_id":80102'), "method-based fallback on a later positional argument did not work")

-- A shape that matches none of our strategies must not crash the hook (pcall
-- in hooked_update is the last line of defense, but the diagnostics path
-- itself must also be safe) -- it should just log what it was given, filtered
-- so __wx* widget-handle noise does not flood the log, for the next round of
-- live-capture debugging.
local broken_self = {marker = "test-self", junk_field = 123}
CraftingMain.update(broken_self)
assert(call_count == 4, "original update was not called a fourth time")

local log_path = outdir .. "/crafting_hook_lua.log"
local lf = assert(io.open(log_path, "r"), "lua log was not written")
local log_content = lf:read("*a")
lf:close()
assert(log_content:find("update was called with 1 argument"), "argument count was not logged")
assert(log_content:find("arg1: type=table"), "diagnostics were not logged for the unrecognized shape")
assert(log_content:find("junk_field%(number%)"), "diagnostics did not list the mock's actual field")

print("done")
