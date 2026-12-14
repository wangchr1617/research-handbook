"""双轨道态、非正交周期链、跃迁拟合、二聚化能量与周期方格局域化。

混合角用度，波矢以无量纲 ka 表示，键长变化用 Å。能级与跃迁用 eV，
二聚化能量按双原子胞计（eV/cell），DOS 为每胞每 eV 的态数。
位点权重、参与率和重叠矩阵元均无量纲。
"""

import json
from pathlib import Path

import numpy as np
from scipy.integrate import trapezoid
from scipy.linalg import eigh

SSH = Path(__file__).resolve().parents[1] / "machine-learning/atomistic-models/ssh.json"


def state_metrics(angle):
    """在固定的两个正交位点轨道上旋转低能态。"""
    x = np.deg2rad(angle)
    u = np.array([[np.cos(x), -np.sin(x)], [np.sin(x), np.cos(x)]])
    h = u @ np.diag([-0.8, 1.2]) @ u.T
    e, c = eigh(h)
    p = abs(c[:, 0]) ** 2
    return e, p, 1 / (len(p) * (p @ p))


def bands(nk=400):
    """读取已有 SSH 算例的跃迁，另外引入最近邻重叠。"""
    if not isinstance(nk, (int, np.integer)) or nk < 2 or nk % 2:
        raise ValueError("nk 必须为正偶数，使 [-π, π) 网格同时包含区边界和 Γ 点")
    config = json.loads(SSH.read_text(encoding="utf-8"))
    e0, t1, t2 = (config[key] for key in ("onsite_eV", "t1_eV", "t2_eV"))
    h0 = np.array([[e0, t1], [t1, e0]])
    h1 = np.array([[0, 0], [t2, 0]])
    s0 = np.array([[1, 0.1], [0.1, 1]])
    s1 = np.array([[0, 0], [0.1, 0]])
    q = np.linspace(-np.pi, np.pi, nk, endpoint=False)
    energies = []
    for x in q:
        z = np.exp(1j * x)
        h = h0 + z * h1 + z.conjugate() * h1.conj().T
        s = s0 + z * s1 + z.conjugate() * s1.conj().T
        assert np.allclose(h, h.conj().T) and np.allclose(s, s.conj().T)
        assert np.linalg.eigvalsh(s).min() > 0
        e, c = eigh(h, s)
        assert np.allclose(c.conj().T @ s @ c, np.eye(2))
        assert np.allclose(h @ c, (s @ c) * e)
        energies.append(e)
    return q, np.array(energies)


def gaussian_dos(energies, sigma=0.04):
    grid = np.linspace(-2, 3, 2001)
    x = (grid[:, None] - energies.ravel()) / sigma
    dos = np.exp(-0.5 * x**2).sum(axis=1) / (len(energies) * np.sqrt(2 * np.pi) * sigma)
    return grid, dos


def hopping_fit(test=None):
    """用相同的线性拟合器比较两个基线，输出独立几何上的跃迁。"""
    train = np.linspace(-0.12, 0.12, 7)
    if test is None:
        test = np.array([0.15, 0.20, 0.25])

    def target(x):
        return -np.exp(-2 * x) + 0.04 + 0.1 * x

    result = {"target": target(test)}
    for name, baseline in [
        ("direct", lambda x: np.zeros_like(x)),
        ("prior", lambda x: -np.exp(-2 * x)),
        ("steep", lambda x: -np.exp(-4 * x)),
    ]:
        coeff = np.polyfit(train, target(train) - baseline(train), deg=1)
        result[name] = baseline(test) + np.polyval(coeff, test)
    return test, result


def dimer_energy(u, nk=2000):
    """半填充、含两重自旋的下带能量和弹性能，每双原子胞。"""
    q = np.linspace(-np.pi, np.pi, nk, endpoint=False)
    t1, t2 = 1 + 2 * u, 1 - 2 * u
    electronic = -2 * np.mean(abs(t1 + t2 * np.exp(-1j * q)))
    return electronic, 0.5 * 18 * u**2


def winds_x(marked):
    """沿四邻接边累积展开的 x 坐标。同一格点出现两个坐标就有绕 x 的环。"""
    ny, nx = marked.shape
    unwrapped = {}
    for start in zip(*np.nonzero(marked)):
        if start in unwrapped:
            continue
        unwrapped[start] = start[1]
        stack = [start]
        while stack:
            y, x = stack.pop()
            for dy, dx in [(0, 1), (0, -1), (-1, 0), (1, 0)]:
                point = ((y + dy) % ny, (x + dx) % nx)
                if not marked[point]:
                    continue
                new_x = unwrapped[y, x] + dx
                if point not in unwrapped:
                    unwrapped[point] = new_x
                    stack.append(point)
                elif new_x != unwrapped[point]:
                    return True
    return False


def ordered_lattice(patch=False, defect=0.0):
    """8×4 周期方格。标记同样多的位点，比较最低态的空间权重。"""
    ny, nx = 4, 8
    marked = np.zeros((ny, nx), dtype=bool)
    if patch:
        marked[1:3, 2:6] = True
    else:
        marked[1, :] = True
    onsite = np.where(marked, -1.0, 0.0)
    onsite[1, 3] -= defect
    h = np.diag(onsite.ravel())
    for y, x in np.ndindex(ny, nx):
        i = y * nx + x
        for j in (y * nx + (x + 1) % nx, ((y + 1) % ny) * nx + x):
            h[i, j] = h[j, i] = -0.15
    e, c = eigh(h)
    p = abs(c[:, 0]) ** 2
    return marked, e[0], p.reshape(marked.shape), 1 / (p @ p)


if __name__ == "__main__":
    for angle in (0, 30, 90):
        print("angle, levels, site weights, PR/N:", angle, *state_metrics(angle))
    q, e = bands()
    grid, dos = gaussian_dos(e)
    print("Gamma, edge, states per cell:", e[len(e) // 2], e[0], trapezoid(dos, grid))
    x, fits = hopping_fit()
    for label, t in fits.items():
        print(label, t, "MAE (eV)", np.mean(abs(t - fits["target"])))
    for u in (0, 0.05, 0.10, 0.15, 0.20):
        el, spring = dimer_energy(u)
        change = el - dimer_energy(0)[0]
        print(
            "u (Å), electronic change, elastic, total change (eV/cell):",
            u,
            change,
            spring,
            change + spring,
        )
    for patch, depth in [(True, 0), (False, 0), (False, 0.5)]:
        mask, level, p, pr = ordered_lattice(patch, depth)
        print(
            "fraction, winds x, E, max weight, PR, PR/N:",
            mask.mean(),
            winds_x(mask),
            level,
            p.max(),
            pr,
            pr / p.size,
        )
