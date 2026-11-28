"""Outfit selection rules, independent of the interface and database."""
from dataclasses import dataclass, field
from typing import Mapping, Sequence
import random


@dataclass(frozen=True)
class Garment:
    id: str
    category: str
    name: str
    color: str
    style: str
    image: bytes | None = None
    source_image: bytes | None = None
    dress_code: str = "auto"
    climate: str = "any"
    pattern: str = "solid"
    accent: str = ""


@dataclass
class OutfitDraft:
    items: dict[str, str] = field(default_factory=dict)
    locked: set[str] = field(default_factory=set)
    omitted: set[str] = field(default_factory=set)

    def choose(self, garment: Garment):
        """An explicit choice replaces a piece even when its randomizer is locked."""
        self.items[garment.category] = garment.id
        self.omitted.discard(garment.category)

    def omit(self, category: str):
        self.items.pop(category, None)
        self.locked.discard(category)
        self.omitted.add(category)

    def toggle_lock(self, category: str):
        if category not in self.items:
            raise ValueError("Choose a piece before locking this category.")
        if category in self.locked:
            self.locked.remove(category)
        else:
            self.locked.add(category)

    def randomize(self, catalog: Mapping[str, Sequence[Garment]], rng=None):
        """Keep locked pieces; prefer a different piece for every other category."""
        rng = rng or random
        for category, garments in catalog.items():
            if category in self.locked or category in self.omitted or not garments:
                continue
            alternatives = [item for item in garments if item.id != self.items.get(category)]
            self.items[category] = rng.choice(alternatives or list(garments)).id

    def reset(self, catalog: Mapping[str, Sequence[Garment]]):
        self.items = {category: items[0].id for category, items in catalog.items() if items}
        self.locked.clear()
        self.omitted.clear()
