"""Real database round trips and outfit rules. Run with python -m unittest discover -s tests -v."""
from io import BytesIO
from pathlib import Path
import random
import tempfile
import unittest

from outfit_customizer.models import OutfitDraft
from outfit_customizer.storage import WardrobeStore


class WardrobeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "wardrobe.db"
        self.store = WardrobeStore(self.path)
        self.catalog = self.store.catalog()

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def test_starter_catalog_is_seeded_once(self):
        self.assertEqual([len(items) for items in self.catalog.values()], [6, 6, 6, 6])
        self.store.close()
        self.store = WardrobeStore(self.path)
        self.assertEqual(sum(map(len, self.store.catalog().values())), 24)

    def test_saved_outfit_survives_database_restart(self):
        draft = self.store.load_draft()
        draft.randomize(self.catalog, random.Random(42))
        outfit_id = self.store.save_outfit("Friday / café's favorite", draft.items)
        self.store.close()
        self.store = WardrobeStore(self.path)
        saved = self.store.saved_outfits()[0]
        self.assertEqual(saved["id"], outfit_id)
        self.assertEqual(saved["items"], draft.items)
        self.assertEqual(saved["name"], "Friday / café's favorite")

    def test_locks_survive_randomization_and_restart(self):
        draft = self.store.load_draft()
        before = dict(draft.items)
        draft.toggle_lock("shirts")
        draft.randomize(self.catalog, random.Random(1))
        self.assertEqual(draft.items["shirts"], before["shirts"])
        for category in ("hats", "pants", "shoes"):
            self.assertNotEqual(draft.items[category], before[category])
        self.store.save_draft(draft)
        self.store.close()
        self.store = WardrobeStore(self.path)
        restored = self.store.load_draft()
        self.assertEqual(restored.items, draft.items)
        self.assertEqual(restored.locked, {"shirts"})

    def test_all_locked_outfit_is_unchanged(self):
        draft = self.store.load_draft()
        before = dict(draft.items)
        draft.locked = set(before)
        draft.randomize(self.catalog)
        self.assertEqual(draft.items, before)

    def test_one_item_and_empty_category_randomization(self):
        piece = self.catalog["hats"][0]
        draft = OutfitDraft()
        draft.randomize({"hats": [piece], "empty": []})
        self.assertEqual(draft.items, {"hats": piece.id})

    def test_reset_clears_locks(self):
        draft = self.store.load_draft()
        draft.toggle_lock("hats")
        draft.randomize(self.catalog)
        draft.reset(self.catalog)
        self.assertEqual(draft.locked, set())
        self.assertEqual(draft.items, {key: pieces[0].id for key, pieces in self.catalog.items()})

    def test_new_garment_and_photo_are_persistent(self):
        from PIL import Image
        photo = BytesIO()
        Image.new("RGB", (10, 10), "red").save(photo, "PNG")
        garment = self.store.add_garment("My own tee", "shirts", "#C84444", photo.getvalue())
        draft = self.store.load_draft()
        draft.choose(garment)
        self.store.save_outfit("Personal style", draft.items)
        self.store.close()
        self.store = WardrobeStore(self.path)
        restored = next(item for item in self.store.catalog()["shirts"] if item.id == garment.id)
        self.assertEqual(restored, garment)
        self.assertEqual(self.store.saved_outfits()[0]["items"]["shirts"], garment.id)

    def test_duplicate_names_and_invalid_inputs_are_rejected(self):
        draft = self.store.load_draft()
        self.store.save_outfit("Everyday", draft.items)
        for name, items in [("EVERYDAY", draft.items), ("   ", draft.items), ("X" * 81, draft.items), ("Empty", {}), ("Bad", {"hats": "missing"}), ("Wrong category", {"hats": self.catalog["shirts"][0].id})]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.store.save_outfit(name, items)
        self.assertEqual(len(self.store.saved_outfits()), 1)
        self.assertEqual(self.store.connection.execute("SELECT COUNT(*) FROM outfit_items").fetchone()[0], 4)
        for category, color in [("missing", "#FFFFFF"), ("shirts", "red"), ("shirts", "#123")]:
            with self.assertRaises(ValueError):
                self.store.add_garment("Test", category, color)

    def test_delete_only_removes_outfit(self):
        outfit_id = self.store.save_outfit("Delete me", self.store.load_draft().items)
        self.store.delete_outfit(outfit_id)
        self.assertEqual(self.store.saved_outfits(), [])
        self.assertEqual(self.store.connection.execute("SELECT COUNT(*) FROM outfit_items").fetchone()[0], 0)
        self.assertEqual(sum(map(len, self.store.catalog().values())), 24)

    def test_malformed_draft_recovers_without_losing_catalog(self):
        for value in ("{bad-json", "null", "[]", '{"items": [], "locked": []}', '{"items": {"hats": "missing"}, "locked": [{}]}'):
            with self.subTest(value=value):
                with self.store.connection:
                    self.store.connection.execute("INSERT OR REPLACE INTO settings VALUES ('draft', ?)", (value,))
                draft = self.store.load_draft()
                self.assertEqual(len(draft.items), 4)
                self.assertEqual(draft.locked, set())

    def test_new_category_needs_no_schema_changes(self):
        with self.store.connection:
            self.store.connection.execute("INSERT INTO categories VALUES ('bags', 'Bags', 4)")
        bag = self.store.add_garment("Everyday bag", "bags", "#537252")
        draft = self.store.load_draft()
        self.assertEqual(draft.items["bags"], bag.id)
        self.store.save_outfit("With a bag", draft.items)
        self.assertEqual(self.store.saved_outfits()[0]["items"]["bags"], bag.id)

    def test_all_artwork_and_png_export(self):
        from PIL import Image
        from outfit_customizer.artwork import garment_art, normalized_photo, outfit_art
        for pieces in self.catalog.values():
            for piece in pieces:
                self.assertEqual(garment_art(piece).size, (520, 520))
        image = outfit_art([pieces[0] for pieces in self.catalog.values()], (1000, 1400))
        output = Path(self.temp.name) / "look.png"
        image.save(output)
        with Image.open(output) as reopened:
            self.assertEqual(reopened.size, (1000, 1400))
        photo = normalized_photo(output)
        with Image.open(BytesIO(photo)) as reopened:
            self.assertLessEqual(max(reopened.size), 1024)


if __name__ == "__main__":
    unittest.main()
