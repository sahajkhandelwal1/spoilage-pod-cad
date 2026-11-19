"""Every dimension, colour and explode setting for the pod. Millimetres throughout.

Concept model: dimensions are approximate and taken from typical real parts.
"""

POD_NAME = ""  # unbranded for now; set a name here to brand the viewer and BOM

# ---------------------------------------------------------------- envelope
R_OUT = 52.0          # outer radius  (DIA 104)
WALL = 2.0
R_IN = R_OUT - WALL   # 50
Z_SEAM = 24.0         # base shell / intake ring seam (gasket)
Z_RING_TOP = 31.0     # intake ring / top shell seam
Z_TOP_IN = 74.0       # underside of the top face
Z_TOP = 76.0          # overall height (feet add 1.0 below z = 0)

R_POST = 42.5         # radius of the four screw / standoff columns
POST_ANGLES = (45, 135, 225, 315)

# ---------------------------------------------------------------- z stack
Z_FLOOR = 2.0         # top of base shell floor
Z_TRAY = 4.2          # mid-frame tray underside
Z_TRAY_TOP = 5.2
Z_PWR = 7.6           # power board underside
T_PWR = 1.6
Z_MAIN = 15.0         # main logic board underside
T_MAIN = 1.6
Z_MANI = 23.0         # manifold underside
T_MANI = 6.0
Z_DB = 45.0           # gas sensor daughterboard underside
T_DB = 1.0
Z_CH_TOP = 65.0       # chamber wall top / lid underside
T_LID = 1.2
Z_OPT = 68.2          # optical deck underside
T_OPT = 1.6

R_BOARD = 45.0        # main board radius
R_DECK = 45.5         # manifold, daughterboard, optical deck radius
R_CH_IN = 38.5        # sensing chamber wall
R_CH_OUT = 40.0
R_FLEX = 47.5         # radius the vertical flex ribbons run at

# ---------------------------------------------------------------- tiers
TIERS = {
    "CORE": {"color": "#22b573", "label": "Core: first buildable prototype"},
    "EXTENDED": {"color": "#3b82f6", "label": "Extended: full-vision sensing"},
    "FRONTIER": {"color": "#a855f7", "label": "Frontier: research-grade additions"},
}

# ---------------------------------------------------------------- explode
# Explode groups, bottom to top: (key, title, z offset at full explode)
GROUPS = [
    ("base", "Base shell", 0),
    ("l0", "L0  Charging and mounting", 34),
    ("frame", "Mid-frame chassis", 58),
    ("l1", "L1  Power", 84),
    ("l2", "L2  Logic and AI", 128),
    ("l3a", "L3A  Pneumatics deck", 172),
    ("l3b", "L3B  Gas sensing chamber", 226),
    ("l4", "L4  Optical deck", 312),
    ("ring", "Intake ring and gaskets", 391),
    ("l5", "L5  Interface", 367),
    ("top", "Top shell", 424),
]
GROUP_Z = {k: z for k, _, z in GROUPS}

