"""Material-class table for the Monza circuit GLB.

Every primitive of the single `monza1988` mesh is assigned to one class. The class drives:
collections in Blender, alpha handling, brand replacement, and collision/drivable masks in the sim.
Matching is by material-name prefix (first match wins).
"""
CLASSES = [
    # (class, prefixes)
    ("helpers",    ("node",)),          # 2 m editor/AI debug cubes from the source game: DELETE, never render
    ("markings",   ("road_warning", "roadsfn")),
    ("lights",     ("grpitlt", "rdpitlt", "ylopitlt", "grlt", "rdlt", "ylolt", "lighta", "pole_lig")),
    ("road",       ("road1", "rdax1", "road2_y1", "road2_y2", "road3", "roadgrd1")),
    ("kerb",       ("rmbl1", "rmbl2")),
    ("pitlane",    ("psroad", "roadgar")),
    ("oval",       ("road_oval", "oval_conc")),
    ("gravel",     ("grvl",)),
    ("grass",      ("grass", "RATL", "grassberm")),
    ("signs",      ("logo", "aa3-logo", "bbrdback", "grdr_", "track_warning", "digit", "tele01", "sign", "pbox", "victorywall", "ren_yel")),
    ("pitboxes",   ("ags_box", "arr_box", "ben_box", "col_box", "dal_box", "eur_box", "ferrari_box", "lar_box",
                    "lig_box", "lotus_box", "mar_box", "mcl_box", "min_box", "tyr_box", "wil_box", "zak_box")),
    ("barrier",    ("gurdr", "twall", "grdr", "cmwl", "monza_wall", "fence", "grandbar", "black0")),
    ("stands",     ("stang", "0a-stang", "standtop", "standa", "standk", "aa3-", "gstand", "stairs", "people_stand")),
    ("crowd",      ("people",)),
    ("buildings",  ("garage", "pitbld", "pit_tent", "tent", "house", "bbwood", "col_brdg", "cmw_bri",
                    "marshal", "marsh_", "bouild")),
    ("vehicles",   ("car_", "car1", "car2")),
    ("vegetation", ("tree",)),
    ("backdrop",   ("bka", "bkb")),
]

# Materials whose base-colour alpha is a real cut-out mask (verified visually / by alpha statistics).
# NOT included on purpose: garagewall01, RATL_MAINGRASS, psroad (alpha channel holds other data).
ALPHA_CUTOUT_PREFIXES = ("tree", "treewalla", "fence01", "people", "marsh_", "marshal", "car_", "monza_wall",
                         "grid2", "grandbar", "gurdr", "stairs2", "gstand_wnd", "logomarl", "logocampa", "logoshell2",
                         "grdr_", "grdr1", "ylolt", "grlt", "rdltb", "lighta", "track_warning", "bka", "bkb")

# Classes the race sim treats as solid (karts may never enter them).
SOLID_CLASSES = ("barrier", "stands", "buildings", "pitboxes", "vehicles", "signs", "lights")
DELETE_CLASSES = ("helpers",)
DRIVABLE_CLASSES = ("road", "kerb")


def classify(material_name: str) -> str:
    for cls, prefixes in CLASSES:
        if material_name.startswith(prefixes):
            return cls
    return "misc"
