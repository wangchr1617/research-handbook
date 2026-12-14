"""运行方法见本目录 README。除脚本间对照外，检查能量、单位和对称性的解析极限。"""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import electrolyte
import electronic_states as states
import fit_potential as fit
import lattice_response as lattice
import numpy as np
import thermal_transport as heat
from scipy.integrate import trapezoid


class ElectronicTests(unittest.TestCase):
    def test_same_spectrum_swapped_sites(self):
        start, p, first = states.state_metrics(0)
        end, q, last = states.state_metrics(90)
        np.testing.assert_allclose(start, end)
        np.testing.assert_allclose(p, q[::-1], atol=1e-14)
        self.assertAlmostEqual(first, last)
        self.assertAlmostEqual(states.state_metrics(30)[2], 0.8)

    def test_generalized_bands(self):
        q, e = states.bands()
        np.testing.assert_allclose(e[len(q) // 2], [-1.25, 2.375])
        np.testing.assert_allclose(e[0], [-0.1, 0.5])
        self.assertAlmostEqual(e[:, 1].min() - e[:, 0].max(), 0.6)
        grid, dos = states.gaussian_dos(e)
        self.assertAlmostEqual(trapezoid(dos, grid), 2.0)

    def test_bands_require_even_grid_with_gamma(self):
        for nk in (0, -2, 3):
            with self.subTest(nk=nk), self.assertRaises(ValueError):
                states.bands(nk)
        q, _ = states.bands(6)
        self.assertAlmostEqual(q[len(q) // 2], 0)

    def test_residual_can_be_worse(self):
        _, fits = states.hopping_fit()

        def mae(key):
            return abs(fits[key] - fits["target"]).mean()

        self.assertLess(mae("prior"), 1e-12)
        self.assertLess(mae("direct"), mae("steep"))

    def test_peierls(self):
        for u in (0.05, 0.15, 0.2):
            np.testing.assert_allclose(states.dimer_energy(u), states.dimer_energy(-u))
        self.assertLess(sum(states.dimer_energy(0.15)), sum(states.dimer_energy(0.2)))
        self.assertAlmostEqual(states.dimer_energy(0)[0], -8 / np.pi, places=5)

    def test_crossing_is_not_winding(self):
        patch = states.ordered_lattice(patch=True)[0]
        stripe = states.ordered_lattice()[0]
        self.assertFalse(states.winds_x(patch))
        self.assertFalse(states.winds_x(np.roll(patch, 4, axis=1)))
        self.assertTrue(states.winds_x(stripe))
        self.assertFalse(states.winds_x(stripe.T))

    def test_localization(self):
        stripe, _, p, pr = states.ordered_lattice()
        trap, _, q, reduced = states.ordered_lattice(defect=0.5)
        np.testing.assert_array_equal(stripe, trap)
        self.assertEqual(stripe.sum(), 8)
        self.assertAlmostEqual(p.sum(), 1)
        self.assertAlmostEqual(q.sum(), 1)
        self.assertGreater(q[1, 3], 0.8)
        self.assertLess(reduced, pr)


class PotentialTests(unittest.TestCase):
    def test_force_is_negative_gradient(self):
        x = np.array([-0.1, 0.05, 0.4])
        h = 1e-6
        for energy in [fit.reference, lambda u: fit.bond(u, (0.2, 1.2, 1.5))]:
            force = (energy(x - h)[0] - energy(x + h)[0]) / (2 * h)
            np.testing.assert_allclose(energy(x)[1], force, atol=1e-8)

    def test_freezing(self):
        models = fit.fit_models()
        self.assertEqual(models["frozen"][2], models["initial"][2])
        self.assertAlmostEqual(models["full"][2], 1.8934, places=4)

    def test_changing_sample_weights(self):
        small = list(fit.barrier_errors(5))
        large = list(fit.barrier_errors(95))
        self.assertGreater(small[0][1], small[1][1])
        for before, after in zip(small, large):
            self.assertEqual(before[2:], after[2:])

    def test_alternating_bulk_errors(self):
        for amplitude in (0.002, 0.022):
            with self.subTest(amplitude=amplitude):
                errors = fit.bulk_errors(95, amplitude)
                np.testing.assert_array_equal(errors[::2], np.full(48, amplitude))
                np.testing.assert_array_equal(errors[1::2], np.full(47, -amplitude))

    def test_barrier_ranking(self):
        a, b = fit.barrier_errors()
        self.assertAlmostEqual(a[1], 0.014825653442597396, places=13)
        self.assertAlmostEqual(b[1], 0.021477895613863103, places=13)
        self.assertLess(a[1], b[1])
        self.assertGreater(abs(a[3]), abs(b[3]))

    def test_bulk_count_crossover(self):
        a44, b44 = fit.barrier_errors(44)
        a45, b45 = fit.barrier_errors(45)
        self.assertGreater(a44[1], b44[1])
        self.assertLess(a45[1], b45[1])
        self.assertEqual(a44[2:], a45[2:])
        self.assertEqual(b44[2:], b45[2:])


class HeatTests(unittest.TestCase):
    def test_spectral_units(self):
        for n in (250, 500):
            f, y, k0 = heat.spectrum(heat.synthetic_block(n), 100000, 300, 1e-4, n)
            self.assertAlmostEqual(k0, 1.068117756)
            self.assertAlmostEqual(f[-1], 80 / (2 * np.pi))
            self.assertAlmostEqual(trapezoid(y, f), k0, places=6)
            self.assertAlmostEqual(f[y.argmax()], 2.0, delta=0.01)

    def test_reject_wrong_grid_or_missing_rows(self):
        block = heat.synthetic_block()
        for broken in [block[:-1], np.vstack([block, block]), block[::-1]]:
            with self.assertRaises(ValueError):
                heat.spectrum(broken, 100000, 300, 1e-4)
        with self.assertRaises(ValueError):
            heat.spectrum(block, 100000, 300, 0)

    def test_file_input_and_repeated_kappa(self):
        with tempfile.TemporaryDirectory() as folder:
            shc, kappa = (Path(folder) / name for name in ("shc.out", "kappa.out"))
            np.savetxt(shc, heat.synthetic_block(), header="test signal", fmt="%g")
            a = np.zeros((1000, 5))
            a[:, 4] = 1.25
            np.savetxt(kappa, a)
            args = [
                "thermal_transport.py",
                "--shc",
                str(shc),
                "--kappa",
                str(kappa),
                "--volume",
                "100000",
                "--temperature",
                "300",
                "--field",
                "0.0001",
            ]
            with patch.object(sys, "argv", args), redirect_stdout(io.StringIO()) as out:
                heat.main()
                numbers = [float(x) for x in out.getvalue().split()[-3:]]
                np.testing.assert_allclose(
                    numbers, [1.068117756, 1.068117756, 1.25], rtol=1e-5
                )
                np.savetxt(kappa, np.vstack([a, a]))
                with self.assertRaises(ValueError):
                    heat.main()

    def test_negative_field_file_input(self):
        with tempfile.TemporaryDirectory() as folder:
            shc, kappa = (Path(folder) / name for name in ("shc.out", "kappa.out"))
            data = heat.synthetic_block()
            # 反转信号，时间和频率网格不随驱动方向改变。
            data[:, 1:] *= -1
            np.savetxt(shc, data, fmt="%g")
            conductivity = np.zeros((1000, 5))
            conductivity[:, 4] = -1.068117756
            np.savetxt(kappa, conductivity)
            args = [
                "thermal_transport.py",
                "--shc",
                str(shc),
                "--kappa",
                str(kappa),
                "--volume",
                "100000",
                "--temperature",
                "300",
                "--field",
                "-0.0001",
            ]
            with patch.object(sys, "argv", args), redirect_stdout(io.StringIO()) as out:
                heat.main()
            values = np.array(out.getvalue().split()[-3:], dtype=float)
            self.assertTrue(np.all(values > 0))
            np.testing.assert_allclose(values, [1.068117756] * 3, rtol=1e-5)

    def test_holm(self):
        np.testing.assert_allclose(
            heat.holm(np.array([0.5, 0.02, 0.025, 0.9])), [1, 0.08, 0.08, 1]
        )
        _, ci, raw, adjusted = heat.paired_bands()
        self.assertGreater(ci.low[0], 0)
        self.assertLess(raw.min(), 0.05)
        self.assertGreater(adjusted.min(), 0.05)

    def test_rotation(self):
        np.testing.assert_allclose(heat.tensor(45), [[12, 6], [6, 12]])
        np.testing.assert_allclose(np.linalg.eigvalsh(heat.tensor(27)), [6, 18])


class MaterialTests(unittest.TestCase):
    def test_images_and_step(self):
        a, b = [lattice.force_column(n, 0.01) for n in [10, 24]]
        self.assertAlmostEqual(a[4], -4 / 4**3 - 4 / 6**3)
        self.assertAlmostEqual(b[4], -4 / 4**3)
        for col in [a, b]:
            self.assertAlmostEqual(col.sum(), 0)
        self.assertAlmostEqual(b[1] + 4, 4 * (lattice.force_column(24, 0.005)[1] + 4))

    def test_periodic_walls(self):
        p = lattice.profile(12.5, 12)
        width = lattice.wall_positions(p)[2]
        for shift in range(len(p)):
            self.assertAlmostEqual(lattice.wall_positions(np.roll(p, shift))[2], width)
        self.assertAlmostEqual(lattice.wall_positions(np.array([0, 1, 0, -1]))[2], 2)
        for bad in [[1, 1, 1], [1, -1, 1, -1], [1, 0, 0, -1]]:
            with self.assertRaises(ValueError):
                lattice.wall_positions(np.array(bad))

    def test_wall_positions_accept_lists(self):
        self.assertEqual(lattice.wall_positions([-1, 1, 1, -1]), (0.5, 2.5, 2.0))
        for bad in (1, [], [1], [[1, -1]]):
            with self.subTest(profile=bad), self.assertRaises(ValueError):
                lattice.wall_positions(bad)

    def test_water_reference(self):
        host, sub = electrolyte.adsorption()
        for _, mol, diss, reaction in [host, sub]:
            self.assertAlmostEqual(diss - mol, reaction)
        self.assertAlmostEqual(sub[3] - host[3], 0.2)

    def test_correlated_walks(self):
        t, path = electrolyte.walks()
        for sign in [1, -1]:
            a, b, d, sigma = electrolyte.diffusion(t, path, sign * path)
            np.testing.assert_allclose(b, (1 + sign) * a)
            self.assertAlmostEqual(d[0] / 1e-10, 4.0, delta=0.4)
            self.assertAlmostEqual(sigma[0], 2.36, places=2)
            self.assertAlmostEqual(sigma[1], (1 + sign) * sigma[0])


if __name__ == "__main__":
    unittest.main()