# ---------------------------------------------------------------- materials
# name: (hex colour, metalness, roughness, opacity)   opacity < 1 renders as glass/plastic
MATERIALS = {
    "shell_white": ("#f2f3f1", 0.0, 0.55, 1.0),
    "mint": ("#7fd9b6", 0.0, 0.5, 1.0),
    "mint_soft": ("#8fe3c2", 0.0, 0.8, 1.0),
    "smoke": ("#30353b", 0.0, 0.06, 0.5),
    "acrylic": ("#a9dcea", 0.0, 0.08, 0.5),
    "diffuser": ("#baf7dc", 0.0, 0.45, 0.9),
    "frost": ("#f4f7f8", 0.0, 0.7, 0.62),
    "frame": ("#3b4046", 0.1, 0.6, 1.0),
    "silicone": ("#8c9196", 0.0, 0.9, 1.0),
    "pcb_black": ("#14171a", 0.1, 0.45, 1.0),
    "pcb_green": ("#136b3f", 0.1, 0.4, 1.0),
    "pcb_white": ("#c9d1cb", 0.0, 0.5, 1.0),
    "pcb_blue": ("#17408b", 0.1, 0.4, 1.0),
    "trace_dark": ("#262b30", 0.3, 0.35, 1.0),
    "trace_green": ("#1c8a52", 0.3, 0.35, 1.0),
    "trace_white": ("#cfd4cf", 0.2, 0.4, 1.0),
    "silk": ("#f5f5f0", 0.0, 0.7, 1.0),
    "silk_dark": ("#30343a", 0.0, 0.7, 1.0),
    "gold": ("#d9a441", 1.0, 0.28, 1.0),
    "copper": ("#c7713a", 1.0, 0.3, 1.0),
    "brass": ("#c9a352", 1.0, 0.32, 1.0),
    "steel": ("#c4c8cc", 1.0, 0.3, 1.0),
    "steel_dark": ("#7b8188", 1.0, 0.4, 1.0),
    "tin": ("#d5d7d9", 1.0, 0.35, 1.0),
    "alu": ("#aeb4ba", 1.0, 0.45, 1.0),
    "nickel": ("#d8dadc", 1.0, 0.15, 1.0),
    "ferrite": ("#2a2c30", 0.2, 0.8, 1.0),
    "flex": ("#c9822b", 0.2, 0.4, 1.0),
    "kapton": ("#d99a2b", 0.1, 0.35, 0.85),
    "battery": ("#b9bdc2", 0.9, 0.38, 1.0),
    "battery_tape": ("#e6c229", 0.0, 0.5, 1.0),
    "ic_black": ("#1b1c1f", 0.0, 0.5, 1.0),
    "ic_mark": ("#c9ccd0", 0.0, 0.6, 1.0),
    "ceramic": ("#ecebe6", 0.0, 0.6, 1.0),
    "cap_tan": ("#b08a5b", 0.0, 0.6, 1.0),
    "res_black": ("#222326", 0.0, 0.6, 1.0),
    "inductor": ("#4a4d52", 0.2, 0.7, 1.0),
    "supercap": ("#1f5fbf", 0.0, 0.4, 1.0),
    "connector": ("#d8cdb4", 0.0, 0.6, 1.0),
    "connector_dark": ("#2b2c2f", 0.0, 0.6, 1.0),
    "clear": ("#dff1f5", 0.0, 0.05, 0.22),
    "glass": ("#cfe8ee", 0.0, 0.03, 0.3),
    "tube": ("#f1efe6", 0.0, 0.35, 0.6),
    "air": ("#19c98a", 0.0, 0.4, 0.9),
    "carbon": ("#18181a", 0.0, 0.95, 1.0),
    "permanganate": ("#7a2f9c", 0.0, 0.8, 1.0),
    "ec_white": ("#f8f8f5", 0.0, 0.5, 1.0),
    "ec_membrane": ("#4b5158", 0.0, 0.9, 1.0),
    "dot_orange": ("#f28c28", 0.0, 0.5, 1.0),
    "dot_yellow": ("#f2d024", 0.0, 0.5, 1.0),
    "dot_green": ("#34c759", 0.0, 0.5, 1.0),
    "sensor_blue": ("#2463b8", 0.0, 0.45, 1.0),
    "pid_black": ("#1d1e21", 0.1, 0.4, 1.0),
    "uv_window": ("#b8a4ff", 0.0, 0.05, 0.6),
    "dye_pink": ("#ff5fa2", 0.0, 0.5, 1.0),
    "quartz": ("#e8eef2", 0.0, 0.05, 0.45),
    "coat_red": ("#e5484d", 0.0, 0.5, 1.0),
    "coat_teal": ("#12a594", 0.0, 0.5, 1.0),
    "coat_violet": ("#8e4ec6", 0.0, 0.5, 1.0),
    "coat_amber": ("#ffb224", 0.0, 0.5, 1.0),
    "silicon": ("#4b5a78", 0.6, 0.2, 1.0),
    "tec": ("#f3f1ea", 0.0, 0.6, 1.0),
    "heatsink": ("#22262b", 0.8, 0.45, 1.0),
    "wire_red": ("#d12a2a", 0.0, 0.5, 1.0),
    "wire_black": ("#17181a", 0.0, 0.5, 1.0),
    "coax": ("#8a8d91", 0.0, 0.5, 1.0),
    "nafion": ("#d9b77a", 0.0, 0.3, 0.7),
    "epaper": ("#e9e7df", 0.0, 0.85, 1.0),
    "ink": ("#111214", 0.0, 0.9, 1.0),
    "led_white": ("#fbfbf4", 0.0, 0.3, 1.0),
    "led_glow": ("#35e08f", 0.0, 0.3, 1.0),
    "lens": ("#0c0d10", 0.2, 0.03, 1.0),
    "lens_glass": ("#16181c", 0.0, 0.03, 0.55),
    "uvc": ("#7c5cff", 0.0, 0.2, 0.9),
    "nir_dome": ("#e8e2ee", 0.0, 0.05, 0.55),
    "label": ("#2f3338", 0.0, 0.8, 1.0),
    "oring": ("#1c1d1f", 0.0, 0.8, 1.0),
}
# dye-array dot colours
DYE_COLORS = ["#e5484d", "#f76b15", "#ffc53d", "#46a758", "#12a594", "#0090ff",
              "#6e56cf", "#d6409f", "#978365", "#00a2c7", "#bdee63", "#f5d90a"]
for _i, _c in enumerate(DYE_COLORS):
    MATERIALS[f"dye{_i}"] = (_c, 0.0, 0.6, 1.0)

# ---------------------------------------------------------------- callouts
# Parts that get a leader-line label in the viewer and the stills, top of the pod first.
CALLOUTS = [
    "5.1", "5.5", "5.4", "5.6", "5.7", "5.2", "5.8",
    "4.3", "4.4", "4.6", "4.11", "4.8", "4.12", "4.13", "4.9",
    "4.2", "3.33", "3.17", "3.13", "3.11", "3.12", "3.15", "3.16", "3.18", "3.19", "3.9",
    "3.2", "3.4", "3.5", "3.26", "3.6", "3.27", "3.28", "3.7", "3.25", "3.29", "3.1",
    "2.3", "2.2", "2.4", "2.6", "2.9", "2.16", "2.18",
    "1.1", "1.7", "1.3", "1.2",
    "M.1", "0.2", "0.4", "0.3", "0.1", "5.10",
]
