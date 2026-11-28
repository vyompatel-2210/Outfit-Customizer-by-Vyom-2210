"""The starter closet. Add categories/items here without changing database tables."""

CATEGORIES = (
    ("hats", "Hats"),
    ("shirts", "Shirts"),
    ("pants", "Pants"),
    ("shoes", "Shoes"),
)

STYLES = {
    "hats": (("cap", "Baseball cap"), ("bucket", "Bucket hat"), ("beanie", "Beanie"), ("fedora", "Fedora")),
    "shirts": (("tee", "T-shirt"), ("shirt", "Button-down"), ("polo", "Polo"),
               ("hoodie", "Hoodie"), ("sweatshirt", "Sweatshirt"), ("jacket", "Jacket")),
    "pants": (("trousers", "Trousers / chinos"), ("jeans", "Jeans"), ("shorts", "Shorts"), ("joggers", "Joggers")),
    "shoes": (("sneakers", "Sneakers"), ("hightops", "High tops"), ("loafers", "Loafers / dress shoes"), ("boots", "Boots")),
}

DRESS_CODES = ("auto", "casual", "smart", "formal", "sporty")
CLIMATES = ("any", "warm", "cool", "cold", "rain")

# category, display name, color, illustration style
STARTER_ITEMS = (
    ("hats", "Sunshine bucket", "#E6B94F", "bucket"),
    ("hats", "Midnight cap", "#282D35", "cap"),
    ("hats", "Stone cap", "#BCB8AD", "cap"),
    ("hats", "Golden beanie", "#D7952E", "beanie"),
    ("hats", "Navy cap", "#314F7A", "cap"),
    ("hats", "Classic fedora", "#363232", "fedora"),
    ("shirts", "Midnight tee", "#30343A", "tee"),
    ("shirts", "Cloud white tee", "#E8E6DF", "tee"),
    ("shirts", "Oxford blue", "#A7C3D9", "shirt"),
    ("shirts", "Cherry red tee", "#BC4940", "tee"),
    ("shirts", "Black polo", "#3D4145", "polo"),
    ("shirts", "Ocean blue tee", "#408CA8", "tee"),
    ("pants", "Black slim fit", "#30353C", "trousers"),
    ("pants", "Indigo denim", "#526E88", "jeans"),
    ("pants", "Sand chinos", "#B49469", "trousers"),
    ("pants", "Cherry trousers", "#A9404D", "trousers"),
    ("pants", "Slate trousers", "#747E85", "trousers"),
    ("pants", "Weekend shorts", "#C6C8C5", "shorts"),
    ("shoes", "Canvas high tops", "#353A40", "hightops"),
    ("shoes", "Cloud sneakers", "#E4E4DD", "sneakers"),
    ("shoes", "Slate trainers", "#8594A2", "sneakers"),
    ("shoes", "Cognac loafers", "#9B6849", "loafers"),
    ("shoes", "Coral runners", "#BF6B5C", "sneakers"),
    ("shoes", "Red canvas", "#B44943", "hightops"),
)
