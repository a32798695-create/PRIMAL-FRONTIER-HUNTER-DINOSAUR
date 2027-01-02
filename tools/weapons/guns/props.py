"""Small things that leave a weapon: spent casing, spent shell, dart, energy cell. Centred on the origin, front end along +Y."""
from gunkit.gun import Gun
from gunkit.mesh import lathe, tube
from gunkit.parts import dart, shotshell


def build():
    g = Gun("props")
    case = lathe([(0, 0), (0, 0.0060), (0.0016, 0.0060), (0.0016, 0.0050), (0.0030, 0.0050), (0.0036, 0.0059), (0.0390, 0.0056), (0.0440, 0.0041),
                  (0.0510, 0.0041), (0.0510, 0.0035), (0.0300, 0.0035), (0.0300, 0)], 12, "brass",
                 mats=["brass"] * 9 + ["bore", "bore"]).move(y=-0.0255)
    g.part("Casing", case, pivot=(0, 0, 0))
    g.part("Shotshell", shotshell().move(y=-0.033), pivot=(0, 0, 0))
    g.part("Dart", dart().move(y=-0.0425), pivot=(0, 0, 0))
    cell = lathe([(-0.034, 0), (-0.034, 0.0125), (-0.032, 0.0140), (-0.024, 0.0140), (-0.023, 0.0118), (0.023, 0.0118), (0.024, 0.0140), (0.032, 0.0140),
                  (0.034, 0.0125), (0.034, 0)], 16, "steel_satin", mats=["anodised", "anodised", "anodised", "anodised", "glow_cell", "anodised", "anodised",
                                                                          "anodised", "anodised"])
    g.part("Cell", cell, pivot=(0, 0, 0))
    g.marker("Muzzle", (0, 0.05, 0))
    g.paint = {"damage": {"fine": 30, "deep": 2, "dents": 2}}
    g.view = {"hip": {"pos": (0.1, 0.3, -0.1), "rot": (0, 0, 0)}, "fov": 52.0}
    g.texture_size = 512
    return g
