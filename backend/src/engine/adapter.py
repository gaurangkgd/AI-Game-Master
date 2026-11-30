"""Simple deterministic command-to-action adapter for Phase 2."""

from typing import List
from src.models.actions import Action


def parse_single_command(cmd_str: str) -> Action:
    tokens = cmd_str.strip().split()
    if not tokens:
        return Action(action="")

    verb = tokens[0].lower()

    if verb == "move":
        direction = tokens[1] if len(tokens) > 1 else None
        return Action(action="move", direction=direction)

    if verb == "take":
        item_id = tokens[1] if len(tokens) > 1 else None
        return Action(action="take", item_id=item_id)

    if verb == "drop":
        item_id = tokens[1] if len(tokens) > 1 else None
        return Action(action="drop", item_id=item_id)

    if verb == "use":
        item_id = tokens[1] if len(tokens) > 1 else None
        target_id = None
        if len(tokens) > 2:
            # handle 'use item on target' or 'use item target'
            if tokens[2].lower() == "on" and len(tokens) > 3:
                target_id = tokens[3]
            else:
                target_id = tokens[2]
        return Action(action="use", item_id=item_id, target_id=target_id)

    if verb == "talk":
        npc_id = tokens[1] if len(tokens) > 1 else None
        message = " ".join(tokens[2:]) if len(tokens) > 2 else ""
        return Action(action="talk", npc_id=npc_id, message=message)

    if verb == "trade":
        npc_id = tokens[1] if len(tokens) > 1 else None
        arg2 = tokens[2] if len(tokens) > 2 else None
        arg3 = tokens[3] if len(tokens) > 3 else None

        # Support both: trade <npc> <item> <mode> AND trade <npc> <mode> <item>
        if arg2 in ("buy", "sell"):
            mode, item_id = arg2, arg3
        else:
            item_id, mode = arg2, arg3

        return Action(action="trade", npc_id=npc_id, item_id=item_id, mode=mode)

    if verb == "look":
        target_id = tokens[1] if len(tokens) > 1 else None
        if target_id and target_id.lower() == "at" and len(tokens) > 2:
            target_id = tokens[2]
        return Action(action="look", target_id=target_id)

    if verb == "inventory":
        return Action(action="inventory")

    # Unrecognized verb
    return Action(action=verb)


def parse_commands(command_text: str) -> List[Action]:
    """Parses newline or semicolon separated commands into Action objects."""
    actions = []
    lines = command_text.replace(";", "\n").splitlines()
    for line in lines:
        cleaned = line.strip()
        if cleaned and not cleaned.startswith("#"):
            actions.append(parse_single_command(cleaned))
    return actions
