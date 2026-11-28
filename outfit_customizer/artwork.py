"""Original garment illustrations, photo previews, and PNG outfit export."""
from functools import lru_cache
from io import BytesIO

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageOps

from .models import Garment


def shade(color, factor):
    return tuple(max(0, min(255, round(value * factor))) for value in ImageColor.getrgb(color))


@lru_cache(maxsize=256)
def garment_art(item: Garment):
    if item.image:
        with Image.open(BytesIO(item.image)) as photo:
            photo = ImageOps.exif_transpose(photo).convert("RGBA")
            return ImageOps.contain(photo, (520, 520)).copy()
    # Draw at twice the display resolution for crisp curves on scaled screens.
    canvas = Image.new("RGBA", (260, 260))
    draw = ImageDraw.Draw(canvas)
    color, edge = item.color, shade(item.color, 0.68)
    light = shade(item.color, 1.14)
    style = item.style
    if item.category == "hats":
        draw.ellipse((48, 187, 212, 204), fill=(35, 40, 35, 18))
        if style == "beanie":
            draw.rounded_rectangle((76, 55, 184, 183), radius=49, fill=color, outline=edge, width=3)
            for x in range(89, 183, 17):
                draw.line((x, 100, x, 179), fill=light, width=3)
            draw.rounded_rectangle((66, 158, 194, 197), radius=8, fill=color, outline=edge, width=3)
        elif style in {"bucket", "fedora"}:
            points = [(85, 74), (174, 74), (188, 162), (72, 162)]
            if style == "fedora":
                points = [(79, 84), (111, 65), (133, 85), (174, 71), (188, 162), (72, 162)]
            draw.polygon(points, fill=color, outline=edge, width=3)
            draw.rectangle((76, 142, 184, 161), fill=edge)
            draw.polygon([(72, 157), (188, 157), (219, 188), (204, 197), (55, 197), (40, 187)], fill=color, outline=edge, width=3)
        else:
            draw.pieslice((58, 67, 202, 233), 180, 360, fill=color, outline=edge, width=3)
            draw.polygon([(62, 149), (189, 149), (222, 181), (202, 191), (105, 176), (62, 169)], fill=color, outline=edge, width=3)
            draw.arc((104, 70, 157, 227), 180, 315, fill=light, width=3)
            draw.ellipse((123, 65, 136, 75), fill=edge)
    elif item.category == "shirts":
        shape = [(91, 35), (110, 31), (150, 31), (169, 35), (228, 78), (202, 123), (177, 106), (181, 225), (79, 225), (83, 106), (58, 123), (32, 78)]
        if style in {"hoodie", "sweatshirt", "jacket", "shirt"}:
            shape = [(91, 35), (110, 31), (150, 31), (169, 35), (203, 57), (229, 195),
                     (199, 204), (178, 106), (181, 225), (79, 225), (83, 106), (61, 204), (31, 195), (57, 57)]
        draw.polygon(shape, fill=color, outline=edge, width=3)
        draw.arc((108, 18, 152, 57), 0, 180, fill=edge, width=6)
        draw.line((85, 215, 175, 215), fill=light, width=2)
        draw.line((81, 100, 86, 74), fill=light, width=2)
        draw.line((179, 100, 174, 74), fill=light, width=2)
        if style in {"shirt", "polo"}:
            draw.polygon([(108, 31), (130, 46), (118, 68), (99, 44)], fill=light, outline=edge)
            draw.polygon([(151, 31), (130, 46), (143, 68), (161, 44)], fill=light, outline=edge)
            end = 222 if style == "shirt" else 89
            draw.line((131, 49, 131, end), fill=edge, width=2)
            for y in range(75, end, 27):
                draw.ellipse((135, y, 139, y + 4), fill=edge)
            draw.line((152, 90, 173, 90, 171, 114, 154, 114, 152, 90), fill=edge, width=2)
        if style == "hoodie":
            draw.ellipse((94, 15, 166, 83), fill=color, outline=edge, width=3)
            draw.polygon([(108, 35), (152, 35), (143, 71), (117, 71)], fill=edge)
            draw.line((115, 75, 111, 115), fill="#EAE5D9", width=3)
            draw.line((144, 75, 149, 115), fill="#EAE5D9", width=3)
            draw.polygon([(103, 163), (157, 163), (169, 196), (91, 196)], outline=edge, width=2)
        if style == "jacket":
            draw.line((130, 41, 130, 224), fill=edge, width=4)
            draw.polygon([(110, 31), (130, 66), (102, 82), (93, 41)], fill=light, outline=edge)
            draw.polygon([(150, 31), (130, 66), (158, 82), (167, 41)], fill=light, outline=edge)
    elif item.category == "pants":
        short = style == "shorts"
        end = 179 if short else 239
        draw.polygon([(77, 24), (183, 24), (199, end), (143, end), (131, 98), (117, end), (61, end)], fill=color, outline=edge, width=3)
        draw.line((78, 41, 183, 41), fill=edge, width=3)
        draw.line((131, 44, 131, 95), fill=edge, width=2)
        draw.line((86, 48, 82, 71, 103, 58), fill=light, width=2)
        draw.line((174, 48, 178, 71, 157, 58), fill=light, width=2)
        draw.ellipse((125, 29, 132, 36), fill=edge)
        for x in (93, 163):
            draw.line((x, 26, x, 46), fill=light, width=3)
        draw.line((64, end - 8, 114, end - 8), fill=light, width=2)
        draw.line((147, end - 8, 196, end - 8), fill=light, width=2)
        if style == "jeans":
            draw.line((86, 84, 76, end - 13), fill=light, width=2)
            draw.line((173, 84, 185, end - 13), fill=light, width=2)
        if style == "joggers":
            draw.rectangle((65, end - 17, 115, end), fill=edge)
            draw.rectangle((145, end - 17, 195, end), fill=edge)
            draw.line((125, 39, 117, 73), fill=light, width=3)
            draw.line((135, 39, 142, 73), fill=light, width=3)
    elif item.category == "shoes":
        for x in (54, 143):
            draw.ellipse((x - 5, 211, x + 72, 228), fill=(35, 40, 35, 16))
            draw.rounded_rectangle((x, 40, x + 64, 220), radius=30, fill=color, outline=edge, width=3)
            draw.ellipse((x + 10, 47, x + 54, 92), fill=edge)
            toe = color if style in {"loafers", "boots"} else "#E9E8DF"
            draw.rounded_rectangle((x + 7, 173, x + 58, 215), radius=20, fill=toe, outline=edge, width=2)
            draw.arc((x - 1, 147, x + 66, 219), 0, 180, fill="#FEFDF5", width=6)
            if style == "loafers":
                draw.rectangle((x + 8, 101, x + 56, 119), fill=light, outline=edge, width=2)
            else:
                for y in range(101, 163, 14):
                    draw.line((x + 16, y, x + 49, y + 9), fill="#ECECE6", width=4)
                    draw.line((x + 49, y, x + 16, y + 9), fill="#ECECE6", width=3)
    else:
        draw.rounded_rectangle((45, 55, 215, 205), radius=25, fill=color, outline=edge, width=3)
    if item.pattern != "solid":
        _pattern_fill(canvas, item)
    return canvas.resize((520, 520), Image.Resampling.LANCZOS)


