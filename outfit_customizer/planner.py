"""Explainable, offline outfit suggestions drawn only from the user's closet."""
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from itertools import combinations
import colorsys
import hashlib
import re

from PIL import ImageColor

from .models import Garment

OCCASIONS = ("From description", "Everyday", "Work / interview", "Dinner / date", "Wedding / formal", "Party", "Workout", "Campus", "Travel")
WEATHER_OPTIONS = {"From description": "auto", "Any weather": "any", "Warm / hot": "warm", "Cool": "cool", "Cold": "cold", "Rainy": "rain"}
COLOR_NAMES = {
    "black": (0, 0, 0), "white": (240, 240, 235), "gray": (130, 135, 135),
    "grey": (130, 135, 135), "navy": (35, 55, 100), "blue": (55, 125, 180),
    "red": (185, 55, 55), "green": (60, 120, 75), "yellow": (220, 180, 60),
    "orange": (210, 125, 55), "pink": (210, 130, 155), "purple": (130, 70, 160),
    "brown": (145, 100, 65), "beige": (195, 175, 140), "cream": (225, 220, 200),
}


@dataclass
class StyleRequest:
    description: str
    occasion: str
    day: date
    at_time: time
    weather: str = "any"
    preferred: set[str] = field(default_factory=set)
    avoided: set[str] = field(default_factory=set)
    category_colors: dict[str, set[str]] = field(default_factory=dict)
    no_hat: bool = False
    no_shorts: bool = False
    target: str = "casual"
    requested_styles: set[str] = field(default_factory=set)
    avoided_styles: set[str] = field(default_factory=set)


@dataclass
class Suggestion:
    items: dict[str, str]
    reasons: list[str]
    warnings: list[str]
    score: float


def parse_request(description, occasion="From description", day="", at_time="", weather="auto", today=None):
    today = today or date.today()
    text = description.lower().strip()
    if len(text) > 2000:
        raise ValueError("Please keep your description under 2,000 characters.")
    if occasion not in OCCASIONS:
        raise ValueError("Choose an occasion from the list.")
    if weather not in {"auto", "any", "warm", "cool", "cold", "rain"}:
        raise ValueError("Choose a weather preference from the list.")
    inferred = "Everyday"
    for label, keywords in (
        ("Workout", r"\b(gym|workout|exercise|running|jogging|fitness)\b"),
        ("Wedding / formal", r"\b(wedding|gala|black tie|ceremony)\b"),
        ("Work / interview", r"\b(work|office|interview|business|meeting|presentation)\b"),
        ("Dinner / date", r"\b(dinner|date night|restaurant|romantic)\b"),
        ("Party", r"\b(party|club|birthday|concert)\b"),
        ("Campus", r"\b(campus|school|class|college|university)\b"),
        ("Travel", r"\b(travel|airport|flight|trip)\b"),
    ):
        if re.search(keywords, text):
            inferred = label
            break
    occasion = inferred if occasion == "From description" else occasion
    target = {"Work / interview": "smart", "Dinner / date": "smart", "Wedding / formal": "formal", "Workout": "sporty"}.get(occasion, "casual")
    if re.search(r"\b(formal|interview)\b", text):
        target = "formal"
    if re.search(r"\b(smart casual|business casual)\b", text):
        target = "smart"
    if re.search(r"\b(casual|relaxed)\b", text) and target != "sporty" and "smart casual" not in text and "business casual" not in text:
        target = "casual"
    if re.search(r"\b(not formal|no formal|nothing formal)\b", text):
        target = "casual"

    if day.strip():
        try:
            event_day = date.fromisoformat(day.strip())
        except ValueError as error:
            raise ValueError("Use YYYY-MM-DD for the date, for example 2026-11-20.") from error
    else:
        match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", text)
        if match:
            try:
                event_day = date.fromisoformat(match.group(1))
            except ValueError as error:
                raise ValueError("The date in your description is not valid.") from error
        elif "tomorrow" in text:
            event_day = today + timedelta(days=1)
        else:
            event_day = today
            for weekday, name in enumerate(("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")):
                if re.search(rf"\b{name}\b", text):
                    offset = (weekday - today.weekday()) % 7
                    if offset == 0 and re.search(rf"\bnext {name}\b", text):
                        offset = 7
                    event_day = today + timedelta(days=offset)
                    break
    if at_time.strip():
        try:
            event_time = datetime.strptime(at_time.strip(), "%H:%M").time()
        except ValueError as error:
            raise ValueError("Use a 24-hour time such as 09:00 or 19:30.") from error
    else:
        match = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", text)
        if match:
            hour, minute = int(match.group(1)), int(match.group(2) or 0)
            if not 1 <= hour <= 12 or minute > 59:
                raise ValueError("The time in your description is not valid.")
            event_time = time(hour % 12 + (12 if match.group(3) == "pm" else 0), minute)
        else:
            match = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", text)
            hour = 0 if "midnight" in text else 12 if "noon" in text else 19 if re.search(r"\b(evening|night|dinner)\b", text) else 14 if "afternoon" in text else 9
            event_time = time(int(match.group(1)), int(match.group(2))) if match else time(hour)
    if weather == "auto":
        weather = "any"
        for result, words in (("cold", r"\b(cold|freezing|snow|winter)\b"), ("rain", r"\b(rain|rainy|wet)\b"),
                              ("warm", r"\b(hot|warm|summer|heat)\b"), ("cool", r"\b(cool|chilly|breezy)\b")):
            if re.search(words, text):
                weather = result
                break
    preferred, avoided, category_colors = set(), set(), {}
    garment_words = {"hats": r"hat|cap|beanie", "shirts": r"shirt|tee|top|hoodie|polo|jacket", "pants": r"pants|trousers|jeans|shorts|chinos", "shoes": r"shoes|sneakers|boots|loafers|trainers"}
    for color in COLOR_NAMES:
        if not re.search(rf"\b{color}\b", text):
            continue
        if re.search(rf"\b(no|avoid|without|not|exclude)\s+(?:any\s+)?{color}\b", text):
            avoided.add(color)
        else:
            specific = False
            for category, nouns in garment_words.items():
                if re.search(rf"\b{color}\s+(?:{nouns})\b", text):
                    category_colors.setdefault(category, set()).add(color)
                    specific = True
            if not specific:
                preferred.add(color)
    style_words = ("hoodie", "polo", "jacket", "jeans", "shorts", "joggers", "boots", "loafers", "beanie", "sneakers")
    avoided_styles = {word for word in style_words if re.search(rf"\b(no|without|avoid)\s+{word}\b", text)}
    styles = {word for word in style_words if re.search(rf"\b{word}\b", text)} - avoided_styles
    return StyleRequest(description.strip(), occasion, event_day, event_time, weather, preferred, avoided, category_colors,
                        bool(re.search(r"\b(no|without|avoid)\s+(?:a\s+)?hat[s]?\b", text)),
                        bool(re.search(r"\b(no|without|avoid)\s+shorts\b", text)), target, styles, avoided_styles)


