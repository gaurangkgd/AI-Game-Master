# The Last Beacon - Complete Game Rules & Mechanics

## 1. System Overview & Philosophy

**The Last Beacon** is an original, deterministic text adventure game designed to be executed by a game engine or Game Master without ambiguity. Every state transition, action precondition, rejection reason code, item movement, and resource calculation is explicitly specified.

---

## 2. World & Game State Definition

### 2.1 State Components
The complete game state consists of:
1. **Player State**:
   - `current_room`: String (Room ID). Initial: `"rocky_cove"`.
   - `health`: Integer in `[0, 10]`. Initial: `10`. Maximum: `10`.
   - `coins`: Non-negative integer (`>= 0`). Initial: `5`.
   - `inventory`: List of Item IDs. Initial: `[]` (empty list). Maximum capacity: `5` items.
2. **Room Item Placements**:
   - Dictionary mapping each `room_id` to a list of Item IDs currently residing on the floor of that room.
3. **Locked Doors State**:
   - Dictionary mapping door IDs (`"cottage_door"`, `"iron_door"`) to boolean `is_locked`. Initial: `true` for both.
4. **NPC State**:
   - `barnaby_the_chandler`: Located in `"tackle_shop"`. Holds a `stock` list of Item IDs available for purchase: `["beacon_oil", "flint_striker", "medicinal_salve"]`.
5. **World Flags**:
   - `cottage_door_unlocked`: Boolean. Initial: `false`.
   - `iron_door_unlocked`: Boolean. Initial: `false`.
   - `lens_cleaned`: Boolean. Initial: `false`.
   - `reservoir_fueled`: Boolean. Initial: `false`.
   - `beacon_restored`: Boolean. Initial: `false`.
   - `game_won`: Boolean. Initial: `false`.
   - `game_over`: Boolean. Initial: `false`.
6. **Consumed Items Set**:
   - Set of Item IDs permanently removed from the game world upon valid consumption. Initial: `set()`.

---

## 3. Core Mechanics

### 3.1 Item Conservation Principle
- There are exactly **12 unique items** in the game.
- At all times prior to consumption, each item exists in **exactly one** of the following locations:
  1. In a room's `items` list.
  2. In the player's `inventory` list.
  3. In the shopkeeper's (`barnaby_the_chandler`) `stock` list.
- An item can never be duplicated, multiplied, or vanish silently.
- When an item is consumed by an explicit rule (e.g., `lens_cloth`, `beacon_oil`, `medicinal_salve`), it transitions permanently to the `consumed_items` set and ceases to exist in any room, inventory, or shop stock.

### 3.2 Inventory Capacity
- The player inventory holds a maximum of **5 items**.
- Attempting to take an item from a room or buy an item from the shopkeeper when `len(player.inventory) == 5` is rejected with reason code `INVENTORY_FULL`.

### 3.3 Health System
- Starting Health: `10`. Range: `[0, 10]`.
- Health can never exceed `10` or fall below `0`.
- **Healing**:
  - `use medicinal_salve` restores `3` health points: `health = min(10, health + 3)`. Consumes `medicinal_salve`.
- **Hazards & Damage**:
  - Attempting to take the non-portable `ancient_anchor` lacerates the player's hands on razor-sharp barnacles: deals `1` damage (`health = max(0, health - 1)`).
  - Attempting to use the `flint_striker` in `lantern_room` before fuel has been added (`reservoir_fueled == false`) results in dry metal sparking back onto the player's fingers: deals `2` damage (`health = max(0, health - 2)`). *Note: Inventory possession of `flint_striker` is strictly verified first; if the player does not possess the item, `ITEM_NOT_IN_INVENTORY` is returned immediately and zero damage is applied.*
- **Loss Condition**:
  - If `health` reaches `0` through any damage event, the game ends immediately:
    - `game_over` is set to `true`.
    - `game_won` is set to `false`.
    - The player loses the game.

### 3.4 Economy & Currency System
- Starting Coins: `5`.
- Coins are represented as a non-negative integer.
- Coins change **only** through valid trade transactions (`trade buy` and `trade sell`).
- Player can never spend more coins than they possess. If `coins < item.price`, the purchase is rejected with reason code `INSUFFICIENT_COINS`.
- Buyback values are fixed and documented in Section 6.

