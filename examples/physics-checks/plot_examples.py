"""从教学公式重新生成 PNG。标签使用数学符号和英文，不依赖中文字体。"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from electrolyte import adsorption, diffusion, walks
from electronic_states import (
    bands,
    dimer_energy,
    gaussian_dos,
    hopping_fit,
    ordered_lattice,
    state_metrics,
)
from fit_potential import barrier_errors, bond, fit_models, reference
from lattice_response import force_column, profile, wall_positions
from matplotlib.colors import PowerNorm
from thermal_transport import paired_bands, spectrum, synthetic_block, tensor

BLUE, ORANGE, GREEN, INK = "#1261A0", "#C55009", "#00816D", "#173049"
plt.rcParams.update(
    {
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": INK,
        "text.color": INK,
        "axes.edgecolor": "#8394A8",
        "xtick.color": INK,
        "ytick.color": INK,
        "lines.linewidth": 2,
        "legend.frameon": False,
        "legend.fontsize": 9,
        "figure.dpi": 100,
    }
)


def panel(n=1, height=2.9):
    fig, ax = plt.subplots(1, n, figsize=(7.2, height), layout="constrained")
    for a in fig.axes:
        a.set_axisbelow(True)
        a.grid(axis="y", color="#E1E9F0", linewidth=0.7)
    return fig, ax


def levels():
    fig, (a, b) = panel(2)
    angles = [0, 30, 90]
    for i, angle in enumerate(angles):
        e, p, pr = state_metrics(angle)
        a.hlines(e, i - 0.27, i + 0.27, color=[BLUE, INK], lw=3)
        b.bar(i, p[0], color=BLUE, width=0.58, label="A" if i == 0 else None)
        b.bar(
            i,
            p[1],
            color=ORANGE,
            width=0.58,
            bottom=p[0],
            label="B" if i == 0 else None,
        )
        b.text(i, 1.05, f"{pr:.2f}", ha="center")
    a.set(ylabel="Energy (eV)", ylim=(-1.25, 1.65), yticks=[-0.8, 0, 1.2])
    b.set(ylabel="Lower-state weight", ylim=(0, 1.38), yticks=[0, 0.25, 0.5, 0.75, 1])
    b.legend(loc="upper left", ncol=2, handlelength=1)
    b.text(0.95, 0.92, "PR/N", ha="right", transform=b.transAxes)
    for ax in (a, b):
        ax.set_xticks(range(3), ["0°", "30°", "90°"])
        ax.set_xlabel("Mixing angle")
    return fig


def band_plot():
    fig, (a, b) = panel(2)
    q, e = bands()
    grid, dos = gaussian_dos(e)
    for values, color in zip(e.T, (BLUE, ORANGE)):
        a.plot(q / np.pi, values, color=color)
    b.fill_betweenx(grid, 0, dos, color=BLUE, alpha=0.18)
    b.plot(dos, grid, color=BLUE)
    for ax in (a, b):
        ax.axhspan(-0.1, 0.5, color=GREEN, alpha=0.10)
        ax.set_ylim(-1.6, 2.7)
    a.set(xlabel=r"$ka/\pi$", ylabel="Energy (eV)")
    b.set(xlabel=r"DOS (states cell$^{-1}$ eV$^{-1}$)", xlim=(0, None))
    b.text(
        0.9, 0.2, "0.60 eV", va="center", ha="right", transform=b.get_yaxis_transform()
    )
    return fig


def extrapolation():
    fig, (a, b) = panel(2)
    x, y = hopping_fit(np.linspace(-0.12, 0.25, 200))
    train, yt = hopping_fit(np.linspace(-0.12, 0.12, 7))
    a.scatter(train, yt["target"], s=18, color=INK, label="Training", zorder=3)
    for key, color, ls in [
        ("direct", BLUE, "-"),
        ("steep", ORANGE, "--"),
        ("prior", GREEN, "-."),
    ]:
        a.plot(x, y[key], color=color, ls=ls, label=key.capitalize())
        b.plot(x, y[key] - y["target"], color=color, ls=ls)
    a.legend(loc="lower right")
    for ax in (a, b):
        ax.axvspan(-0.12, 0.12, color=BLUE, alpha=0.07)
        ax.set_xlabel(r"Bond extension ($\mathrm{\AA}$)")
    a.set_ylabel("Hopping (eV)")
    b.set_ylabel("Prediction − target (eV)")
    return fig


def sampling():
    fig, (a, b) = panel(2)
    counts = np.arange(1, 101)
    values = np.array([[row[1:] for row in barrier_errors(n)] for n in counts])
    for i, color, ls in [(0, BLUE, "-"), (1, ORANGE, "--")]:
        a.plot(
            counts, values[:, i, 0] * 1000, color=color, ls=ls, label="Model " + "AB"[i]
        )
        b.plot(counts, values[:, i, 2] * 1000, color=color, ls=ls)
    for ax in (a, b):
        ax.set_xlabel("Bulk samples (5 path samples fixed)")
        ax.set_xlim(0, 100)
        ax.axvline(95, color=INK, lw=1, ls=":")
        ax.text(
            92, 0.5, "n = 95", ha="right", va="center",
            transform=ax.get_xaxis_transform(),
        )
    a.set_ylabel("Energy RMSE (meV/cell)")
    a.legend()
    b.set_ylabel("Barrier error (meV)")
    b.set_ylim(-140, 10)
    return fig


def transfer():
    fig, (a, b) = panel(2)
    x = np.linspace(-0.15, 0.5, 301)
    force = reference(x)[1]
    a.plot(x, force, color=INK, lw=3, label="Reference")
    for (label, params), color, ls in zip(
        fit_models().items(), (ORANGE, BLUE, GREEN), (":", "--", "-.")
    ):
        y = bond(x, params)[1]
        a.plot(x, y, color=color, ls=ls, label=label.capitalize())
        b.plot(x, abs(y - force), color=color, ls=ls)
    for ax in (a, b):
        ax.axvspan(-0.15, 0.15, color=BLUE, alpha=0.08)
        ax.set_xlabel(r"Bond extension ($\mathrm{\AA}$)")
    a.set_ylabel(r"Force (eV/$\mathrm{\AA}$)")
    a.legend(loc="upper right")
    b.set_ylabel(r"Absolute force error (eV/$\mathrm{\AA}$)")
    b.text(0, 0.92, "Fit range", ha="center", transform=b.get_xaxis_transform())
    return fig


def spectral():
    fig, ax = panel()
    for nc, color, ls in [(250, ORANGE, "--"), (500, BLUE, "-")]:
        f, y, _ = spectrum(synthetic_block(nc), 100000, 300, 0.0001, nc)
        ax.plot(f, y, color=color, ls=ls, label=rf"$N_c={nc}$")
    ax.set(
        xlim=(0, 8),
        xlabel="Frequency (THz)",
        ylabel=r"$\kappa(f)$ (W m$^{-1}$ K$^{-1}$ THz$^{-1}$)",
    )
    ax.legend()
    return fig


def intervals():
    fig, ax = panel(height=2.4)
    d, ci, _, _ = paired_bands()
    ax.axvline(0, color=INK, ls=":", lw=1)
    for i, row in enumerate(d.T):
        ax.scatter(row, np.full(len(row), i + 0.13), c=BLUE, s=18)
        ax.hlines(i - 0.12, ci.low[i], ci.high[i], color=ORANGE, lw=2.5)
        ax.scatter(row.mean(), i - 0.12, c=ORANGE, marker="D", zorder=3)
    ax.set_yticks([0, 1, 2], ["Band 1", "Band 2", "Band 3"])
    ax.set(ylim=(2.5, -0.45), xlabel=r"Paired contrast (W m$^{-1}$ K$^{-1}$)")
    return fig


def peierls():
    fig, (a, b) = panel(2)
    u = np.linspace(-0.25, 0.25, 151)
    el, elastic = np.array([dimer_energy(x) for x in u]).T
    el -= dimer_energy(0)[0]
    a.plot(u, el, color=BLUE, label="Occupied band")
    a.plot(u, elastic, color=ORANGE, ls="--", label="Elastic")
    a.legend(loc="upper center")
    b.axhline(0, color=INK, ls=":", lw=1)
    b.plot(u, 1000 * (el + elastic), color=GREEN, label="Total")
    b.legend()
    for ax in (a, b):
        ax.set_xlabel(r"Bond alternation $u$ ($\mathrm{\AA}$)")
    a.set_ylabel(r"$\Delta E$ (eV/cell)")
    b.set_ylabel(r"$\Delta E$ (meV/cell)")
    return fig


def shells():
    fig, ax = panel()
    for n, marker, color in [(24, "o", BLUE), (10, "s", ORANGE)]:
        r = np.arange(1, min(9, n // 2 + 1))
        ax.semilogy(
            r,
            abs(force_column(n, 0.01)[r]),
            color=color,
            marker=marker,
            markerfacecolor="white",
            ls="--" if n == 10 else "-",
            label=f"{n} sites",
        )
    ax.set(
        xlabel="Neighbor shell",
        ylabel=r"$|\Phi_{r0}|$ (eV/$\mathrm{\AA}^2$)",
        xticks=range(1, 9),
    )
    ax.legend()
    return fig


def walls():
    fig, axs = plt.subplots(3, 1, figsize=(7.2, 4.1), layout="constrained", sharex=True)
    scenarios = [("Initial", 12.5, 12), ("Shifted", 25.5, 12), ("Expanded", 25.5, 16)]
    for ax, (label, left, width) in zip(axs, scenarios):
        p = profile(left, width)
        x1, x2, w = wall_positions(p)
        y = np.r_[p, p[0]]
        ax.axhline(0, color=INK, lw=0.8)
        ax.fill_between(
            np.arange(33), 0, y, where=y > 0, interpolate=True, color=ORANGE, alpha=0.2
        )
        ax.plot(y, color=BLUE, lw=1.6, marker=".", ms=4)
        ax.scatter([x1, x2], [0, 0], color=ORANGE, zorder=3)
        ax.set(xlim=(0, 32), ylim=(-1.25, 1.25), ylabel=r"$p_z$", yticks=[-1, 0, 1])
        ax.text(1.02, 0.64, label, transform=ax.transAxes, va="center", weight="bold")
        ax.text(1.02, 0.32, rf"$w_+={w:.2f}$", transform=ax.transAxes, va="center")
    axs[-1].set(xticks=range(0, 33, 4), xlabel="Layer index (32 repeats 0)")
    return fig


def anisotropy():
    fig, ax = panel()
    angles = np.arange(0, 181)
    values = np.array([tensor(x) for x in angles])
    ax.plot(angles, values[:, 0, 0], color=BLUE, label=r"$\kappa_{xx}$")
    ax.plot(angles, values[:, 1, 1], color=GREEN, ls="--", label=r"$\kappa_{yy}$")
    ax.plot(angles, values[:, 0, 1], color=ORANGE, ls="-.", label=r"$\kappa_{xy}$")
    ax.set(
        xlabel="Rotation of principal axes (degrees)",
        ylabel=r"W m$^{-1}$ K$^{-1}$",
        xticks=[0, 45, 90, 135, 180],
        yticks=[-6, 0, 6, 12, 18],
        xlim=(0, 180),
    )
    ax.legend(ncol=3, loc="lower left")
    return fig


def localization():
    fig, axs = plt.subplots(2, 3, figsize=(7.2, 2.9), layout="constrained")
    for j, (patch, depth) in enumerate([(True, 0), (False, 0), (False, 0.5)]):
        mask, _, p, pr = ordered_lattice(patch, depth)
        axs[0, j].set_title(["Island", "Ribbon", "Ribbon + trap"][j], fontsize=10)
        axs[0, j].imshow(mask, cmap="Blues", vmin=0, vmax=1.3)
        if depth:
            axs[0, j].scatter(3, 1, color="white", marker="*", s=45)
        mesh = axs[1, j].imshow(p, cmap="magma", norm=PowerNorm(0.5, vmin=0, vmax=0.85))
        axs[1, j].set_xlabel(f"PR = {pr:.2f}")
    for ax in axs.flat:
        ax.set(xticks=[], yticks=[])
    axs[0, 0].set_ylabel("Sites")
    axs[1, 0].set_ylabel("Weight")
    fig.colorbar(mesh, ax=axs, ticks=[0, 0.1, 0.4, 0.8], label="Probability")
    return fig


def water():
    fig, ax = panel()
    half = 0.21
    ax.hlines(0, -half, half, color=INK, lw=2.6)
    for (label, mol, product, _), color in zip(adsorption(), (BLUE, ORANGE)):
        ax.hlines(
            [mol, product],
            [1 - half, 2 - half],
            [1 + half, 2 + half],
            color=color,
            lw=2.6,
            label=label.capitalize(),
        )
        ax.plot([half, 1 - half], [0, mol], "--", color=color, lw=1.3)
        ax.plot([1 + half, 2 - half], [mol, product], "--", color=color, lw=1.3)
    ax.set_ylim(-1.1, 0.1)
    ax.set(
        xticks=[0, 1, 2],
        xticklabels=["Slab + gas", "Molecular", "Dissociated"],
        ylabel="Relative energy (eV)",
    )
    ax.legend()
    return fig


def ions():
    fig, (a, b) = panel(2)
    t, path = walks()
    for sign, name, color in [(1, "Parallel", BLUE), (-1, "Opposite", ORANGE)]:
        msd, collective, _, _ = diffusion(t, path, sign * path)
        b.plot(t, collective, color=color, label=name)
    a.plot(t, msd, color=GREEN, label="Both cases")
    for ax in (a, b):
        ax.axvspan(10, 100, color=BLUE, alpha=0.07)
        ax.text(55, 55, "Fit window", color=BLUE, fontsize=9, ha="center")
        ax.set(xlabel="Time (ps)", ylim=(-4, 85))
        ax.legend(loc="upper left")
    a.set_ylabel(r"Tracer MSD ($\mathrm{\AA}^2$)")
    b.set_ylabel(r"Collective MSD per ion ($\mathrm{\AA}^2$)")
    return fig


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for make in [
        levels,
        band_plot,
        extrapolation,
        transfer,
        sampling,
        spectral,
        intervals,
        peierls,
        shells,
        walls,
        anisotropy,
        localization,
        water,
        ions,
    ]:
        figure = make()
        figure.savefig(args.output / (make.__name__ + ".png"), dpi=300)
        plt.close(figure)
