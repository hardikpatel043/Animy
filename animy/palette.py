"""Locked palette for 'He Lost All Ten Heads for One Stolen Queen'.

Five base colours; every other tone is a mix of these (plus ink).
"""
# ---- the five locked bases
COBALT = "#2b45a6"     # the one blue: Rama's skin family, sea, night shadow
SALMON = "#ef7b5e"     # the shared skin colour
CREAM = "#f6e7c6"      # pale base: paper, day highlights, moon
SAFFRON = "#f0a92a"    # accent 1: gold, fire, Lanka, Hanuman's fur, the deer
MADDER = "#a8282b"     # accent 2: Ravana, Sita's sari, demon cloth, blood-red banners

BASES = [("Cobalt", COBALT), ("Salmon skin", SALMON), ("Cream", CREAM),
         ("Saffron", SAFFRON), ("Madder", MADDER)]

# ---- skin: exactly one darker and one lighter tone
SKIN = {"base": SALMON, "dark": "#c4503e", "light": "#f9a888"}
# Rama: traditional blue skin, built from cobalt + cream
BLUE_SKIN = {"base": "#6a81d4", "dark": "#3f56ad", "light": "#9cafeb"}
# demons share the salmon skin, pushed redder by a madder wash
DEMON_SKIN = {"base": "#e0614e", "dark": "#a63a35", "light": "#f19078"}

LILAC = "#ddcbe6"      # eye whites, cream cooled with cobalt + salmon
LILAC_DARK = "#b7a3cc"

GOLD = {"base": SAFFRON, "dark": "#c0761c", "light": "#fbd46c"}
RED = {"base": MADDER, "dark": "#6b1a22", "light": "#d4524a"}
CREAMS = {"base": CREAM, "dark": "#cdbcc4", "light": "#fff6e2"}
BLUE = {"base": COBALT, "dark": "#1c2c72", "light": "#5a74cc"}

# foliage: cobalt + saffron mixed down (no new hue)
LEAF = {"base": "#5d8a6c", "dark": "#2f5272", "light": "#8fb07a"}
BARK = {"base": "#8a5a3c", "dark": "#5a3326", "light": "#b07a52"}  # saffron+madder+ink
STONE = {"base": "#c9b49a", "dark": "#8a7d9c", "light": "#ecdcbf"}

# ---- lighting sets
DAY = {"sky": "#bfd2ec", "sky_low": "#e8e4d8", "sun": "#fbe6b0", "shadow": "#6f68b4",
       "sea": "#4f6cc4", "sea_dark": "#2b45a6", "sea_light": "#9db3e6"}
NIGHT = {"sky": "#1e2d78", "sky_low": "#3a3f92", "moon": "#fbefd2", "halo": "#8a8fd0",
         "light": "#f29a86", "shadow": "#2b3f9c", "sea": "#24378e", "fire": SAFFRON,
         "fire_hot": "#fff0b0"}

CAPTION = "#ffe21a"
INK = "#170b08"
FINE = "#4d140a"