### 3.5 Doors & Locking Mechanics
- Exactly two locked doors exist:
  1. `cottage_door`: Connects `cottage_porch` (west) and `keepers_cottage` (east). Requires `brass_key`.
  2. `iron_door`: Connects `lighthouse_courtyard` (north) and `tower_base` (south). Requires `iron_key`.
- When unlocked via `use <key_id>`, the door is **permanently unlocked**:
  - `is_locked` becomes `false`.
  - The corresponding world flag (`cottage_door_unlocked` or `iron_door_unlocked`) is set to `true`.
  - Bidirectional passage through that doorway is permanently enabled.
  - The key item is **retained** in the player's inventory (not consumed).

### 3.6 Win & Loss Conditions
- **Win Condition**:
  - Triggered when the player successfully restores the beacon in `lantern_room` by completing the three-stage restoration sequence:
    1. `use lens_cloth` in `lantern_room` -> sets `lens_cleaned = true`, consumes `lens_cloth`.
    2. `use beacon_oil` in `lantern_room` -> sets `reservoir_fueled = true`, consumes `beacon_oil`.
    3. `use flint_striker` in `lantern_room` -> sets `beacon_restored = true`.
  - State changes on win:
    - `beacon_restored = true`
    - `game_won = true`
    - `game_over = true`
- **Game-Ending Post-Condition**:
  - When `game_over == true` (whether by victory or by health dropping to 0), the game is concluded.
  - Any subsequent command issued by the player (`move`, `take`, `drop`, `use`, `talk`, `trade`, `look`, `inventory`) must be rejected with reason code `GAME_ALREADY_OVER`.

---

## 4. Supported Action Specifications

The engine and rules support **strictly and exclusively** eight action types:
`move`, `take`, `drop`, `use`, `talk`, `trade`, `look`, `inventory`.

No additional action types exist.

---

### 4.1 `move`
- **Purpose**: Traverse an exit from the current room to an adjacent room.
- **Arguments**: `<direction>` (Required). Supported values: `north`, `south`, `east`, `west`, `up`, `down`.
- **Preconditions for Success**:
  1. `game_over == false`.
  2. The current room possesses an exit in the specified `<direction>`.
  3. If the exit is gated by a door (`door_id` present), that door must have `is_locked == false`.
- **State Changes on Success**:
  1. `player.current_room` is updated to the `target_room` of that exit.
- **Rejection Conditions & Reason Codes**:
  - If `game_over == true` -> `GAME_ALREADY_OVER`.
  - If no exit exists in the given direction from `current_room` -> `NO_EXIT_IN_DIRECTION`.
  - If the exit's door has `is_locked == true` -> `DOOR_LOCKED`.

---

### 4.2 `take`
- **Purpose**: Pick up an item from the current room floor and place it into player inventory.
- **Arguments**: `<item_id>` (Required).
- **Preconditions for Success**:
  1. `game_over == false`.
  2. The specified `<item_id>` exists in `rooms[current_room].items`.
  3. The item has `portable == true`.
  4. `len(player.inventory) < 5`.
- **State Changes on Success**:
  1. `<item_id>` is removed from `rooms[current_room].items`.
  2. `<item_id>` is appended to `player.inventory`.
- **Rejection Conditions & Reason Codes**:
  - If `game_over == true` -> `GAME_ALREADY_OVER`.
  - If `<item_id>` is not present in `rooms[current_room].items` -> `ITEM_NOT_IN_ROOM`.
  - If `<item_id>` has `portable == false`:
    - For `ancient_anchor`: Player takes 1 damage (`health = max(0, health - 1)`). If health reaches 0, `game_over = true`, `game_won = false`. Rejection code: `ITEM_NOT_PORTABLE_HAZARD`.
    - For any other non-portable item -> `ITEM_NOT_PORTABLE`.
  - If `len(player.inventory) >= 5` -> `INVENTORY_FULL`.

---

