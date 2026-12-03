"""matplotlib charts."""
import matplotlib.pyplot as plt


def show_percent_histogram(records):
    """Return False if there is nothing to draw."""
    if not records:
        return False
    percents = [r["percent"] for r in records]
    plt.figure()
    plt.hist(percents, bins=range(0, 110, 10), edgecolor="black")
    plt.title("Distribution of Quiz Scores")
    plt.xlabel("Score (%)")
    plt.ylabel("Number of quizzes")
    plt.show()
    return True
