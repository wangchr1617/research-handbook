"""单键微调和迁移势垒两个独立教学实验。长度 Å，能量 eV。"""

import numpy as np
from scipy.optimize import least_squares


def bond(x, parameters):
    """非线性特征由 a 控制，读出为 c + D * feature。"""
    c, depth, a = parameters
    z = np.exp(-a * x)
    return c + depth * (1 - z) ** 2, -2 * depth * a * z * (1 - z)


def reference(x):
    e, f = bond(x, (0.08, 1.3, 1.9))
    return e + 0.6 * x**4, f - 2.4 * x**3


def fit_models():
    train = np.linspace(-0.15, 0.15, 7)
    e, f = reference(train)
    start = np.array([0.0, 1.0, 1.5])

    def residual(p):
        params = np.r_[p, start[len(p) :]]
        pred_e, pred_f = bond(train, params)
        return np.r_[(pred_e - e) / 0.01, (pred_f - f) / 0.1]

    models = {"initial": start}
    for label, count in (("frozen", 2), ("full", 3)):
        result = least_squares(
            residual, start[:count], bounds=([-np.inf, 0, 0][:count], np.inf)
        )
        if not result.success:
            raise RuntimeError(result.message)
        models[label] = np.r_[result.x, start[count:]]
    return models


def check_models():
    for label, p in fit_models().items():
        print(label, "c,D,a =", p)
        for name, x in [
            ("dev", np.array([-0.125, -0.025, 0.075, 0.125])),
            ("stretch", np.array([0.3, 0.4, 0.5])),
        ]:
            e, f = reference(x)
            pred_e, pred_f = bond(x, p)
            print(
                name,
                "MAE (eV, eV/Å):",
                np.mean(abs(e - pred_e)),
                np.mean(abs(f - pred_f)),
            )


def bulk_errors(n_bulk, amplitude):
    """体相总能误差（eV/胞）逐个变号，奇数个构型时多一个正号。"""
    return amplitude * np.where(np.arange(n_bulk) % 2 == 0, 1.0, -1.0)


def barrier_errors(n_bulk=95):
    """在相同的体相与路径构型上计算整体误差和势垒。"""
    s = np.linspace(0, 1, 5)
    reference_path = 0.40 * np.sin(np.pi * s) ** 2
    for label, bulk_error, height in (("A", 0.002, 0.28), ("B", 0.022, 0.39)):
        path = height * np.sin(np.pi * s) ** 2
        bulk = bulk_errors(n_bulk, bulk_error)
        errors = np.r_[bulk, path - reference_path]
        yield label, np.sqrt(np.mean(errors**2)), path.max() - path[0], height - 0.40


if __name__ == "__main__":
    check_models()
    for row in barrier_errors():
        print("model, RMSE, barrier, barrier error (eV):", *row)
