"""Water drops and sliding scree. Single threaded on purpose: the result must be the same on every machine."""
import wnoise  # noqa: F401  sets the thread count before numba starts
import numpy as np
from numba import njit


@njit(cache=True)
def droplets(h, count, seed, strength, radius=3, steps=64, inertia=0.08, capacity=5.0, min_slope=0.01, deposit=0.25, erode=0.35, evaporate=0.02, stop=-1e9):
    """Hydraulic erosion. `strength` (same shape as h) scales how easily the ground gives way; h is changed in place.
    Returns the sediment balance (positive where material was dropped)."""
    np.random.seed(seed)
    n, m = h.shape
    balance = np.zeros_like(h)
    # brush
    offs = []
    total = 0.0
    for dz in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            w = max(0.0, radius - np.sqrt(dx * dx + dz * dz))
            if w > 0.0:
                offs.append((dz, dx, w))
                total += w
    for _ in range(count):
        x = np.random.random() * (m - 2 * radius - 3) + radius + 1
        z = np.random.random() * (n - 2 * radius - 3) + radius + 1
        vx = 0.0
        vz = 0.0
        speed = 1.0
        water = 1.0
        sediment = 0.0
        for _s in range(steps):
            ix = int(x)
            iz = int(z)
            u = x - ix
            v = z - iz
            h00 = h[iz, ix]
            h10 = h[iz, ix + 1]
            h01 = h[iz + 1, ix]
            h11 = h[iz + 1, ix + 1]
            gx = (h10 - h00) * (1 - v) + (h11 - h01) * v
            gz = (h01 - h00) * (1 - u) + (h11 - h10) * u
            old = h00 * (1 - u) * (1 - v) + h10 * u * (1 - v) + h01 * (1 - u) * v + h11 * u * v
            vx = vx * inertia - gx * (1 - inertia)
            vz = vz * inertia - gz * (1 - inertia)
            l = np.sqrt(vx * vx + vz * vz)
            if l < 1e-6:
                break
            vx /= l
            vz /= l
            x += vx
            z += vz
            if x < radius + 1 or z < radius + 1 or x >= m - radius - 2 or z >= n - radius - 2:
                break
            jx = int(x)
            jz = int(z)
            u2 = x - jx
            v2 = z - jz
            if h[jz, jx] < stop:
                break
            new = h[jz, jx] * (1 - u2) * (1 - v2) + h[jz, jx + 1] * u2 * (1 - v2) + h[jz + 1, jx] * (1 - u2) * v2 + h[jz + 1, jx + 1] * u2 * v2
            dh = new - old
            cap = max(-dh, min_slope) * speed * water * capacity
            if sediment > cap or dh > 0.0:
                amount = min(dh, sediment) if dh > 0.0 else (sediment - cap) * deposit
                sediment -= amount
                h[iz, ix] += amount * (1 - u) * (1 - v)
                h[iz, ix + 1] += amount * u * (1 - v)
                h[iz + 1, ix] += amount * (1 - u) * v
                h[iz + 1, ix + 1] += amount * u * v
                balance[iz, ix] += amount
            else:
                amount = min((cap - sediment) * erode, -dh) * strength[iz, ix]
                for dz, dx, w in offs:
                    e = amount * w / total
                    h[iz + dz, ix + dx] -= e
                    balance[iz + dz, ix + dx] -= e
                sediment += amount
            speed = np.sqrt(max(speed * speed - dh * 4.0, 0.0))
            water *= 1.0 - evaporate
    return balance


@njit(cache=True)
def thermal(h, iterations, talus, amount, strength):
    """Scree: material slides where the ground is steeper than `talus` (height difference per cell)."""
    n, m = h.shape
    for it in range(iterations):
        d = np.zeros_like(h)
        for i in range(1, n - 1):
            for j in range(1, m - 1):
                best = 0.0
                bi = i
                bj = j
                for di in range(-1, 2):
                    for dj in range(-1, 2):
                        if di == 0 and dj == 0:
                            continue
                        l = 1.0 if di == 0 or dj == 0 else 1.4142135
                        diff = h[i, j] - h[i + di, j + dj] - talus * l
                        if diff > best:
                            best = diff
                            bi = i + di
                            bj = j + dj
                if best > 0.0:
                    a = best * 0.5 * amount * strength[i, j]
                    d[i, j] -= a
                    d[bi, bj] += a
        h += d
    return h


@njit(cache=True)
def flow_accumulation(h, order):
    """Multiple-flow-direction drainage area in cells; `order` are flat indices from high to low."""
    n, m = h.shape
    acc = np.ones((n, m), np.float32)
    for q in order:
        i = q // m
        j = q % m
        if i == 0 or j == 0 or i == n - 1 or j == m - 1:
            continue
        total = 0.0
        for di in range(-1, 2):
            for dj in range(-1, 2):
                if di == 0 and dj == 0:
                    continue
                l = 1.0 if di == 0 or dj == 0 else 1.4142135
                s = (h[i, j] - h[i + di, j + dj]) / l
                if s > 0:
                    total += s ** 1.3
        if total <= 0:
            continue
        for di in range(-1, 2):
            for dj in range(-1, 2):
                if di == 0 and dj == 0:
                    continue
                l = 1.0 if di == 0 or dj == 0 else 1.4142135
                s = (h[i, j] - h[i + di, j + dj]) / l
                if s > 0:
                    acc[i + di, j + dj] += acc[i, j] * s ** 1.3 / total
    return acc