def _pattern_fill(canvas, item):
    """Put patterns only on the main fabric, preserving seams and shaded details."""
    primary = ImageColor.getrgb(item.color)
    mask = Image.new("L", canvas.size)
    mask.putdata([255 if pixel[:3] == primary and pixel[3] > 0 else 0 for pixel in canvas.get_flattened_data()])
    texture = Image.new("RGBA", canvas.size)
    draw = ImageDraw.Draw(texture)
    accent = ImageColor.getrgb(item.accent or "#F4EEE3") + (180,)
    for offset in range(0, 260, 19):
        draw.line((0, offset, 260, offset), fill=accent, width=5)
        if item.pattern == "checks":
            draw.line((offset, 0, offset, 260), fill=accent, width=5)
    texture.putalpha(ImageChops.multiply(texture.getchannel("A"), mask))
    canvas.alpha_composite(texture)


def outfit_art(items, size=(560, 760)):
    """Compose a complete outfit; the same image is used by preview and export."""
    image = Image.new("RGB", size, "#F1EFE8")
    draw = ImageDraw.Draw(image)
    w, h = size
    draw.rounded_rectangle((w * .12, h * .035, w * .88, h * .96), radius=int(w * .37), fill="#E5E7DC")
    draw.ellipse((w * .24, h * .91, w * .76, h * .94), fill="#D3D6CA")
    slots = {"hats": (.02, .21), "shirts": (.20, .31), "pants": (.49, .29), "shoes": (.77, .20)}
    for index, item in enumerate(items):
        top, height = slots.get(item.category, (index / max(len(items), 1), 1 / max(len(items), 1)))
        art = ImageOps.contain(garment_art(item), (int(w * .76), int(h * height)), Image.Resampling.LANCZOS)
        image.paste(art, ((w - art.width) // 2, int(h * top)), art)
    return image


def normalized_photo(path):
    """Copy a bounded photo into the database; no reference to the original path remains."""
    from pathlib import Path
    if Path(path).stat().st_size > 20 * 1024 * 1024:
        raise ValueError("Please choose a photo smaller than 20 MB.")
    with Image.open(path) as photo:
        if photo.width * photo.height > 24_000_000:
            raise ValueError("Please choose a photo with fewer than 24 million pixels.")
        photo = ImageOps.exif_transpose(photo).convert("RGBA")
        photo.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
        buffer = BytesIO()
        photo.save(buffer, format="PNG")
        return buffer.getvalue()