### 4.3 `drop`
- **Purpose**: Remove an item from player inventory and place it onto the current room floor.
- **Arguments**: `<item_id>` (Required).
- **Preconditions for Success**:
  1. `game_over == false`.
  2. `<item_id>` exists in `player.inventory`.
- **State Changes on Success**:
  1. `<item_id>` is removed from `player.inventory`.
  2. `<item_id>` is appended to `rooms[current_room].items`.
- **Rejection Conditions & Reason Codes**:
  - If `game_over == true` -> `GAME_ALREADY_OVER`.
  - If `<item_id>` is not present in `player.inventory` -> `ITEM_NOT_IN_INVENTORY`.

---

### 4.4 `use`
- **Purpose**: Apply an item from inventory to unlock a door, restore health, or advance the beacon puzzle.
- **Arguments**: `<item_id>` (Required), `[target_id]` (Optional context argument).
- **Preconditions & State Changes by Item**:

#### A. Key Items (`brass_key`, `iron_key`)
- **Item: `brass_key`**
  - **Success Condition**: Player holds `brass_key`, is in `cottage_porch` (or `keepers_cottage`), and `doors["cottage_door"].is_locked == true`. (If `target_id` is supplied, it must be `"cottage_door"`).
  - **State Changes**:
    - `doors["cottage_door"].is_locked = false`
    - `world_flags["cottage_door_unlocked"] = true`
    - `brass_key` is **retained** in inventory.
  - **Rejections**:
    - If `brass_key` not in inventory -> `ITEM_NOT_IN_INVENTORY`.
    - If door is already unlocked -> `DOOR_ALREADY_UNLOCKED`.
    - If player is not in a room adjacent to `cottage_door` -> `NO_APPLICABLE_LOCK_HERE`.
- **Item: `iron_key`**
  - **Success Condition**: Player holds `iron_key`, is in `lighthouse_courtyard` (or `tower_base`), and `doors["iron_door"].is_locked == true`. (If `target_id` is supplied, it must be `"iron_door"`).
  - **State Changes**:
    - `doors["iron_door"].is_locked = false`
    - `world_flags["iron_door_unlocked"] = true`
    - `iron_key` is **retained** in inventory.
  - **Rejections**:
    - If `iron_key` not in inventory -> `ITEM_NOT_IN_INVENTORY`.
    - If door is already unlocked -> `DOOR_ALREADY_UNLOCKED`.
    - If player is not in a room adjacent to `iron_door` -> `NO_APPLICABLE_LOCK_HERE`.

#### B. Healing Item (`medicinal_salve`)
- **Success Condition**: Player holds `medicinal_salve` in inventory.
- **State Changes**:
  - `player.health = min(10, player.health + 3)`
  - `medicinal_salve` is removed from `player.inventory` and added to `consumed_items`.
- **Rejections**:
  - If `medicinal_salve` not in inventory -> `ITEM_NOT_IN_INVENTORY`.
  - If `player.health == 10` -> `HEALTH_ALREADY_MAXIMUM`.

#### C. Beacon Puzzle Items (`lens_cloth`, `beacon_oil`, `flint_striker`)
- **Item: `lens_cloth`**
  - **Success Condition**: Player is in `"lantern_room"` and holds `lens_cloth`.
  - **State Changes**:
    - `world_flags["lens_cleaned"] = true`
    - `lens_cloth` is removed from `player.inventory` and added to `consumed_items`.
  - **Rejections**:
    - If not in `"lantern_room"` -> `USE_INVALID_LOCATION`.
    - If `world_flags["lens_cleaned"] == true` -> `LENS_ALREADY_CLEANED`.
    - If `lens_cloth` not in inventory -> `ITEM_NOT_IN_INVENTORY`.
- **Item: `beacon_oil`**
  - **Success Condition**: Player is in `"lantern_room"`, holds `beacon_oil`, and `world_flags["lens_cleaned"] == true`.
  - **State Changes**:
    - `world_flags["reservoir_fueled"] = true`
    - `beacon_oil` is removed from `player.inventory` and added to `consumed_items`.
  - **Rejections**:
    - If not in `"lantern_room"` -> `USE_INVALID_LOCATION`.
    - If `world_flags["lens_cleaned"] == false` -> `LENS_NOT_CLEANED_YET` (the reservoir hatch cannot be opened while encrusted with grime).
    - If `world_flags["reservoir_fueled"] == true` -> `RESERVOIR_ALREADY_FUELED`.
    - If `beacon_oil` not in inventory -> `ITEM_NOT_IN_INVENTORY`.
