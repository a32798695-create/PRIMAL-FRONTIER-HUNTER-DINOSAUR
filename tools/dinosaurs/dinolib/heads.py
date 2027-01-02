"""Building blocks that every head needs: eye with lids, nostril, ear, tongue."""
import numpy as np

from . import sdf
from .curves import normalize


def eye(sc, centre, radius, axis=(0.35, 0.05, 1.0), opening=0.62, lid=1.17, k=0.02, droop=0.0, reg=None):
    """Ball of skin around the eye, an almond-shaped opening and the socket for the separate eyeball.
    opening: height of the slit relative to its width; droop (degrees) tilts it down towards the snout."""
    c = np.asarray(centre, float)
    a = normalize(axis)
    yaw = np.degrees(np.arctan2(a[2], a[0]))
    pitch = np.degrees(np.arcsin(a[1]))
    sc.ellipsoid(c, radius * lid, k=k, reg=reg)
    sc.ellipsoid(c + a * radius * 0.95, (radius * 0.95, radius * 0.92 * opening, radius * 0.98), k=radius * 0.12,
                 pitch=pitch, yaw=yaw, roll=droop, mode=sdf.SUBTRACT, reg=reg)
    sc.ellipsoid(c, radius * 1.02, k=radius * 0.05, mode=sdf.SUBTRACT, reg=reg)
    sc.marks["eye"] = sc._p(c)
    sc.marks["eye_axis"] = sc._v(a)
    sc.marks["eye_radius"] = radius * sc._scale


def nostril(sc, centre, size, yaw=70.0, pitch=10.0, roll=0.0, rim=0.35, reg=None):
    """Oblique pit with a soft fleshy rim. size = (length, height, depth)."""
    l, h, d = size
    sc.bump(centre, (l * 1.9, h * 2.3, d * 1.3), h * rim, pitch=pitch, yaw=yaw - 90.0, roll=roll, reg=reg)
    sc.ellipsoid(centre, (l, h, d), k=h * 0.5, pitch=pitch, yaw=yaw - 90.0, roll=roll, mode=sdf.SUBTRACT, reg=reg)


def ear(sc, centre, size, reg=None):
    sc.ellipsoid(centre, (size * 0.6, size, size * 0.8), k=size * 0.5, mode=sdf.SUBTRACT, reg=reg)
