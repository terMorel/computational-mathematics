"""Задача VII.9.5(а), сравнение квадратур и опыт Монте-Карло."""

from argparse import ArgumentParser
from dataclasses import dataclass
from math import factorial, fsum, sin, sqrt
from pathlib import Path
from random import Random

from quadrature import (
    gauss_legendre,
    midpoint,
    monte_carlo,
    simpson,
    simpson_samples,
    trapezoid,
    trapezoid_samples,
)


LEFT, RIGHT = 0.0, 2.0
TABLE_STEP = 0.25
TABLE_Y = (
    1.000000, 0.989616, 0.958851, 0.908852, 0.841471,
    0.759188, 0.664997, 0.562278, 0.454649,
)
PANELS = (1, 2, 4, 8, 16, 32, 64, 128, 256)
SAMPLE_SIZES = (128, 512, 2048, 8192, 32768)
SEED = 429
REPEATS = 128
REFERENCE = fsum(
    (-1) ** k * RIGHT ** (2 * k + 1) / ((2 * k + 1) * factorial(2 * k + 1))
    for k in range(20)
)


@dataclass(frozen=True)
class Result:
    method: str
    panels: int
    evaluations: int
    value: float

    @property
    def error(self) -> float:
        return abs(self.value - REFERENCE)


@dataclass(frozen=True)
class MonteCarloResult:
    size: int
    value: float
    standard_error: float
    rmse: float


def sinc(x: float) -> float:
    return sin(x) / x if x else 1.0


def tabulated_results() -> dict[str, float]:
    fine = trapezoid_samples(TABLE_Y, TABLE_STEP)
    coarse = trapezoid_samples(TABLE_Y[::2], 2 * TABLE_STEP)
    correction = (fine - coarse) / 3
    return {
        "Средние прямоугольники, h = 0.50": 2 * TABLE_STEP * fsum(TABLE_Y[1::2]),
        "Трапеции, h = 0.50": coarse,
        "Трапеции, h = 0.25": fine,
        "Поправка Рунге": correction,
        "Трапеции с уточнением Ричардсона": fine + correction,
        "Симпсон, h = 0.25": simpson_samples(TABLE_Y, TABLE_STEP),
    }


def deterministic_results() -> list[Result]:
    results = []
    for n in PANELS:
        results.append(Result("Средние прямоугольники", n, n, midpoint(sinc, LEFT, RIGHT, n)))
        results.append(Result("Трапеции", n, n + 1, trapezoid(sinc, LEFT, RIGHT, n)))
        if n % 2 == 0:
            results.append(Result("Симпсон", n, n + 1, simpson(sinc, LEFT, RIGHT, n)))
        for nodes in (2, 3, 4):
            value = gauss_legendre(sinc, LEFT, RIGHT, n, nodes)
            results.append(Result(f"Гаусс, {nodes} узла", n, n * nodes, value))
    return results


def monte_carlo_results() -> list[MonteCarloResult]:
    rng = Random(SEED)
    results = []
    for n in SAMPLE_SIZES:
        trials = [monte_carlo(sinc, LEFT, RIGHT, n, rng) for _ in range(REPEATS)]
        value, standard_error = trials[0]
        rmse = sqrt(fsum((estimate - REFERENCE) ** 2 for estimate, _ in trials) / REPEATS)
        results.append(MonteCarloResult(n, value, standard_error, rmse))
    return results


def print_results(results: list[Result], mc: list[MonteCarloResult]) -> None:
    print("VII.9.5(а), исходная таблица")
    for label, value in tabulated_results().items():
        print(f"{label:<35} {value: .12f}")

    print(f"\nИнтеграл sin(x)/x на [0, 2]: {REFERENCE:.15f}")
    print("\nКвадратуры для аналитической функции")
    print(f"{'Метод':<25} {'n':>4} {'Вызовы f':>9} {'Интеграл':>19} {'|Ошибка|':>12}")
    for row in results:
        print(f"{row.method:<25} {row.panels:4d} {row.evaluations:9d} {row.value:19.15f} {row.error:12.4e}")

    print(f"\nМонте-Карло, seed = {SEED}, повторов = {REPEATS}")
    print(f"{'N':>7} {'Первая оценка':>17} {'Станд. ошибка':>16} {'СКО по повторам':>17}")
    for row in mc:
        print(f"{row.size:7d} {row.value:17.10f} {row.standard_error:16.4e} {row.rmse:17.4e}")


def plot_errors(results: list[Result], mc: list[MonteCarloResult], show: bool) -> None:
    import matplotlib

    if not show:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (det, rnd) = plt.subplots(1, 2, figsize=(11.5, 4.7), layout="constrained")
    styles = (
        ("#1f5a90", "o"), ("#bc542d", "s"), ("#217468", "^"),
        ("#684a99", "D"), ("#8a6719", "v"), ("#a24368", "P"),
    )
    for method, (color, marker) in zip(dict.fromkeys(row.method for row in results), styles):
        # Около машинного нуля наклон определяется округлением.
        series = [row for row in results if row.method == method and row.error > 1e-15]
        det.loglog([row.evaluations for row in series], [row.error for row in series],
                   marker=marker, markersize=4, color=color, label=method)
    det.set(title="Составные квадратуры", xlabel="Число вычислений функции",
            ylabel="Абсолютная ошибка")
    det.legend(fontsize=8, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.15))

    sizes = [row.size for row in mc]
    rnd.loglog(sizes, [row.rmse for row in mc], "o-", color="#1f5a90",
               label=f"Монте-Карло, {REPEATS} повторов")
    rnd.loglog(sizes, [mc[0].rmse * sqrt(sizes[0] / n) for n in sizes],
               "--", color="#6a6a6a", label=r"Наклон $-1/2$")
    rnd.set(title="Монте-Карло", xlabel="Число случайных точек",
            ylabel="Корень из средней квадратичной ошибки")
    rnd.set_yticks([0.002, 0.005, 0.01, 0.02], ["0,002", "0,005", "0,01", "0,02"])
    rnd.legend(fontsize=9)

    for axis in (det, rnd):
        axis.grid(True, which="major", linewidth=0.6, alpha=0.4)
    output = Path(__file__).resolve().parent / "figures" / "errors.png"
    output.parent.mkdir(exist_ok=True)
    fig.savefig(output, dpi=180, facecolor="white")
    if show:
        plt.show()
    plt.close(fig)


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true", help="Открыть график в окне")
    args = parser.parse_args()
    results = deterministic_results()
    mc = monte_carlo_results()
    print_results(results, mc)
    plot_errors(results, mc, args.show)


if __name__ == "__main__":
    main()