- **Item: `flint_striker`**
  - **Validation Order (Strict Precedence)**:
    1. **Inventory Possession**: First, check if `flint_striker` is in `player.inventory`. If NOT in inventory -> reject immediately with `ITEM_NOT_IN_INVENTORY`. (Zero damage, no environmental hazard applied; damage is never dealt if the player does not possess the item).
    2. **Location Check**: Next, check if player is in `"lantern_room"`. If NOT in `"lantern_room"` -> reject with `USE_INVALID_LOCATION` (no damage).
    3. **Beacon State Check**: If `world_flags["beacon_restored"] == true` -> reject with `BEACON_ALREADY_RESTORED` (no damage).
    4. **Fuel Verification & Premature-Ignition Hazard**: Check if `world_flags["reservoir_fueled"] == true`.
       - If `reservoir_fueled == false`: Because the player possesses and strikes the flint against the dry, empty metal cradle, sparks fly back into the player's bare hands, dealing `2` damage: `player.health = max(0, player.health - 2)`. If `player.health == 0`: `game_over = true`, `game_won = false`. Reject with reason code: `USE_FAILED_HAZARD`.
    5. **Success Condition**: All checks passed (`flint_striker` in inventory, player in `"lantern_room"`, `reservoir_fueled == true`, not already restored).
  - **State Changes on Success**:
    - `world_flags["beacon_restored"] = true`
    - `world_flags["game_won"] = true`
    - `world_flags["game_over"] = true`
    - `flint_striker` is retained in inventory.

#### D. Non-Usable Items
- If player attempts to use an item with no active `use` effect (e.g. `sea_amber`, `silver_locket`, `copper_chisel`, `driftwood_carving`, `weathered_journal`, `ancient_anchor`) -> `ITEM_CANNOT_BE_USED`.

---

### 4.5 `talk`
- **Purpose**: Speak with an NPC present in the current room.
- **Arguments**: `<npc_id>` (Required), `<message>` (Required).
  - Signature: `talk <npc_id> <message>`
- **Preconditions & Validation Order**:
  1. `game_over == false`. If already over -> `GAME_ALREADY_OVER`.
  2. Verify that `<npc_id>` is present in `player.current_room`. If not present -> `NPC_NOT_IN_ROOM`.
  3. Verify that `<message>` is provided and non-empty. If missing -> `MISSING_ARGUMENT`.
- **State Changes on Success**:
  1. The NPC processes the player's message and responds according to their personality, current world flags, and store inventory.
  2. No numeric or inventory state is altered.
- **Rejection Conditions & Reason Codes**:
  - If `game_over == true` -> `GAME_ALREADY_OVER`.
  - If `<npc_id>` is not present in `player.current_room` -> `NPC_NOT_IN_ROOM`.
  - If `<message>` is missing or empty -> `MISSING_ARGUMENT`.

---

### 4.6 `trade`
- **Purpose**: Buy an item from or sell an item to a shopkeeper NPC present in the current room.
- **Arguments**: `<npc_id>` (Required), `<item_id>` (Required), `<mode>` (Required: `buy` or `sell`).
  - Canonical Assessment Signature: `trade <npc_id> <item_id> <mode>`
  - Positional Alias: `trade <npc_id> <mode> <item_id>` is also supported for parser flexibility.
- **Preconditions & Validation Order**:
  1. **Game Active**: `game_over == false`. If game already ended -> `GAME_ALREADY_OVER`.
  2. **NPC Presence**: Verify that `<npc_id>` is present in `player.current_room`. If `<npc_id>` is not present in the current room -> `NPC_NOT_IN_ROOM`.
  3. **Merchant Role**: Verify that `<npc_id>` has trading capabilities (e.g. `barnaby_the_chandler`). If NPC cannot trade -> `NPC_CANNOT_TRADE`.
  4. **Mode Validity**: Verify `<mode>` is either `buy` or `sell`. If invalid -> `INVALID_TRADE_MODE`.
  5. **Mode-Specific Validation & Execution**:

