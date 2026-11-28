"""Imports, recommendation behavior, planned outfits, and version 1 compatibility."""
from datetime import date, time
from io import BytesIO
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

from outfit_customizer.artwork import garment_art
from outfit_customizer.catalog import STYLES
from outfit_customizer.models import Garment
from outfit_customizer.photo_style import photo_palette
from outfit_customizer.planner import color_family, parse_request, suggest_outfits
from outfit_customizer.storage import WardrobeStore


def photo_bytes(background="white", fabric="#CC3333", transparent=False):
    image = Image.new("RGBA", (150, 170), (0, 0, 0, 0) if transparent else background)
    ImageDraw.Draw(image).rectangle((38, 25, 113, 145), fill=fabric)
    buffer = BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


class PhotoTests(unittest.TestCase):
    def test_plain_background_is_excluded(self):
        main, accent = photo_palette(photo_bytes())
        self.assertEqual(main, "#CC3333")
        self.assertNotEqual(main, accent)

    def test_white_clothing_on_dark_background(self):
        self.assertEqual(photo_palette(photo_bytes("#252525", "#EFEFEF"))[0], "#EFEFEF")

    def test_transparency_and_flat_images(self):
        self.assertEqual(photo_palette(photo_bytes(fabric="#448866", transparent=True))[0], "#448866")
        buffer = BytesIO()
        Image.new("RGBA", (10, 10)).save(buffer, "PNG")
        with self.assertRaises(ValueError):
            photo_palette(buffer.getvalue())
        buffer = BytesIO()
        Image.new("RGB", (20, 20), "blue").save(buffer, "PNG")
        self.assertEqual(photo_palette(buffer.getvalue())[0], "#0000FF")

    def test_all_shapes_and_patterns_render_with_transparent_edges(self):
        for category, styles in STYLES.items():
            for style, _ in styles:
                for pattern in ("solid", "stripes", "checks"):
                    with self.subTest(category=category, style=style, pattern=pattern):
                        image = garment_art(Garment("test", category, "Test", "#448866", style, pattern=pattern, accent="#EEEECC"))
                        self.assertEqual(image.size, (520, 520))
                        self.assertIsNotNone(image.getbbox())
                        self.assertEqual(image.getpixel((0, 0))[3], 0)
        solid = garment_art(Garment("s", "shirts", "Solid", "#448866", "tee"))
        striped = garment_art(Garment("p", "shirts", "Stripes", "#448866", "tee", pattern="stripes"))
        self.assertNotEqual(solid.tobytes(), striped.tobytes())


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "wardrobe.db"
        self.store = WardrobeStore(self.path)
        self.catalog = self.store.catalog()

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def request(self, text, **kwargs):
        return parse_request(text, today=date(2026, 11, 14), **kwargs)

    def test_description_parses_occasion_date_time_weather(self):
        request = self.request("Dinner tomorrow at 7:30 pm, smart casual, cool weather, no hat")
        self.assertEqual(request.occasion, "Dinner / date")
        self.assertEqual(request.day, date(2026, 11, 15))
        self.assertEqual(request.at_time, time(19, 30))
        self.assertEqual(request.weather, "cool")
        self.assertTrue(request.no_hat)

    def test_explicit_controls_override_description(self):
        request = self.request("Workout tomorrow morning in the rain", occasion="Dinner / date", day="2026-12-01", at_time="20:15", weather="warm")
        self.assertEqual((request.occasion, request.day, request.at_time, request.weather),
                         ("Dinner / date", date(2026, 12, 1), time(20, 15), "warm"))

    def test_weekdays_noon_and_validation(self):
        request = self.request("Campus on Monday at noon")
        self.assertEqual(request.day, date(2026, 11, 16))
        self.assertEqual(request.at_time, time(12))
        for params in ({"day": "2026-02-30"}, {"at_time": "25:00"}, {"occasion": "unknown"}):
            with self.assertRaises(ValueError):
                self.request("Dinner", **params)
        with self.assertRaises(ValueError):
            self.request("Dinner at 14 pm")

    def test_formal_interview_remains_work_occasion(self):
        request = self.request("Formal job interview tomorrow morning")
        self.assertEqual((request.occasion, request.target), ("Work / interview", "formal"))

    def test_three_distinct_outfits_honor_exclusions(self):
        suggestions = suggest_outfits(self.catalog, self.request("Dinner tomorrow evening, no hat, no shorts, avoid red"))
        self.assertEqual(len(suggestions), 3)
        self.assertEqual(len({tuple(sorted(result.items.items())) for result in suggestions}), 3)
        known = {item.id: item for pieces in self.catalog.values() for item in pieces}
        for result in suggestions:
            self.assertEqual(set(result.items), {"shirts", "pants", "shoes"})
            for identifier in result.items.values():
                self.assertIn(identifier, known)
                self.assertNotEqual(color_family(known[identifier].color), "red")
                self.assertNotEqual(known[identifier].style, "shorts")

    def test_locks_are_honored_and_conflicts_explained(self):
        red = self.catalog["shirts"][3]
        for result in suggest_outfits(self.catalog, self.request("Dinner, avoid red"), {"shirts": red.id}):
            self.assertEqual(result.items["shirts"], red.id)
            self.assertTrue(any("locked" in note for note in result.warnings))

    def test_formal_shape_preferences_and_closet_gaps(self):
        request = self.request("Formal wedding tomorrow at 8 pm")
        result = suggest_outfits(self.catalog, request)[0]
        known = {item.id: item for pieces in self.catalog.values() for item in pieces}
        self.assertEqual([known[result.items[category]].style for category in ("shirts", "pants", "shoes")], ["shirt", "trousers", "loafers"])
        self.assertNotIn("hats", result.items)
        result = suggest_outfits({key: values[:1] for key, values in self.catalog.items()}, request)[0]
        self.assertTrue(any("closest formal" in note for note in result.warnings))

    def test_custom_tags_and_colors_influence_suggestions(self):
        hoodie = self.store.add_garment("Purple winter hoodie", "shirts", "#8246A0", style="hoodie", dress_code="casual", climate="cold")
        result = suggest_outfits(self.store.catalog(), self.request("Casual campus tomorrow, cold, purple hoodie"))[0]
        self.assertEqual(result.items["shirts"], hoodie.id)

    def test_impossible_exclusions_are_reported(self):
        catalog = dict(self.catalog)
        catalog["pants"] = [self.catalog["pants"][-1]]
        with self.assertRaisesRegex(ValueError, "No pants"):
            suggest_outfits(catalog, self.request("No shorts"))

    def test_illustrated_import_preserves_metadata_and_original(self):
        source = photo_bytes()
        piece = self.store.add_garment("My red hoodie", "shirts", "#CC3333", style="hoodie", source_image=source, dress_code="casual", climate="cold", pattern="stripes", accent="#EFEFEF")
        self.store.close()
        self.store = WardrobeStore(self.path)
        restored = next(item for item in self.store.catalog()["shirts"] if item.id == piece.id)
        self.assertEqual(restored, piece)
        self.assertIsNone(restored.image)
        self.assertEqual(restored.source_image, source)

    def test_no_hat_persists_and_randomization_keeps_it_omitted(self):
        draft = self.store.load_draft()
        draft.omit("hats")
        self.store.save_draft(draft)
        restored = self.store.load_draft()
        restored.randomize(self.catalog)
        self.assertNotIn("hats", restored.items)
        self.assertIn("hats", restored.omitted)
        restored.choose(self.catalog["hats"][0])
        self.assertNotIn("hats", restored.omitted)

    def test_plans_persist_sort_and_delete_without_removing_clothes(self):
        items = self.store.load_draft().items
        later = self.store.save_plan("Dinner", "2026-11-20", "19:00", "Dinner / date", "Restaurant night", items, "Smart casual")
        earlier = self.store.save_plan("Campus", "2026-11-18", "09:00", "Campus", "Class", items)
        self.store.close()
        self.store = WardrobeStore(self.path)
        plans = self.store.planned_outfits()
        self.assertEqual([plan["id"] for plan in plans], [earlier, later])
        self.assertEqual(plans[1]["items"], items)
        self.assertEqual(plans[1]["notes"], "Smart casual")
        self.store.delete_plan(later)
        self.assertEqual(len(self.store.planned_outfits()), 1)
        self.assertEqual(sum(map(len, self.store.catalog().values())), 24)

    def test_upgrade_preserves_existing_data(self):
        old = self.store.add_garment("Legacy piece", "shirts", "#336699")
        draft = self.store.load_draft()
        draft.choose(old)
        self.store.save_outfit("My old favorite", draft.items)
        self.store.connection.executescript("DROP TABLE garment_details; DROP TABLE plan_items; DROP TABLE plans;")
        self.store.close()
        self.store = WardrobeStore(self.path)
        self.assertEqual(self.store.saved_outfits()[0]["name"], "My old favorite")
        self.assertEqual(self.store.saved_outfits()[0]["items"]["shirts"], old.id)
        self.assertTrue(any(item.id == old.id for item in self.store.catalog()["shirts"]))
        self.assertEqual(self.store.planned_outfits(), [])


if __name__ == "__main__":
    unittest.main()
