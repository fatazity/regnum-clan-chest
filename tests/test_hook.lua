-- Offline test for clan_chest_hook.lua, run with:
--   CLAN_CHEST_OUT_DIR=/tmp/clan_chest_test luajit tests/test_hook.lua
local outdir = os.getenv("CLAN_CHEST_OUT_DIR")
assert(outdir, "set CLAN_CHEST_OUT_DIR")

T = {
  language = "eng",
  item_quality = {[18] = "Great"},
  item_material = {[53] = "Fine hardened wood"},
  item_subcategory = {[14] = "Short bows"},
  modifiers = {["8_4"] = "Critical chance", ["9_2"] = "Attack speed"},
  ui_elements = {["class_id_3"] = "Archer", ["subclass_0"] = "None"},
}

ClanChest = {}
ClanChest.update = function(dds)
  assert(dds.max_capacity == 40)
  ClanChestItems = {
    {
      template_id = 5548,
      name = "Golden viper bow",
      description = "test",
      count = 1,
      quality = 18,
      material = 53,
      subcategory = 14,
      category = 1,
      real_level = 74,
      required_level = 60,
      required_classes = {3},
      required_subclass = 0,
      modifiers = {
        {category = 31, type = 5},
        {category = 8, type = 4, min = 48, max = 48},
        {category = 9, type = 2, min = 5, max = 5, name = nil},
      },
      icon_texture = newproxy and newproxy(false) or nil,
      noop = function() end,
      shared = {1, 2, 3},
    },
    {
      template_id = 1431,
      name = "Dragon wings long bow",
      description = "",
      count = 2,
      quality = 18,
      material = 53,
      subcategory = 14,
      category = 1,
      real_level = 75,
      required_level = 60,
      required_classes = {},
      modifiers = {},
    },
  }
end

dofile("scripts/clan_chest_hook.lua")
assert(_G.__CLAN_CHEST_CAPTURE_WRAPPED, "hook was not installed")
ClanChest.update({max_capacity = 40, canadmin = true})
print("done")