#### A. Mode: `buy` (`trade <npc_id> <item_id> buy`)
- **Preconditions**:
  1. `<item_id>` must be present in `<npc_id>.stock`. If not -> `ITEM_NOT_IN_STOCK`.
  2. `player.coins >= items[<item_id>].price`. If not -> `INSUFFICIENT_COINS`.
  3. `len(player.inventory) < 5`. If player already has 5 items -> `INVENTORY_FULL`.
- **State Changes on Success**:
  1. `player.coins = player.coins - items[<item_id>].price`.
  2. `<item_id>` is removed from `<npc_id>.stock`.
  3. `<item_id>` is appended to `player.inventory`.

#### B. Mode: `sell` (`trade <npc_id> <item_id> sell`)
- **Preconditions**:
  1. `<item_id>` must be present in `player.inventory`. If not -> `ITEM_NOT_IN_INVENTORY`.
  2. `<item_id>` has `buyback_price > 0` and is accepted by the NPC's buyback policy. If not accepted -> `ITEM_NOT_PURCHASABLE_BY_SHOP`.
- **State Changes on Success**:
  1. `player.coins = player.coins + items[<item_id>].buyback_price`.
  2. `<item_id>` is removed from `player.inventory`.
  3. `<item_id>` is appended to `<npc_id>.stock`.

- **Rejection Conditions & Reason Codes Summary**:
  - If `game_over == true` -> `GAME_ALREADY_OVER`.
  - If `<npc_id>` not in room -> `NPC_NOT_IN_ROOM`.
  - If `<npc_id>` cannot trade -> `NPC_CANNOT_TRADE`.
  - If `<mode>` is neither `buy` nor `sell` -> `INVALID_TRADE_MODE`.
  - If buying and `<item_id>` not in stock -> `ITEM_NOT_IN_STOCK`.
  - If buying and `player.coins < items[<item_id>].price` -> `INSUFFICIENT_COINS`.
  - If buying and `len(player.inventory) >= 5` -> `INVENTORY_FULL`.
  - If selling and `<item_id>` not in inventory -> `ITEM_NOT_IN_INVENTORY`.
  - If selling and item has `buyback_price == 0` or is rejected by NPC -> `ITEM_NOT_PURCHASABLE_BY_SHOP`.

---

### 4.7 `look`
- **Purpose**: Inspect the current room or examine a specific target entity (item, NPC, door, fixture).
- **Arguments**: `[target_id]` (Optional).
- **Behavior**:
  - **When omitted (`look`)**:
    - Returns `current_room.name`, `current_room.description`, list of visible exits, list of items on the floor, and NPCs present.
  - **When provided (`look <target_id>`)**:
    - Target can be an item in `player.inventory`, an item on the room floor, an NPC in the room, or a door/feature of the room.
    - Returns the detailed description of that target.
- **Rejection Conditions & Reason Codes**:
  - If `game_over == true` -> `GAME_ALREADY_OVER`.
  - If `target_id` is supplied but is not present in inventory, current room, doors, or NPCs -> `TARGET_NOT_FOUND`.

---

### 4.8 `inventory`
- **Purpose**: View current inventory contents, capacity status, and coin balance.
- **Arguments**: None.
- **Behavior**:
  - Returns:
    - List of items currently in `player.inventory` with their names.
    - Current item count vs. maximum capacity (`X / 5`).
    - Current coin balance (`player.coins`).
    - Current health status (`player.health / 10`).
- **Rejection Conditions & Reason Codes**:
  - If `game_over == true` -> `GAME_ALREADY_OVER`.

---

## 5. World Specification Reference Tables

### 5.1 Rooms Table (Exactly 8 Rooms)

