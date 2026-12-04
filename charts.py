"""matplotlib charts built from the real saved results."""
import storage


class ChartError(Exception):
    """The chart could not be created."""


def show_histogram(counts: list[int], average: float):
    """Bar chart of the score distribution. Saves a PNG and opens a window
    when a graphical backend exists. Returns the path of the PNG."""
    try:
        import matplotlib
        import matplotlib.pyplot as plt
        from matplotlib.ticker import MaxNLocator
    except ImportError:
        raise ChartError("matplotlib is not installed (pip install matplotlib).") from None

    labels = [f"{i * 10}-{i * 10 + 9}" for i in range(9)] + ["90-100"]
    fig, ax = plt.subplots(figsize=(9, 5))
    colors = plt.cm.RdYlGn([i / 9 for i in range(10)])
    bars = ax.bar(labels, counts, color=colors, edgecolor="black")
    ax.bar_label(bars)
    ax.set_title(f"Distribution of Quiz Scores ({sum(counts)} quizzes, average {average:.1f}%)")
    ax.set_xlabel("Score range (%)")
    ax.set_ylabel("Number of quizzes")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    path = storage.DATA_DIR / "score_distribution.png"
    try:
        storage.DATA_DIR.mkdir(exist_ok=True)
        fig.savefig(path, dpi=150, bbox_inches="tight")
    except OSError as exc:
        plt.close(fig)
        raise ChartError(f"Could not save the chart ({exc.strerror}).") from None
    if "agg" not in matplotlib.get_backend().lower():
        plt.show()
    plt.close(fig)
    return path
