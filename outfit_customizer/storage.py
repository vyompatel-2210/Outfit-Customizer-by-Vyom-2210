"""SQLite persistence: catalog, saved outfits, and the current draft live in one file."""
from datetime import date, datetime, time, timezone
from pathlib import Path
import json
import re
import sqlite3
import uuid

from .catalog import CATEGORIES, CLIMATES, DRESS_CODES, STARTER_ITEMS, STYLES
from .models import Garment, OutfitDraft


class WardrobeStore:
    def __init__(self, database: Path | str):
        database = Path(database)
        database.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(database)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS categories (
                id TEXT PRIMARY KEY, label TEXT NOT NULL, position INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS garments (
                id TEXT PRIMARY KEY,
                category TEXT NOT NULL REFERENCES categories(id),
                name TEXT NOT NULL, color TEXT NOT NULL, style TEXT NOT NULL,
                image BLOB, position INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS garments_category ON garments(category);
            CREATE TABLE IF NOT EXISTS outfits (
                id TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS outfit_items (
                outfit_id TEXT NOT NULL REFERENCES outfits(id) ON DELETE CASCADE,
                category TEXT NOT NULL REFERENCES categories(id),
                garment_id TEXT NOT NULL REFERENCES garments(id),
                PRIMARY KEY(outfit_id, category)
            );
            CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS garment_details (
                garment_id TEXT PRIMARY KEY REFERENCES garments(id) ON DELETE CASCADE,
                source_image BLOB, dress_code TEXT NOT NULL, climate TEXT NOT NULL,
                pattern TEXT NOT NULL, accent TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS plans (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, day TEXT NOT NULL,
                at_time TEXT NOT NULL, occasion TEXT NOT NULL, description TEXT NOT NULL,
                notes TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS plan_items (
                plan_id TEXT NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
                category TEXT NOT NULL REFERENCES categories(id),
                garment_id TEXT NOT NULL REFERENCES garments(id),
                PRIMARY KEY(plan_id, category)
            );
        """)
        with self.connection:
            for position, (category, label) in enumerate(CATEGORIES):
                self.connection.execute(
                    "INSERT OR IGNORE INTO categories VALUES (?, ?, ?)", (category, label, position)
                )
            for position, (category, name, color, style) in enumerate(STARTER_ITEMS):
                self.connection.execute(
                    "INSERT OR IGNORE INTO garments VALUES (?, ?, ?, ?, ?, NULL, ?)",
                    (f"starter-{position:02}", category, name, color, style, position),
                )

    def close(self):
        self.connection.close()

    def categories(self):
        return [(row["id"], row["label"]) for row in self.connection.execute(
            "SELECT id, label FROM categories ORDER BY position, id"
        )]

    def catalog(self):
        catalog = {category: [] for category, _ in self.categories()}
        for row in self.connection.execute("""SELECT garments.*, source_image,
            COALESCE(dress_code, 'auto') AS dress_code, COALESCE(climate, 'any') AS climate,
            COALESCE(pattern, 'solid') AS pattern, COALESCE(accent, '') AS accent
            FROM garments LEFT JOIN garment_details ON garments.id = garment_details.garment_id
            ORDER BY position, garments.id"""):
            catalog[row["category"]].append(Garment(
                row["id"], row["category"], row["name"], row["color"], row["style"], row["image"],
                row["source_image"], row["dress_code"], row["climate"], row["pattern"], row["accent"]
            ))
        return catalog

    @staticmethod
    def _name(name):
        name = name.strip()
        if not name:
            raise ValueError("Please enter a name.")
        if len(name) > 80:
            raise ValueError("Please use a name with 80 characters or fewer.")
        return name

    def add_garment(self, name, category, color, image=None, *, style=None, source_image=None,
                    dress_code="auto", climate="any", pattern="solid", accent=""):
        name = self._name(name)
        if category not in dict(self.categories()):
            raise ValueError("Choose a valid clothing category.")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            raise ValueError("Choose a color in #RRGGBB format, such as #408CA8.")
        if image is not None and (not isinstance(image, bytes) or len(image) > 8 * 1024 * 1024):
            raise ValueError("The clothing photo must be smaller than 8 MB.")
        if source_image is not None and (not isinstance(source_image, bytes) or len(source_image) > 8 * 1024 * 1024):
            raise ValueError("The original photo must be smaller than 8 MB.")
        if dress_code not in DRESS_CODES or climate not in CLIMATES:
            raise ValueError("Please choose a valid dress code and weather tag.")
        if pattern not in {"solid", "stripes", "checks"}:
            raise ValueError("Choose a supported clothing pattern.")
        if accent and not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
            raise ValueError("Choose an accent color in #RRGGBB format.")
        styles = {"hats": "cap", "shirts": "tee", "pants": "trousers", "shoes": "sneakers"}
        style = style or styles.get(category, "generic")
        if category in STYLES and style not in dict(STYLES[category]):
            raise ValueError("Choose a clothing shape that matches this category.")
        item = Garment(uuid.uuid4().hex, category, name, color, style, image,
                       source_image, dress_code, climate, pattern, accent)
        with self.connection:
            self.connection.execute(
                "INSERT INTO garments VALUES (?, ?, ?, ?, ?, ?, (SELECT COALESCE(MAX(position), 0) + 1 FROM garments))",
                (item.id, item.category, item.name, item.color, item.style, item.image),
            )
            self.connection.execute("INSERT INTO garment_details VALUES (?, ?, ?, ?, ?, ?)", (
                item.id, source_image, dress_code, climate, pattern, accent
            ))
        return item

    def _validate_items(self, items):
        if not items:
            raise ValueError("Choose some clothing before saving an outfit.")
        actual = {item.id: category for category, garments in self.catalog().items() for item in garments}
        for category, garment_id in items.items():
            if actual.get(garment_id) != category:
                raise ValueError("One of the selected pieces is no longer in your closet.")

    def save_outfit(self, name, items):
        name = self._name(name)
        self._validate_items(items)
        outfit_id = uuid.uuid4().hex
        try:
            with self.connection:
                self.connection.execute("INSERT INTO outfits VALUES (?, ?, ?)", (
                    outfit_id, name, datetime.now(timezone.utc).isoformat()
                ))
                self.connection.executemany("INSERT INTO outfit_items VALUES (?, ?, ?)", (
                    (outfit_id, category, garment_id) for category, garment_id in items.items()
                ))
        except sqlite3.IntegrityError as error:
            if self.connection.execute("SELECT 1 FROM outfits WHERE name = ? COLLATE NOCASE", (name,)).fetchone():
                raise ValueError("An outfit with that name already exists. Please choose a different name.") from error
            raise
        return outfit_id

    def saved_outfits(self):
        outfits = []
        for row in self.connection.execute("SELECT * FROM outfits ORDER BY created_at DESC, id"):
            items = dict(self.connection.execute(
                "SELECT category, garment_id FROM outfit_items WHERE outfit_id = ?", (row["id"],)
            ))
            outfits.append({"id": row["id"], "name": row["name"], "created_at": row["created_at"], "items": items})
        return outfits

    def delete_outfit(self, outfit_id):
        with self.connection:
            self.connection.execute("DELETE FROM outfits WHERE id = ?", (outfit_id,))

    def save_draft(self, draft):
        self._validate_items(draft.items)
        value = json.dumps({"items": draft.items, "locked": sorted(draft.locked & draft.items.keys()),
                            "omitted": sorted(draft.omitted)})
        with self.connection:
            self.connection.execute("INSERT OR REPLACE INTO settings VALUES ('draft', ?)", (value,))

    def load_draft(self):
        catalog = self.catalog()
        draft = OutfitDraft()
        draft.reset(catalog)
        row = self.connection.execute("SELECT value FROM settings WHERE key = 'draft'").fetchone()
        if row:
            try:
                value = json.loads(row["value"])
                if not isinstance(value, dict) or not isinstance(value.get("items"), dict):
                    return draft
                for category, garment_id in value["items"].items():
                    if category in catalog and any(item.id == garment_id for item in catalog[category]):
                        draft.items[category] = garment_id
                locks = value.get("locked", [])
                if isinstance(locks, list):
                    draft.locked = {category for category in locks if isinstance(category, str) and category in draft.items}
                omitted = value.get("omitted", [])
                if isinstance(omitted, list):
                    for category in omitted:
                        if isinstance(category, str) and category in catalog and category not in value["items"]:
                            draft.omit(category)
            except (json.JSONDecodeError, TypeError):
                pass
        return draft

    def save_plan(self, name, day, at_time, occasion, description, items, notes=""):
        name = self._name(name)
        self._validate_items(items)
        try:
            day = date.fromisoformat(day).isoformat()
            at_time = time.fromisoformat(at_time).strftime("%H:%M")
        except (ValueError, TypeError) as error:
            raise ValueError("Enter a date as YYYY-MM-DD and a time as HH:MM.") from error
        plan_id = uuid.uuid4().hex
        with self.connection:
            self.connection.execute("INSERT INTO plans VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                plan_id, name, day, at_time, occasion, description, notes,
                datetime.now(timezone.utc).isoformat()
            ))
            self.connection.executemany("INSERT INTO plan_items VALUES (?, ?, ?)", (
                (plan_id, category, garment_id) for category, garment_id in items.items()
            ))
        return plan_id

    def planned_outfits(self):
        plans = []
        for row in self.connection.execute("SELECT * FROM plans ORDER BY day, at_time, created_at"):
            plan = dict(row)
            plan["items"] = dict(self.connection.execute(
                "SELECT category, garment_id FROM plan_items WHERE plan_id = ?", (row["id"],)
            ))
            plans.append(plan)
        return plans

    def delete_plan(self, plan_id):
        with self.connection:
            self.connection.execute("DELETE FROM plans WHERE id = ?", (plan_id,))
