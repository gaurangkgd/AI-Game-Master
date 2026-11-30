/**
 * Display helpers for room names, descriptions, exits, item names, status, and beacon progress.
 * Pure presentation layer — never modifies game state.
 */

const ROOM_NAMES = {
  rocky_cove: "Rocky Cove",
  bluff_path: "Winding Bluff Path",
  cottage_porch: "Cottage Porch",
  keepers_cottage: "Keeper's Cottage",
  lighthouse_courtyard: "Lighthouse Courtyard",
  tackle_shop: "Stormwatch Chandlery",
  tower_base: "Tower Base",
  lantern_room: "Lantern Room",
  tower_top: "Lighthouse Lantern Room",
};

const ROOM_METADATA = {
  rocky_cove: {
    description:
      "You are standing on a quiet beach covered with small stones. Strong waves crash against the sharp rocks in the sea to the south, and a narrow path leads north up the rocky hill.",
    exits: [{ direction: "north", targetRoom: "bluff_path" }],
  },
  bluff_path: {
    description:
      "A narrow trail hugs the high cliff above the loud ocean. The path goes south to the beach, north to an open stone yard, and west onto a small cottage porch.",
    exits: [
      { direction: "south", targetRoom: "rocky_cove" },
      { direction: "north", targetRoom: "lighthouse_courtyard" },
      { direction: "west", targetRoom: "cottage_porch" },
    ],
  },
  cottage_porch: {
    description:
      "A covered wooden porch sits in front of the keeper's house, keeping you out of the heavy rain. The cliff trail goes east, and a strong oak door leads west into the cottage.",
    exits: [
      { direction: "east", targetRoom: "bluff_path" },
      { direction: "west", targetRoom: "keepers_cottage", doorId: "cottage_door" },
    ],
  },
  keepers_cottage: {
    description:
      "A cozy wood-paneled living room with a cold stone fireplace and a writing desk near a wet window. The porch door is to the east.",
    exits: [{ direction: "east", targetRoom: "cottage_porch", doorId: "cottage_door" }],
  },
  lighthouse_courtyard: {
    description:
      "A wide stone yard looking out over the stormy sea. A tall lighthouse tower with a locked iron door stands to the north, a supply shop is to the east, and the cliff path leads south.",
    exits: [
      { direction: "south", targetRoom: "bluff_path" },
      { direction: "east", targetRoom: "tackle_shop" },
      { direction: "north", targetRoom: "tower_base", doorId: "iron_door" },
    ],
  },
  tackle_shop: {
    description:
      "A warm, dry shop smelling of pine wood and sea air. Shelves behind the counter hold tools and beacon oil, and the doorway west leads back to the courtyard.",
    exits: [{ direction: "west", targetRoom: "lighthouse_courtyard" }],
  },
  tower_base: {
    description:
      "The wide, echoing ground floor inside the lighthouse tower. A black iron spiral staircase climbs up into the tower, and the heavy iron door leads south to the courtyard.",
    exits: [
      { direction: "south", targetRoom: "lighthouse_courtyard", doorId: "iron_door" },
      { direction: "up", targetRoom: "lantern_room" },
    ],
  },
  lantern_room: {
    description:
      "The glass room at the top of the lighthouse, high above the crashing waves. In the center stands the large glass lens above an oil tank and burner, and the stairs lead down.",
    exits: [{ direction: "down", targetRoom: "tower_base" }],
  },
  tower_top: {
    description:
      "The glass room at the top of the lighthouse, high above the crashing waves. Stairs lead down to the tower base.",
    exits: [{ direction: "down", targetRoom: "tower_base" }],
  },
};

const ITEM_NAMES = {
  brass_key: "Tarnished Brass Key",
  sea_amber: "Rough Sea Amber",
  ancient_anchor: "Ancient Barnacled Anchor",
  driftwood_carving: "Driftwood Gull Carving",
  copper_chisel: "Weathered Copper Chisel",
  iron_key: "Heavy Iron Key",
  silver_locket: "Engraved Silver Locket",
  lens_cloth: "Soft Lens Cloth",
  weathered_journal: "Weathered Keeper's Journal",
  beacon_oil: "Purified Beacon Oil",
  flint_striker: "Steel Flint Striker",
  medicinal_salve: "Jar of Medicinal Salve",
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

export function getRoomDescription(roomId) {
  if (!roomId) return "";
  return ROOM_METADATA[roomId]?.description || "";
}

export function getRoomExits(roomId, doors = {}) {
  const rawExits = ROOM_METADATA[roomId]?.exits || [];
  return rawExits.map((ex) => {
    const isLocked = ex.doorId ? Boolean(doors?.[ex.doorId]) : false;
    return {
      direction: ex.direction,
      targetRoom: ex.targetRoom,
      targetName: formatRoomName(ex.targetRoom),
      doorId: ex.doorId || null,
      locked: isLocked,
    };
  });
}

export function getGameStatus(worldFlags = {}) {
  if (worldFlags?.game_won) return "Won";
  if (worldFlags?.game_over) return "Lost";
  return "Playing";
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
