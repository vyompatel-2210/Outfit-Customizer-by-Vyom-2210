"""Sample clothing colors locally, favoring the subject over a plain background."""
from collections import Counter, deque
from io import BytesIO

from PIL import Image, ImageOps


def photo_palette(photo_bytes):
    """Return primary/accent hex colors. Shape and pattern are chosen by the user.

    Only edge-connected areas resembling the dominant border color are excluded.
    Transparent photos also work. A complex background can influence the result,
    so the import screen always lets the user adjust the sampled colors.
    """
    with Image.open(BytesIO(photo_bytes)) as source:
        image = ImageOps.exif_transpose(source).convert("RGBA")
        image.thumbnail((128, 128), Image.Resampling.LANCZOS)
    width, height = image.size
    pixels = list(image.get_flattened_data())
    edges = set(range(width)) | set(range((height - 1) * width, height * width))
    edges |= {row * width for row in range(height)}
    edges |= {row * width + width - 1 for row in range(height)}
    border = [pixels[index][:3] for index in edges if pixels[index][3] > 128]
    background = None
    if border:
        bins = Counter(tuple(channel // 24 for channel in rgb) for rgb in border)
        key = bins.most_common(1)[0][0]
        members = [rgb for rgb in border if tuple(channel // 24 for channel in rgb) == key]
        background = tuple(sum(rgb[channel] for rgb in members) / len(members) for channel in range(3))

    excluded = set()
    queue = deque(edges)
    while queue:
        index = queue.popleft()
        if index in excluded:
            continue
        red, green, blue, alpha = pixels[index]
        if alpha > 32 and (background is None or sum((a - b) ** 2 for a, b in zip((red, green, blue), background)) > 44 ** 2):
            continue
        excluded.add(index)
        x, y = index % width, index // width
        if x:
            queue.append(index - 1)
        if x + 1 < width:
            queue.append(index + 1)
        if y:
            queue.append(index - width)
        if y + 1 < height:
            queue.append(index + width)
    subject = [pixel[:3] for index, pixel in enumerate(pixels) if index not in excluded and pixel[3] > 128]
    if len(subject) < 12:
        subject = [pixel[:3] for pixel in pixels if pixel[3] > 128]
    if not subject:
        raise ValueError("This photo is fully transparent. Choose a photo with visible clothing.")
    sample = Image.new("RGB", (len(subject), 1))
    sample.putdata(subject)
    quantized = sample.quantize(colors=6)
    palette = quantized.getpalette()
    ranked = sorted(quantized.getcolors(), reverse=True)
    colors = [tuple(palette[index * 3:index * 3 + 3]) for _, index in ranked]
    primary = colors[0]
    accent = next((color for color in colors[1:] if sum((a - b) ** 2 for a, b in zip(primary, color)) > 48 ** 2), None)
    if accent is None:
        accent = tuple(round(channel * .65) for channel in primary)
        if max(primary) < 50:
            accent = (180, 185, 180)
    return tuple("#" + "".join(f"{channel:02X}" for channel in rgb) for rgb in (primary, accent))
