"""两个独立教学模型：单水吸附的能量账和双离子的集体位移。"""

import numpy as np
from scipy.constants import Boltzmann, elementary_charge


def adsorption():
    # eV/计算胞。每个表面都各自减去同成分干净 slab 和一份水。
    water = -14.0
    for label, clean, molecular, dissociated in [
        ("host", -120.0, -134.60, -134.90),
        ("substitution", -131.0, -145.85, -145.95),
    ]:
        yield (
            label,
            molecular - clean - water,
            dissociated - clean - water,
            dissociated - molecular,
        )


def walks():
    """512 个独立盒子，每盒两个等价同号离子。参考骨架固定。"""
    rng = np.random.default_rng(42)
    steps = rng.choice([-1.0, 1.0], size=(512, 300, 3)) * 0.2
    path = np.cumsum(steps, axis=1)
    # 坐标已经展开。各盒子起点取 t=0，折算成相对于起点的位移。
    return np.arange(1, 301) * 0.5, path


def diffusion(time, first, second):
    pair = np.stack([first, second], axis=2)  # replica, time, ion, xyz
    msd = (pair**2).sum(axis=-1).mean(axis=(0, 2))
    collective = (pair.sum(axis=2) ** 2).sum(axis=-1).mean(axis=0) / 2
    use = (time >= 10) & (time <= 100)
    slopes = np.polyfit(time[use], np.stack([msd, collective], axis=1)[use], 1)[0]
    d = slopes / 6 * 1e-8  # Å²/ps -> m²/s
    conductivity = 2 * elementary_charge**2 * d / (2000e-30 * Boltzmann * 300)
    return msd, collective, d, conductivity


if __name__ == "__main__":
    for label, mol, diss, reaction in adsorption():
        print(
            "slab, molecular, dissociated, reaction (eV):",
            label,
            f"{mol:.2f} {diss:.2f} {reaction:.2f}",
        )
    time, path = walks()
    for sign in [1, -1]:
        _, _, d, conductivity = diffusion(time, path, sign * path)
        print(
            "sign, D_self and D_charge (m²/s), sigma_NE and sigma (S/m):",
            sign,
            d,
            conductivity,
        )
