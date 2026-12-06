"""Backpack entity - player's item storage"""

from typing import Dict, List, Optional, Tuple
from domain.entities.item import Item, ItemType, make_treasure


class Backpack:
    """
    Stores all items the player is carrying.

    Storage rules (from the game spec):
    - Up to MAX_STACK items per type (food, elixirs, scrolls, weapons).
    - Treasure is special: it always occupies exactly ONE slot,
      and its value accumulates there instead of adding new items.
    - Adding an item when the slot is full returns False (pick-up fails).

    Attributes:
        slots:           Dict mapping ItemType to a list of Item objects.
        equipped_weapon: The weapon currently in the player's hand, or None.
    """

    MAX_STACK = 9  # max items per type (except treasure, which is 1 slot)

    def __init__(self) -> None:
        # One list per item type, all start empty
        self.slots: Dict[ItemType, List[Item]] = {
            item_type: [] for item_type in ItemType
        }
        self.equipped_weapon: Optional[Item] = None

    # ------------------------------------------------------------------ #
    #  Adding items                                                        #
    # ------------------------------------------------------------------ #

    def add_item(self, item: Item) -> bool:
        """
        Try to add an item to the backpack.

        Treasure stacks into a single slot (value accumulates).
        All other types stack up to MAX_STACK items.

        Returns:
            True  if the item was added successfully.
            False if the slot is full and the pick-up fails.
        """
        if item.item_type == ItemType.TREASURE:
            return self._add_treasure(item)
        return self._add_regular(item)

    def _add_treasure(self, item: Item) -> bool:
        """Merge treasure value into the single treasure slot."""
        slot = self.slots[ItemType.TREASURE]
        if not slot:
            # First piece of treasure — create the accumulator item
            slot.append(make_treasure(name="Treasure", value=item.value))
        else:
            # Accumulate into the existing slot
            slot[0].value += item.value
        return True

    def _add_regular(self, item: Item) -> bool:
        """Add a non-treasure item if there is room."""
        slot = self.slots[item.item_type]
        if len(slot) >= self.MAX_STACK:
            return False  # slot full
        slot.append(item)
        return True

    # ------------------------------------------------------------------ #
    #  Querying contents                                                   #
    # ------------------------------------------------------------------ #

    def get_items(self, item_type: ItemType) -> List[Item]:
        """Return the list of items of the given type (read-only view)."""
        return self.slots[item_type]

    def get_all_items(self) -> Dict[ItemType, List[Item]]:
        """Return the full slots dict."""
        return self.slots

    def count(self, item_type: ItemType) -> int:
        """Return how many items of the given type are stored."""
        return len(self.slots[item_type])

    def get_treasure_value(self) -> int:
        """Return total accumulated treasure value (0 if none collected)."""
        slot = self.slots[ItemType.TREASURE]
        return slot[0].value if slot else 0

    def is_full(self, item_type: ItemType) -> bool:
        """Check whether the slot for a given type is full."""
        if item_type == ItemType.TREASURE:
            return False  # treasure slot never refuses an item
        return len(self.slots[item_type]) >= self.MAX_STACK

    # ------------------------------------------------------------------ #
    #  Using / consuming items                                             #
    # ------------------------------------------------------------------ #

    def use_food(self, slot_index: int) -> Optional[Item]:
        """
        Remove and return a food item by its slot index (0-based).

        The caller (game logic) is responsible for applying the effect.
        Returns None if the index is invalid.
        """
        return self._pop_item(ItemType.FOOD, slot_index)

    def use_elixir(self, slot_index: int) -> Optional[Item]:
        """
        Remove and return an elixir by slot index.

        Returns None if the index is invalid.
        """
        return self._pop_item(ItemType.ELIXIR, slot_index)

    def use_scroll(self, slot_index: int) -> Optional[Item]:
        """
        Remove and return a scroll by slot index.

        Returns None if the index is invalid.
        """
        return self._pop_item(ItemType.SCROLL, slot_index)

    def _pop_item(self, item_type: ItemType, slot_index: int) -> Optional[Item]:
        """Remove and return item at slot_index, or None if out of range."""
        slot = self.slots[item_type]
        if 0 <= slot_index < len(slot):
            return slot.pop(slot_index)
        return None

    # ------------------------------------------------------------------ #
    #  Weapon management                                                   #
    # ------------------------------------------------------------------ #

    def equip_weapon(self, slot_index: int) -> Tuple[Optional[Item], Optional[Item]]:
        """
        Equip a weapon from the backpack (slot 1-9, i.e. index 0-8).

        The previously equipped weapon is returned to the weapon slot
        in the backpack (it is NOT dropped — dropping happens only on
        unequip via unequip_weapon()).

        Args:
            slot_index: 0-based index into the weapon list.

        Returns:
            (newly_equipped, previously_equipped)
            newly_equipped    — the weapon now in hand (or None on bad index).
            previously_equipped — the weapon that was in hand before (or None).
        """
        weapon_slot = self.slots[ItemType.WEAPON]
        if not (0 <= slot_index < len(weapon_slot)):
            return None, self.equipped_weapon  # bad index, nothing changes

        new_weapon = weapon_slot.pop(slot_index)
        old_weapon = self.equipped_weapon

        self.equipped_weapon = new_weapon

        # Return the old weapon to the backpack if there is room
        if old_weapon is not None and len(weapon_slot) < self.MAX_STACK:
            weapon_slot.append(old_weapon)

        return new_weapon, old_weapon

    def unequip_weapon(self) -> Optional[Item]:
        """
        Unequip the current weapon (slot 0 — "empty hands").

        Per the spec, unequipping drops the weapon onto the map.
        This method just removes it from the equipped slot and returns
        it so the caller can place it on the map.

        Returns:
            The unequipped weapon, or None if bare-handed already.
        """
        dropped = self.equipped_weapon
        self.equipped_weapon = None
        return dropped

    def get_equipped_weapon(self) -> Optional[Item]:
        """Return the currently equipped weapon (None if unarmed)."""
        return self.equipped_weapon

    # ------------------------------------------------------------------ #
    #  Debug / display                                                     #
    # ------------------------------------------------------------------ #

    def __repr__(self) -> str:
        lines = ["Backpack:"]
        for item_type, items in self.slots.items():
            if items:
                names = ", ".join(i.name for i in items)
                lines.append(f"  {item_type.value}: [{names}]")
        if self.equipped_weapon:
            lines.append(f"  equipped: {self.equipped_weapon.name}")
        return "\n".join(lines)