| Room ID | Room Name | Exits | Initial Floor Items | Locked Doors |
| :--- | :--- | :--- | :--- | :--- |
| `rocky_cove` | Rocky Cove | `north` -> `bluff_path` | `brass_key`, `sea_amber`, `ancient_anchor` | None |
| `bluff_path` | Winding Bluff Path | `south` -> `rocky_cove`, `north` -> `lighthouse_courtyard`, `west` -> `cottage_porch` | `driftwood_carving` | None |
| `cottage_porch` | Cottage Porch | `east` -> `bluff_path`, `west` -> `keepers_cottage` (via `cottage_door`) | `copper_chisel` | `cottage_door` |
| `keepers_cottage` | Keeper's Cottage | `east` -> `cottage_porch` (via `cottage_door`) | `iron_key`, `silver_locket`, `lens_cloth` | `cottage_door` |
| `lighthouse_courtyard` | Lighthouse Courtyard | `south` -> `bluff_path`, `east` -> `tackle_shop`, `north` -> `tower_base` (via `iron_door`) | `weathered_journal` | `iron_door` |
| `tackle_shop` | Stormwatch Chandlery | `west` -> `lighthouse_courtyard` | None (Shopkeeper Present) | None |
| `tower_base` | Tower Base | `south` -> `lighthouse_courtyard` (via `iron_door`), `up` -> `lantern_room` | None | `iron_door` |
| `lantern_room` | Lantern Room | `down` -> `tower_base` | None (Beacon apparatus) | None |

---

### 5.2 Items Table (Exactly 12 Unique Items)

| Item ID | Item Name | Portable | Initial Location | Price | Buyback | Consumable | Primary Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `brass_key` | Tarnished Brass Key | `true` | `rocky_cove` | - | 0 | `false` | Unlocks `cottage_door` |
| `sea_amber` | Rough Sea Amber | `true` | `rocky_cove` | - | 4 | `false` | Valued trade commodity |
| `ancient_anchor` | Ancient Barnacled Anchor | `false` | `rocky_cove` | - | 0 | `false` | Scenery / physical hazard (1 dmg if attempted) |
| `driftwood_carving` | Driftwood Gull Carving | `true` | `bluff_path` | - | 2 | `false` | Trade commodity |
| `copper_chisel` | Weathered Copper Chisel | `true` | `cottage_porch` | - | 2 | `false` | Trade commodity |
| `iron_key` | Heavy Iron Key | `true` | `keepers_cottage` | - | 0 | `false` | Unlocks `iron_door` |
| `silver_locket` | Engraved Silver Locket | `true` | `keepers_cottage` | - | 5 | `false` | High-value trade heirloom |
| `lens_cloth` | Soft Lens Cloth | `true` | `keepers_cottage` | - | 1 | `true` | Cleans Fresnel lens in `lantern_room` |
| `weathered_journal` | Weathered Keeper's Journal | `true` | `lighthouse_courtyard` | - | 1 | `false` | Lore & beacon puzzle instructions |
| `beacon_oil` | Purified Beacon Oil | `true` | `shop_stock` | 7 | 3 | `true` | Fuels burner reservoir in `lantern_room` |
| `flint_striker` | Steel Flint Striker | `true` | `shop_stock` | 4 | 2 | `false` | Ignites beacon burner in `lantern_room` |
| `medicinal_salve` | Jar of Medicinal Salve | `true` | `shop_stock` | 3 | 1 | `true` | Restores 3 health points when used |

---

### 5.3 Locked Doors Table (Exactly 2 Doors)

| Door ID | Door Name | Connects Rooms | Required Key | Initially Locked |
| :--- | :--- | :--- | :--- | :--- |
| `cottage_door` | Weathered Oak Cottage Door | `cottage_porch` (west) <-> `keepers_cottage` (east) | `brass_key` | `true` |
| `iron_door` | Reinforced Lighthouse Iron Door | `lighthouse_courtyard` (north) <-> `tower_base` (south) | `iron_key` | `true` |

---

### 5.4 Shopkeeper Table (Exactly 1 NPC)

| NPC ID | Name | Room | Initial Stock | Starting Coins | Buyback Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `barnaby_the_chandler` | Barnaby the Chandler | `tackle_shop` | `beacon_oil`, `flint_striker`, `medicinal_salve` | Infinite | Buys commodities and tools; refuses keys (`brass_key`, `iron_key`) and non-portable items. |

---

## 6. Economic Balance & Solvability Analysis

