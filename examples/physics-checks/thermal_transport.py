"""合成的 HNEMD 谱、配对统计和张量模型。无参数时运行全部演示。"""

import argparse

import numpy as np
from scipy.integrate import trapezoid
from scipy.stats import ttest_1samp

# 教学输入：步长 1 fs，每 4 步采样一次，沿 z 施场并测 z 分量。
NC, NW, OMEGA_MAX = 500, 800, 80.0
DT = 0.004  # ps
EV_PER_PS_ANGSTROM = 1602.176634  # W/m


def cosine_spectrum(time, windowed, omega):
    dt = time[1] - time[0]
    return 2 * dt * (np.cos(np.outer(omega, time)) * windowed).sum(axis=1)


def synthetic_block(nc=NC):
    time = np.arange(1 - nc, nc) * DT
    omega = np.arange(1, NW + 1) * OMEGA_MAX / NW
    signal = 1.4 * np.cos(2 * np.pi * 2 * time) + 0.6 * np.cos(2 * np.pi * 5 * time)
    window = 0.5 * (1 + np.cos(np.pi * time / (nc * DT)))
    k = signal * np.exp(-((time / 0.65) ** 2)) * window
    spectral = cosine_spectrum(time, k, omega)
    both = np.r_[k, spectral]
    # 仅为练习三列格式，将信号按固定比例拆分。
    return np.column_stack((np.r_[time, omega], 0.7 * both, 0.3 * both))


def spectrum(block, volume, temperature, field, nc=NC):
    """只接受文中网格的单个全体系数据块。V 用 Å³，T 用 K，F 用 Å⁻¹。"""
    if block.shape != (2 * nc - 1 + NW, 3) or not np.isfinite(block).all():
        raise ValueError("需要一个完整的三列 shc.out 数据块")
    if (
        not np.isfinite([volume, temperature, field]).all()
        or min(volume, temperature) <= 0
        or field == 0
    ):
        raise ValueError("请检查体积、温度和非零驱动场")
    corr, flux = np.split(block, [2 * nc - 1])
    if not np.allclose(corr[:, 0], np.arange(1 - nc, nc) * DT):
        raise ValueError("时间网格与文中的步长或采样间隔不同")
    if not np.allclose(flux[:, 0], np.arange(1, NW + 1) * OMEGA_MAX / NW):
        raise ValueError("角频率网格不匹配")
    # GPUMD v5.9.1 写出的 K 已经乘窗，可用余弦变换补 ω=0 一点。
    k = corr[:, 1:].sum(axis=1)
    j = np.r_[2 * DT * k.sum(), flux[:, 1:].sum(axis=1)]
    frequency = np.r_[0, flux[:, 0]] / (2 * np.pi)
    scale = EV_PER_PS_ANGSTROM / (volume * temperature * field)
    return frequency, j * scale, k[nc - 1] * scale


def holm(p):
    order = np.argsort(p)
    adjusted = np.empty_like(p, dtype=float)
    adjusted[order] = np.minimum(
        1, np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1))
    )
    return adjusted


def paired_bands():
    # 行：独立的配对实验；列：预先划定的三个频带。数值是四个条件的差中差。
    differences = np.array(
        [
            [0.00, -0.08, 0.03],
            [0.04, 0.02, -0.03],
            [0.08, -0.10, 0.06],
            [0.12, 0.06, -0.02],
            [0.16, 0.04, 0.04],
            [0.20, -0.04, -0.01],
        ]
    )
    tests = ttest_1samp(differences, 0, axis=0)
    return differences, tests.confidence_interval(), tests.pvalue, holm(tests.pvalue)


def tensor(angle):
    # 两组沿主轴传播的模式。热容密度（含权重）、速度和寿命均按 SI 制。
    v = np.diag([3000.0, 2000.0])
    weights = np.array([1e6, 1e6]) * np.array([2e-12, 1.5e-12])
    principal = v.T @ np.diag(weights) @ v
    c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
    rotation = np.array([[c, -s], [s, c]])
    return rotation @ principal @ rotation.T


def main():
    parser = argparse.ArgumentParser(
        description="核对文中 z 方向单段 GPUMD v5.9.1 示例网格"
    )
    parser.add_argument("--shc")
    parser.add_argument("--kappa")
    parser.add_argument("--volume", type=float, help="Å³")
    parser.add_argument("--temperature", type=float, help="K")
    parser.add_argument("--field", type=float, help="Å⁻¹，带符号")
    args = parser.parse_args()
    if any(value is not None for value in vars(args).values()):
        if any(value is None for value in vars(args).values()):
            parser.error("读取真实输出时必须提供全部五个参数")
        f, y, k0 = spectrum(
            np.loadtxt(args.shc), args.volume, args.temperature, args.field
        )
        kappa = np.loadtxt(args.kappa, ndmin=2)
        if kappa.shape != (1000, 5) or not np.isfinite(kappa).all():
            raise ValueError("需要文中单次生产段的 1000 行、五列 kappa.out")
        print(
            "SHC integral, K(0) scaled, HNEMD mean (W/m/K):",
            trapezoid(y, f),
            k0,
            # GPUMD 5.9.1 用场的模长归一化，负 z 驱动时第 5 列反号。
            np.sign(args.field) * kappa[:, 4].mean(),
        )
        return
    for nc in (250, 500):
        f, y, k0 = spectrum(synthetic_block(nc), 100000, 300, 0.0001, nc)
        print(
            "Nc, peak (THz), integral, scaled K(0):",
            nc,
            f[y.argmax()],
            trapezoid(y, f),
            k0,
        )
    diff, ci, p, adjusted = paired_bands()
    print("paired means, CI low, CI high, p, Holm p:")
    print(np.column_stack([diff.mean(axis=0), ci.low, ci.high, p, adjusted]))
    for angle in [0, 45, 90]:
        print("degrees, tensor (W/m/K):", angle, tensor(angle))


if __name__ == "__main__":
    main()
