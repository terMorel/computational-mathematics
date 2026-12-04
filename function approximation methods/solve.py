import argparse
from functools import partial
from pathlib import Path

import numpy as np

from methods import (
    least_squares_coefficients,
    natural_spline_moments,
    newton_coefficients,
    newton_value,
    spline_value,
)


FIGURE_DIR = Path(__file__).resolve().parent / "figures"
USA_YEARS = np.arange(1910, 2011, 10)
USA_POPULATION = np.array([
    92_228_496, 106_021_537, 123_202_624, 132_164_569, 151_325_798,
    179_323_175, 203_211_926, 226_545_805, 248_709_873, 281_421_906,
    308_745_538,
])
SWEDEN_YEARS = np.arange(2000, 2026, 5)
SWEDEN_POPULATION = np.array([
    8_882_792, 9_047_752, 9_415_570, 9_851_017, 10_379_295,
    10_605_529,
])
METHOD_STYLES = (
    ("Ньютон", "#0072b2", "o"),
    ("Кубический сплайн", "#d55e00", "s"),
    ("Квадратичный МНК", "#008564", "^"),
)


def fit(years, population):
    step = years[1] - years[0]
    x = (years - years[-1]) / step
    y = population / 1e6
    return (
        partial(newton_value, x[::-1], newton_coefficients(x[::-1], y[::-1])),
        partial(spline_value, x, y, natural_spline_moments(x, y)),
        partial(np.polynomial.polynomial.polyval, c=least_squares_coefficients(x, y)),
    )


def print_results(country, year, actual, predictions):
    actual_text = f"{actual:,}".replace(",", " ")
    print(f"\n{country}, {year} год. Фактическое население — {actual_text} чел.")
    print(f"{'Метод':<24} {'Оценка, чел.':>15} {'Ошибка, чел.':>15} {'|Ошибка|, %':>13}")
    for (name, _, _), prediction in zip(METHOD_STYLES, predictions):
        error = prediction - actual
        estimate_text = f"{prediction:,.0f}".replace(",", " ")
        error_text = f"{error:+,.0f}".replace(",", " ")
        print(f"{name:<24} {estimate_text:>15} {error_text:>15} {abs(error) / actual:>12.2%}")


def plot_population(ax, country, years, population, models, target, actual):
    last = years[-1]
    step = years[1] - years[0]
    inside = np.linspace(years[0], last, 400)
    outside = np.linspace(last, target, 120)
    ax.axvspan(last, target, color="0.93", zorder=0)

    for (name, color, marker), model in zip(METHOD_STYLES, models):
        ax.plot(inside, model((inside - last) / step), color=color, label=name)
        ax.plot(outside, model((outside - last) / step), "--", color=color)
        ax.scatter(target, model((target - last) / step), color=color, marker=marker, zorder=4)

    ax.scatter(years, population / 1e6, color="0.18", s=18, label="Исходные данные", zorder=5)
    ax.scatter(
        target, actual / 1e6, color="0.12", marker="X", s=46,
        label=f"Факт за {target} год", zorder=5,
    )
    ax.set(title=country, xlabel="Год", ylabel="Население, млн чел.")
    ticks = np.unique(np.r_[years[::2], last, target]) if len(years) > 6 else np.r_[years, target]
    ax.set_xticks(ticks)
    ax.set_xlim(years[0] - 0.3 * step, target + 0.36 * step)
    ax.grid(alpha=0.25)
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", fontsize=9)


def main():
    parser = argparse.ArgumentParser(description="Экстраполяция численности населения.")
    parser.add_argument("--show", action="store_true", help="показать графики в окне")
    args = parser.parse_args()

    import matplotlib

    if not args.show:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
    cases = (
        ("США", USA_YEARS, USA_POPULATION, axes[0]),
        ("Швеция", SWEDEN_YEARS, SWEDEN_POPULATION, axes[1]),
    )
    for country, years, population, ax in cases:
        models = fit(years[:-1], population[:-1])
        target = (years[-1] - years[-2]) / (years[1] - years[0])
        print_results(country, years[-1], population[-1], [1e6 * model(target) for model in models])
        plot_population(ax, country, years[:-1], population[:-1], models, years[-1], population[-1])

    usa_models = fit(USA_YEARS[:-1], USA_POPULATION[:-1])
    inset = axes[0].inset_axes([0.48, 0.44, 0.45, 0.28])
    for (name, color, marker), model in zip(METHOD_STYLES[1:], usa_models[1:]):
        value = model(1)
        inset.scatter(2010, value, color=color, marker=marker, zorder=3)
        inset.annotate(
            name, (2010, value), xytext=(-8, 0), textcoords="offset points",
            ha="right", va="center", fontsize=8,
        )
    inset.scatter(2010, USA_POPULATION[-1] / 1e6, color="0.12", marker="X", zorder=3)
    inset.annotate(
        "Перепись", (2010, USA_POPULATION[-1] / 1e6),
        xytext=(-8, 0), textcoords="offset points", ha="right", va="center", fontsize=8,
    )
    inset.set(title="США, 2010 год", ylim=(305, 317), xlim=(2009.5, 2010.15))
    inset.set_title("США, 2010 год", fontsize=10)
    inset.set_xticks([])
    inset.set_yticks([305, 310, 315])
    inset.tick_params(labelsize=8)
    inset.grid(axis="y", alpha=0.25)

    FIGURE_DIR.mkdir(exist_ok=True)
    fig.savefig(FIGURE_DIR / "population.png", dpi=150)
    if args.show:
        plt.show()
    plt.close(fig)


if __name__ == "__main__":
    main()
