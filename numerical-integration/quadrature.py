"""Составные квадратуры на равномерном разбиении отрезка."""

from collections.abc import Callable, Sequence
from math import fsum, sqrt
from random import Random


Function = Callable[[float], float]

_outer_node = sqrt((3 + 2 * sqrt(6 / 5)) / 7)
_inner_node = sqrt((3 - 2 * sqrt(6 / 5)) / 7)
_outer_weight = (18 - sqrt(30)) / 36
_inner_weight = (18 + sqrt(30)) / 36

# Узлы и веса Гаусса — Лежандра для веса 1 на [-1, 1].
GAUSS_RULES = {
    2: ((-1 / sqrt(3), 1.0), (1 / sqrt(3), 1.0)),
    3: ((-sqrt(3 / 5), 5 / 9), (0.0, 8 / 9), (sqrt(3 / 5), 5 / 9)),
    4: (
        (-_outer_node, _outer_weight),
        (-_inner_node, _inner_weight),
        (_inner_node, _inner_weight),
        (_outer_node, _outer_weight),
    ),
}


def _step(a: float, b: float, n: int) -> float:
    if n < 1:
        raise ValueError("Число подотрезков должно быть положительным")
    return (b - a) / n


def midpoint(f: Function, a: float, b: float, n: int) -> float:
    h = _step(a, b, n)
    return h * fsum(f(a + (i + 0.5) * h) for i in range(n))


def trapezoid_samples(y: Sequence[float], h: float) -> float:
    """Трапеции по значениям в узлах равномерной сетки."""
    return h * (0.5 * (y[0] + y[-1]) + fsum(y[1:-1]))


def simpson_samples(y: Sequence[float], h: float) -> float:
    """Симпсон по значениям в узлах равномерной сетки."""
    if len(y) < 3 or len(y) % 2 == 0:
        raise ValueError("Для Симпсона нужно положительное чётное число подотрезков")
    return (h / 3) * (
        y[0] + y[-1] + 4 * fsum(y[1:-1:2]) + 2 * fsum(y[2:-1:2])
    )


def trapezoid(f: Function, a: float, b: float, n: int) -> float:
    h = _step(a, b, n)
    return trapezoid_samples([f(a + i * h) for i in range(n + 1)], h)


def simpson(f: Function, a: float, b: float, n: int) -> float:
    h = _step(a, b, n)
    return simpson_samples([f(a + i * h) for i in range(n + 1)], h)


def gauss_legendre(f: Function, a: float, b: float, n: int, nodes: int) -> float:
    h = _step(a, b, n)
    if nodes not in GAUSS_RULES:
        raise ValueError("Поддерживаются 2, 3 или 4 узла Гаусса")
    rule = GAUSS_RULES[nodes]
    half = h / 2
    return half * fsum(
        weight * f(a + (i + 0.5) * h + half * node)
        for i in range(n)
        for node, weight in rule
    )


def monte_carlo(f: Function, a: float, b: float, n: int, rng: Random) -> tuple[float, float]:
    """Равномерная выборка. Возвращает оценку интеграла и стандартную ошибку."""
    if n < 2:
        raise ValueError("Для оценки стандартной ошибки нужны хотя бы две точки")
    length = b - a
    values = [f(a + length * rng.random()) for _ in range(n)]
    mean = fsum(values) / n
    variance = fsum((y - mean) ** 2 for y in values) / (n - 1)
    return length * mean, abs(length) * sqrt(variance / n)