def color_family(hex_color):
    rgb = ImageColor.getrgb(hex_color)
    # Compare normalized color distances, keeping dark/light neutrals distinct.
    hue, saturation, value = colorsys.rgb_to_hsv(*(channel / 255 for channel in rgb))
    if value < .27:
        return "black"
    if saturation < .16:
        return "white" if value > .83 else "gray"
    if saturation < .24 and value > .77:
        return "cream"
    return min((name for name in COLOR_NAMES if name not in {"black", "white", "gray", "grey", "cream"}),
               key=lambda name: sum((a - b) ** 2 for a, b in zip(rgb, COLOR_NAMES[name])))


def dress_level(item):
    if item.dress_code != "auto":
        return {"sporty": -1, "casual": 0, "smart": 1, "formal": 2}[item.dress_code]
    return {"shirt": 2, "polo": 1, "jacket": 1, "trousers": 2, "loafers": 2,
            "jeans": .4, "boots": .7, "joggers": -1}.get(item.style, 0)


def _score(item, request):
    target = {"casual": 0, "smart": 1.3, "formal": 2, "sporty": -1}[request.target]
    score = 5 - abs(dress_level(item) - target) * 2.3
    family = color_family(item.color)
    if family in request.preferred or family in request.category_colors.get(item.category, set()):
        score += 5
    if request.category_colors.get(item.category) and family not in request.category_colors[item.category]:
        score -= 4
    if item.style in request.requested_styles:
        score += 6
    if request.target == "sporty":
        score += 4 if item.style in {"tee", "joggers", "shorts", "sneakers", "hoodie"} else -2
    if request.weather != "any":
        score += 5 if item.climate == request.weather else -4 if item.climate not in {"any", request.weather} else 0
    if request.weather == "warm":
        score += 2 if item.style in {"tee", "polo", "shorts", "bucket"} else -3 if item.style in {"hoodie", "jacket", "boots", "beanie"} else 0
    if request.weather in {"cold", "cool"}:
        score += 3 if item.style in {"hoodie", "jacket", "sweatshirt", "shirt", "boots", "beanie"} else -6 if item.style == "shorts" else 0
    if request.weather == "rain":
        score += 3 if item.style in {"jacket", "boots"} else -3 if item.style in {"shorts", "loafers"} else 0
    brightness = max(ImageColor.getrgb(item.color)) / 255
    score += (1 - brightness if request.at_time.hour >= 18 else brightness) * .6
    digest = hashlib.sha256(f"{request.day}|{request.at_time}|{request.description}|{item.id}".encode()).digest()
    return score + digest[0] / 255 * .25


