/**
 * Display helpers for room names, item names, and beacon progress.
 * Pure presentation layer — never modifies game state.
 */

const ROOM_NAMES = {
  rocky_cove: "Rocky Cove",
  bluff_path: "Winding Bluff Path",
  cottage_porch: "Cottage Porch",
  keepers_cottage: "Keeper's Cottage",
  lighthouse_courtyard: "Lighthouse Courtyard",
  tackle_shop: "Stormwatch Chandlery",
  tower_base: "Lighthouse Base",
  tower_top: "Lighthouse Lantern Room",
};

const ITEM_NAMES = {
  brass_key: "Tarnished Brass Key",
  sea_amber: "Sea Amber",
  ancient_anchor: "Ancient Anchor",
  driftwood_carving: "Driftwood Carving",
  copper_chisel: "Copper Chisel",
  iron_key: "Heavy Iron Key",
  silver_locket: "Silver Locket",
  lens_cloth: "Soft Lens Cloth",
  weathered_journal: "Weathered Journal",
  beacon_oil: "Purified Beacon Oil",
  flint_striker: "Flint Striker",
  medicinal_salve: "Medicinal Salve",
};

export function titleCaseId(id) {
  if (!id) return "";
  return id
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export function formatRoomName(roomId) {
  if (!roomId) return "Unknown Location";
  return ROOM_NAMES[roomId] || titleCaseId(roomId);
}

export function formatItemName(itemId) {
  if (!itemId) return "Unknown Item";
  return ITEM_NAMES[itemId] || titleCaseId(itemId);
}

export function getBeaconMilestones(worldFlags = {}) {
  return [
    {
      key: "cottage_door_unlocked",
      label: "Cottage Unlocked",
      done: Boolean(worldFlags.cottage_door_unlocked),
    },
    {
      key: "iron_door_unlocked",
      label: "Tower Entered",
      done: Boolean(worldFlags.iron_door_unlocked),
    },
    {
      key: "lens_cleaned",
      label: "Lens Polished",
      done: Boolean(worldFlags.lens_cleaned),
    },
    {
      key: "reservoir_fueled",
      label: "Oil Fueled",
      done: Boolean(worldFlags.reservoir_fueled),
    },
    {
      key: "beacon_restored",
      label: "Beacon Lit",
      done: Boolean(worldFlags.beacon_restored),
    },
  ];
}
