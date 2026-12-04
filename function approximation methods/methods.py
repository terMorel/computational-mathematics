import numpy as np


def newton_coefficients(x, y):
    """Разделённые разности для узлов в заданном порядке."""
    coefficients = np.array(y, dtype=float, copy=True)
    for order in range(1, len(x)):
        coefficients[order:] = (
            (coefficients[order:] - coefficients[order - 1:-1])
            / (x[order:] - x[:-order])
        )
    return coefficients


def newton_value(x, coefficients, points):
    value = coefficients[-1]
    for node, coefficient in zip(x[-2::-1], coefficients[-2::-1]):
        value = coefficient + (points - node) * value
    return value


def sweep(lower, diagonal, upper, rhs):
    """Трёхдиагональная прогонка без выбора главного элемента."""
    pivots = np.array(diagonal, dtype=float, copy=True)
    solution = np.array(rhs, dtype=float, copy=True)
    for i in range(1, len(pivots)):
        factor = lower[i - 1] / pivots[i - 1]
        pivots[i] -= factor * upper[i - 1]
        solution[i] -= factor * solution[i - 1]

    solution[-1] /= pivots[-1]
    for i in range(len(pivots) - 2, -1, -1):
        solution[i] = (solution[i] - upper[i] * solution[i + 1]) / pivots[i]
    return solution


def natural_spline_moments(x, y):
    h = np.diff(x)
    moments = np.zeros_like(x, dtype=float)
    if len(x) > 2:
        slopes = np.diff(y) / h
        moments[1:-1] = sweep(
            h[1:-1], 2 * (h[:-1] + h[1:]), h[1:-1], 6 * np.diff(slopes)
        )
    return moments


def spline_value(x, y, moments, points):
    # За пределами сетки используется многочлен крайнего интервала.
    i = np.clip(np.searchsorted(x, points, side="right") - 1, 0, len(x) - 2)
    h = x[i + 1] - x[i]
    right = (points - x[i]) / h
    left = 1 - right
    return (
        left * y[i] + right * y[i + 1]
        + h**2 / 6 * (
            (left**3 - left) * moments[i]
            + (right**3 - right) * moments[i + 1]
        )
    )


def least_squares_coefficients(x, y):
    design = np.column_stack((np.ones_like(x), x, x**2))
    coefficients, _, _, _ = np.linalg.lstsq(design, y, rcond=None)
    return coefficients
