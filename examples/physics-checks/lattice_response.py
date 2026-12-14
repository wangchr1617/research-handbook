"""弹簧链的力常数和周期双畴壁的几何跟踪。"""

import numpy as np


def forces(n, shift):
    """位移第 0 点，弹簧延伸至第八邻居；单位 Å、eV。"""
    u = np.zeros(n)
    u[0] = shift
    f = np.zeros(n)
    for r in range(1, 9):
        extension = np.roll(u, -r) - u
        tension = 4 / r**3 * extension
        if r == 1:
            tension += 20 * extension**3
        f += tension - np.roll(tension, r)
    return f


def force_column(n, step):
    return -(forces(n, step) - forces(n, -step)) / (2 * step)


def profile(left, width, n=32):
    """周期为 n 层，正畴从 left 开始，占 width 层。"""
    phase = 2 * np.pi * (np.arange(n) - left - width / 2) / n
    return np.tanh(5 * (np.cos(phase) - np.cos(np.pi * width / n)))


def wall_positions(p):
    """在线性插值下按负到正、正到负排序，拒绝多壁和零值平台。"""
    p = np.asarray(p, dtype=float)
    if p.ndim != 1 or len(p) < 2:
        raise ValueError("层序参量须为至少含两层的一维数组")
    n = len(p)
    if not np.isfinite(p).all() or np.any((p == 0) & (np.roll(p, -1) == 0)):
        raise ValueError("请检查局域序参量是否有缺失值或连续零值")
    crossings = []
    for sign in [1, -1]:
        y = sign * p
        idx = np.flatnonzero((y < 0) & (np.roll(y, -1) >= 0))
        if len(idx) != 1:
            raise ValueError("需要一个正畴和一个负畴")
        i = idx[0]
        crossings.append((i - y[i] / (y[(i + 1) % n] - y[i])) % n)
    left, right = crossings
    return left, right, (right - left) % n


if __name__ == "__main__":
    for n, h in [(10, 0.01), (24, 0.01), (24, 0.005)]:
        column = force_column(n, h)
        print("sites, h, Phi[1:5,0], sum:", n, h, column[1:5], column.sum())
    for left, width in [(12.5, 12), (25.5, 12), (25.5, 16)]:
        print(
            "rising, falling, positive width (layers):",
            wall_positions(profile(left, width)),
        )
