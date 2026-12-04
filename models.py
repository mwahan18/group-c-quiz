"""All domain classes of the Online Quiz.

Question (base)
 |- MultipleChoice   2 points, answered with an option number (1-4)
 |- TrueFalse        1 point,  answered with True / False
QuizResult           one finished quiz
Player               a name plus the history of that player's results
Quiz                 the question bank + the quiz run (manager class)
Leaderboard          all saved results, ranking and statistics
"""
from __future__ import annotations

import random
from datetime import datetime

import api
import storage

DIFFICULTIES = ("easy", "medium", "hard")


class QuizError(Exception):
    """Base class for problems the menu should show as an error message."""


class OnlineUnavailableError(QuizError):
    """The internet / API could not be used."""


def _to_bool(value) -> bool:
    """Convert True/False or text such as 'true', 'F', 'yes' to a bool."""
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in ("true", "t", "yes", "y", "1"):
        return True
    if text in ("false", "f", "no", "n", "0"):
        return False
    raise ValueError(f"cannot read {value!r} as True/False")


# --------------------------------------------------------------------------
# Questions
# --------------------------------------------------------------------------
class Question:
    """Base class (parent) of every question type."""

    _registry: dict[str, type] = {}  # type name -> class, filled automatically

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        Question._registry[cls.__name__] = cls

    def __init__(self, text, category, difficulty, correct_answer):
        self.text = text              # validated by the properties below
        self.category = category
        self.difficulty = difficulty
        self.correct_answer = correct_answer

    # ---- encapsulation ----
    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("question text must not be empty")
        self._text = value

    @property
    def category(self) -> str:
        return self._category

    @category.setter
    def category(self, value):
        self._category = str(value).strip() or "General"

    @property
    def difficulty(self) -> str:
        return self._difficulty

    @difficulty.setter
    def difficulty(self, value):
        value = str(value).strip().lower()
        if value not in DIFFICULTIES:
            raise ValueError(f"difficulty must be one of {', '.join(DIFFICULTIES)}")
        self._difficulty = value

    # ---- behaviour every child must override (polymorphism) ----
    def check_answer(self, answer) -> bool:
        raise NotImplementedError("Child classes must implement check_answer()")

    def points(self) -> int:
        raise NotImplementedError("Child classes must implement points()")

    def display(self) -> list[str]:
        """Lines to show: first the question, then the answer options."""
        raise NotImplementedError("Child classes must implement display()")

    def choices(self) -> list[str]:
        """Valid answers the player may type."""
        raise NotImplementedError("Child classes must implement choices()")

    def answer_label(self, answer) -> str:
        """Human-readable form of a given answer (for the review)."""
        return str(answer)

    # ---- persistence ----
    def to_dict(self) -> dict:
        return {
            "type": self.__class__.__name__,
            "text": self.text,
            "category": self.category,
            "difficulty": self.difficulty,
            "correct_answer": self.correct_answer,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Question":
        """Factory: build the right child class from a dict (ValueError if bad)."""
        if not isinstance(data, dict):
            raise ValueError("a question must be an object")
        target = Question._registry.get(data.get("type"))
        if target is None:
            raise ValueError(f"unknown question type {data.get('type')!r}")
        try:
            return target._build(data)
        except KeyError as exc:
            raise ValueError(f"missing field {exc}") from None

    @classmethod
    def _build(cls, data: dict) -> "Question":
        raise NotImplementedError

    def __str__(self):
        return f"[{self.__class__.__name__}] {self.text}"

    def __repr__(self):
        return (f"{self.__class__.__name__}(text={self.text!r}, "
                f"category={self.category!r}, difficulty={self.difficulty!r})")


class MultipleChoice(Question):
    """Four options, one correct. Worth 2 points."""

    POINTS = 2

    def __init__(self, text, category, difficulty, options, correct_answer):
        super().__init__(text, category, difficulty, correct_answer)
        self.options = options
        self.correct_answer = str(correct_answer).strip()
        if self.correct_answer not in self.options:
            raise ValueError("the correct answer must be one of the options")

    @property
    def options(self) -> list[str]:
        return list(self._options)

    @options.setter
    def options(self, value):
        try:
            cleaned = [str(option).strip() for option in value]
        except TypeError:
            raise ValueError("options must be a list") from None
        if len(cleaned) != 4 or any(not o for o in cleaned) or len(set(cleaned)) != 4:
            raise ValueError("a multiple-choice question needs 4 different, non-empty options")
        self._options = cleaned

    def check_answer(self, answer) -> bool:
        """`answer` is the option NUMBER (1-4) as typed by the player."""
        text = str(answer).strip()
        if text.isdigit() and 1 <= int(text) <= 4:
            return self.options[int(text) - 1] == self.correct_answer
        return text == self.correct_answer

    def points(self) -> int:
        return self.POINTS

    def display(self) -> list[str]:
        return [self.text] + [f"{i}) {option}" for i, option in enumerate(self.options, 1)]

    def choices(self) -> list[str]:
        return ["1", "2", "3", "4"]

    def answer_label(self, answer) -> str:
        text = str(answer).strip()
        if text.isdigit() and 1 <= int(text) <= 4:
            return f"{text}) {self.options[int(text) - 1]}"
        return text

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["options"] = self.options
        return data

    @classmethod
    def _build(cls, data):
        return cls(data["text"], data.get("category", "General"),
                   data.get("difficulty", "easy"), data["options"], data["correct_answer"])


class TrueFalse(Question):
    """A statement that is either true or false. Worth 1 point."""

    POINTS = 1

    @property
    def correct_answer(self) -> bool:
        return self._correct_answer

    @correct_answer.setter
    def correct_answer(self, value):
        self._correct_answer = _to_bool(value)

    def check_answer(self, answer) -> bool:
        try:
            return _to_bool(answer) == self.correct_answer
        except ValueError:
            return False

    def points(self) -> int:
        return self.POINTS

    def display(self) -> list[str]:
        return [self.text]

    def choices(self) -> list[str]:
        return ["True", "False"]

    @classmethod
    def _build(cls, data):
        return cls(data["text"], data.get("category", "General"),
                   data.get("difficulty", "easy"), data["correct_answer"])


# --------------------------------------------------------------------------
# Results and players
# --------------------------------------------------------------------------
class QuizResult:
    """The outcome of one finished quiz."""

    def __init__(self, name, score, max_score, date: datetime | None = None):
        self.name = name
        self.max_score = max_score
        self.score = score
        if self.score > self.max_score:
            raise ValueError("score cannot be larger than the maximum score")
        self.date = date or datetime.now()

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("player name must not be empty")
        self._name = value

    @property
    def score(self) -> int:
        return self._score

    @score.setter
    def score(self, value):
        if int(value) < 0:
            raise ValueError("score must not be negative")
        self._score = int(value)

    @property
    def max_score(self) -> int:
        return self._max_score

    @max_score.setter
    def max_score(self, value):
        if int(value) < 0:
            raise ValueError("maximum score must not be negative")
        self._max_score = int(value)

    @property
    def percent(self) -> float:
        """Points earned divided by the points available in that quiz."""
        return round(100 * self.score / self.max_score, 1) if self.max_score else 0.0

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "score": self.score,
            "max_score": self.max_score,
            "percent": self.percent,
            "date": self.date.isoformat(timespec="seconds"),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "QuizResult":
        try:
            return cls(data["name"], data["score"], data["max_score"],
                       datetime.fromisoformat(data["date"]))
        except (KeyError, TypeError) as exc:
            raise ValueError(f"bad result record: {exc}") from None

    def __str__(self):
        return f"{self.name}: {self.score}/{self.max_score} ({self.percent:.0f}%)"

    def __repr__(self):
        return f"QuizResult(name={self.name!r}, score={self.score}, max_score={self.max_score})"


class Player:
    """A player and the history of that player's results."""

    def __init__(self, name, history: list[QuizResult] | None = None):
        self.name = name
        self.history = list(history or [])

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("player name must not be empty")
        self._name = value

    def add_result(self, result: QuizResult) -> None:
        self.history.append(result)

    def best_score(self) -> QuizResult | None:
        return max(self.history, key=lambda r: (r.percent, r.score), default=None)

    def average(self) -> float:
        if not self.history:
            return 0.0
        return round(sum(r.percent for r in self.history) / len(self.history), 1)

    def __str__(self):
        return f"{self.name} ({len(self.history)} quizzes)"

    def __repr__(self):
        return f"Player(name={self.name!r}, games={len(self.history)})"


# --------------------------------------------------------------------------
# Manager classes
# --------------------------------------------------------------------------
class Quiz:
    """The question bank and the logic of taking a quiz."""

    def __init__(self):
        self.questions: list[Question] = []

    # ---- loading / saving ----
    def load_local(self) -> int:
        """Read data/questions.json. Bad entries are skipped with a warning."""
        self.questions.clear()
        skipped = 0
        for item in storage.load_list("questions.json"):
            try:
                question = Question.from_dict(item)
            except ValueError:
                skipped += 1
                continue
            self.add_question(question, save=False)
        if skipped:
            storage.warn(f"{skipped} invalid question(s) in questions.json were skipped.")
        return len(self.questions)

    def save(self) -> bool:
        return storage.save_json("questions.json", [q.to_dict() for q in self.questions])

    def load_online(self, amount: int = 5, difficulty: str | None = None) -> tuple[int, int]:
        """Fetch questions from the internet. Returns (added, received)."""
        try:
            items = api.fetch_questions(amount, difficulty)
        except api.ApiError as exc:
            raise OnlineUnavailableError(str(exc)) from exc
        added = 0
        for item in items:
            try:
                question = Question.from_dict(item)
            except ValueError:
                continue
            if self.add_question(question, save=False):
                added += 1
        if added:
            self.save()
        return added, len(items)

    # ---- bank management ----
    def add_question(self, question: Question, save: bool = True) -> bool:
        """Add a question unless the same text exists already."""
        if any(q.text.lower() == question.text.lower() for q in self.questions):
            return False
        self.questions.append(question)
        if save:
            self.save()
        return True

    def pick(self, n: int) -> list[Question]:
        """Random questions without repetition (all of them if n is too big)."""
        if n < 1:
            raise ValueError("the number of questions must be at least 1")
        return random.sample(self.questions, min(n, len(self.questions)))

    # ---- running a quiz ----
    def run(self, player: Player, count: int, ask, feedback, notify=None):
        """Run a quiz. `ask(question, number, total)` returns the answer text,
        `feedback(question, correct, earned)` shows the verdict.
        Returns (QuizResult, review) where review lists every question."""
        if not self.questions:
            raise QuizError("The question bank is empty - add or download questions first.")
        if count > len(self.questions) and notify:
            notify(f"Only {len(self.questions)} questions are available - using all of them.")
        chosen = self.pick(count)

        score = max_score = 0
        review = []
        for number, question in enumerate(chosen, 1):
            answer = ask(question, number, len(chosen))
            correct = question.check_answer(answer)       # polymorphism
            earned = question.points() if correct else 0  # polymorphism
            score += earned
            max_score += question.points()
            feedback(question, correct, earned)
            review.append((question, answer, correct, earned))

        result = QuizResult(player.name, score, max_score)
        player.add_result(result)
        return result, review

    def __str__(self):
        return f"Quiz with {len(self.questions)} questions"

    def __repr__(self):
        return f"Quiz(questions={len(self.questions)})"


class Leaderboard:
    """Every saved result: ranking, per-player history and score statistics."""

    def __init__(self, results: list[QuizResult] | None = None):
        self.results = list(results or [])

    @classmethod
    def load(cls) -> "Leaderboard":
        board, skipped = cls(), 0
        for item in storage.load_list("scores.json"):
            try:
                board.results.append(QuizResult.from_dict(item))
            except ValueError:
                skipped += 1
        if skipped:
            storage.warn(f"{skipped} invalid result(s) in scores.json were skipped.")
        return board

    def save(self) -> bool:
        return storage.save_json("scores.json", [r.to_dict() for r in self.results])

    def add(self, result: QuizResult) -> None:
        self.results.append(result)

    def _ranked(self) -> list[QuizResult]:
        return sorted(self.results, key=lambda r: (-r.percent, -r.score, r.date))

    def top(self, n: int = 10) -> list[QuizResult]:
        return self._ranked()[:n]

    def rank_of(self, result: QuizResult) -> int:
        return next(i for i, r in enumerate(self._ranked(), 1) if r is result)

    def player(self, name: str) -> Player:
        """A Player whose history is rebuilt from the saved results."""
        history = [r for r in self.results if r.name.lower() == name.strip().lower()]
        return Player(name, sorted(history, key=lambda r: r.date))

    def percentages(self) -> list[float]:
        return [r.percent for r in self.results]

    def distribution(self) -> list[int]:
        """How many results fall into 0-9, 10-19, ... 90-100 (10 bins)."""
        counts = [0] * 10
        for percent in self.percentages():
            counts[min(int(percent // 10), 9)] += 1
        return counts

    def __len__(self):
        return len(self.results)

    def __str__(self):
        return f"Leaderboard with {len(self.results)} results"

    def __repr__(self):
        return f"Leaderboard(results={len(self.results)})"