def _harmony(pieces):
    score = 0
    for first, second in combinations(pieces, 2):
        a = colorsys.rgb_to_hsv(*(channel / 255 for channel in ImageColor.getrgb(first.color)))
        b = colorsys.rgb_to_hsv(*(channel / 255 for channel in ImageColor.getrgb(second.color)))
        delta = min(abs(a[0] - b[0]), 1 - abs(a[0] - b[0]))
        score += .8 if min(a[1], b[1]) < .23 else .5 if delta < .12 or delta > .42 else 0
        if first.category in {"shirts", "pants"} and second.category in {"shirts", "pants"}:
            score += abs(a[2] - b[2]) * .6
    return score


def suggest_outfits(catalog, request, locked=None, limit=3):
    locked = locked or {}
    known = {item.id: item for pieces in catalog.values() for item in pieces}
    candidates, warnings = [], []
    include_hat = request.target not in {"smart", "formal"} or bool(re.search(r"\b(hat|cap|beanie|fedora)\b", request.description.lower()))
    for category, garments in catalog.items():
        if category == "hats" and (request.no_hat or not include_hat) and category not in locked:
            continue
        if not garments:
            if category in {"shirts", "pants", "shoes"}:
                raise ValueError(f"Add some {category} to your closet before planning an outfit.")
            continue
        if category in locked:
            item = known.get(locked[category])
            if item is None or item.category != category:
                raise ValueError("A locked piece is missing. Choose it again in the wardrobe.")
            if color_family(item.color) in request.avoided or item.style in request.avoided_styles or (request.no_hat and category == "hats"):
                warnings.append(f"Your locked {item.name} conflicts with your description. Unlock it to change that piece.")
            available = [item]
        else:
            available = [item for item in garments if color_family(item.color) not in request.avoided and item.style not in request.avoided_styles
                         and not (request.no_shorts and item.style == "shorts")]
            if not available:
                raise ValueError(f"No {category} match your exclusions. Adjust the description or add more clothing.")
            available.sort(key=lambda item: _score(item, request), reverse=True)
            available = available[:4]
        candidates.append(available)
    if not candidates:
        raise ValueError("Add clothing to your closet before asking for an outfit.")
    # Keep a bounded search while retaining every category in an extended closet.
    scores = {item.id: _score(item, request) for items in candidates for item in items}
    pool = [(0, ())]
    for garments in candidates:
        pool = [(score + scores[item.id], pieces + (item,)) for score, pieces in pool for item in garments]
        pool.sort(key=lambda value: value[0], reverse=True)
        pool = pool[:256]
    pool = [(score + _harmony(pieces), pieces) for score, pieces in pool]
    pool.sort(key=lambda value: value[0], reverse=True)
    results = []
    while pool and len(results) < limit:
        def diverse_score(candidate):
            ids = {item.id for item in candidate[1]}
            return candidate[0] - max((len(ids & set(result.items.values())) * 1.8 for result in results), default=0)
        best = max(pool, key=diverse_score)
        pool.remove(best)
        score, pieces = best
        notes = list(warnings)
        requested = request.preferred | set().union(*request.category_colors.values()) if request.category_colors else request.preferred
        selected_colors = {color_family(item.color) for item in pieces}
        for color in sorted(requested - selected_colors):
            notes.append(f"No matching {color} piece made this combination; add one or adjust your color preference.")
        for category, colors in request.category_colors.items():
            selected = next((item for item in pieces if item.category == category), None)
            if selected and color_family(selected.color) not in colors:
                notes.append(f"The requested {', '.join(sorted(colors))} {category} are not available in this option.")
        for style in sorted(request.requested_styles - {item.style for item in pieces}):
            notes.append(f"This option has no {style}; add one to your closet for a closer match.")
        if request.target == "formal" and any(dress_level(item) < 1.8 for item in pieces if item.category in {"shirts", "pants", "shoes"}):
            notes.append("This is the closest formal look in your closet. Add formal clothing for a stricter dress code.")
        if request.weather in {"cold", "rain"}:
            notes.append("Check actual conditions before going out; you may need outerwear or waterproof shoes.")
        reasons = [f"A {request.target.replace('smart', 'smart casual')} combination for {request.occasion.lower()}.",
                   f"Planned for {request.day.strftime('%a, %b %d')} at {request.at_time.strftime('%H:%M')}."]
        if request.weather != "any":
            reasons.append(f"Favors pieces suited to your {request.weather} weather preference.")
        if locked:
            reasons.append("Keeps your locked wardrobe pieces.")
        results.append(Suggestion({item.category: item.id for item in pieces}, reasons, list(dict.fromkeys(notes)), score))
    return results