### 6.1 Cost of Essential Items
To achieve the win condition, the player must acquire:
1. `beacon_oil`: Price = **7 coins**
2. `flint_striker`: Price = **4 coins**
- **Total Required Outlay**: **11 coins**

### 6.2 Available Financial Resources
- **Starting Coins**: **5 coins**
- **Freely Obtainable Valuables along the Path**:
  - `sea_amber` (in `rocky_cove`): Buyback = **4 coins**
  - `silver_locket` (in `keepers_cottage`): Buyback = **5 coins**
  - `driftwood_carving` (in `bluff_path`): Buyback = **2 coins**
  - `copper_chisel` (in `cottage_porch`): Buyback = **2 coins**
  - `weathered_journal` (in `lighthouse_courtyard`): Buyback = **1 coin**

### 6.3 Standard Walkthrough Budget
1. Start with 5 coins.
2. Collect and sell `sea_amber` (+4) -> 9 coins.
3. Collect and sell `silver_locket` (+5) -> 14 coins.
4. Purchase `beacon_oil` (-7) -> 7 coins remaining.
5. Purchase `flint_striker` (-4) -> 3 coins remaining.
- The balance never drops below zero, and essential items are fully affordable without requiring any optional grinding.

---

## 7. Complete Reason Code Dictionary

All state rejections must return one of the standardized reason codes below:

| Reason Code | Trigger Description |
| :--- | :--- |
| `GAME_ALREADY_OVER` | Command issued after `game_over == true` (win or loss). |
| `NO_EXIT_IN_DIRECTION` | No pathway exists in the specified direction. |
| `DOOR_LOCKED` | Exit is barred by a locked door (`is_locked == true`). |
| `ITEM_NOT_IN_ROOM` | Requested item is not on the floor of the player's current room. |
| `ITEM_NOT_PORTABLE` | Requested item has `portable == false` and cannot be taken. |
| `ITEM_NOT_PORTABLE_HAZARD` | Attempted to take `ancient_anchor`; causes 1 damage from barnacles. |
| `INVENTORY_FULL` | Cannot take or buy item because player inventory already has 5 items. |
| `ITEM_NOT_IN_INVENTORY` | Requested item is not in player inventory. |
| `DOOR_ALREADY_UNLOCKED` | Door target of `use <key>` is already unlocked. |
| `NO_APPLICABLE_LOCK_HERE` | Player attempted to use a key in a room without the matching door. |
| `ITEM_CANNOT_BE_USED` | Item has no programmatic `use` effect. |
| `USE_INVALID_LOCATION` | Item used in a room where its effect cannot be triggered. |
| `LENS_NOT_CLEANED_YET` | Cannot fuel beacon before cleaning grime from the lens/assembly. |
| `LENS_ALREADY_CLEANED` | Lens has already been polished clean. |
| `RESERVOIR_ALREADY_FUELED`| Reservoir already contains beacon oil. |
| `BEACON_ALREADY_RESTORED` | Beacon is already burning brightly. |
| `USE_FAILED_HAZARD` | Striking flint without oil causes sparks to burn fingers (2 dmg). |
| `HEALTH_ALREADY_MAXIMUM` | Cannot use healing item when player health is already at max (10). |
| `NPC_NOT_IN_ROOM` | Targeted NPC is not present in player's current room. |
| `NPC_CANNOT_TRADE` | Targeted NPC is present but does not have trading capabilities. |
| `INVALID_TRADE_MODE` | Trade mode must be specified as 'buy' or 'sell'. |
| `MISSING_ARGUMENT` | A required argument (such as dialogue message or mode) was omitted. |
| `NO_SHOPKEEPER_PRESENT` | Cannot trade in a room where no shopkeeper is present. |
| `ITEM_NOT_IN_STOCK` | Requested item is not in the shopkeeper's active stock. |
| `INSUFFICIENT_COINS` | Player cannot afford the listed price of the item. |
| `ITEM_NOT_PURCHASABLE_BY_SHOP`| Shopkeeper does not accept this item (keys, non-valuables). |
| `TARGET_NOT_FOUND` | `look <target_id>` target does not exist in scope. |
