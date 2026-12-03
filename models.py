"""All classes of the quiz project: Question hierarchy, Player, Quiz, Leaderboard."""
import random
from datetime import datetime


class Question:
    """Base class (parent) for all question types."""

    def __init__(self, text, category, difficulty, correct_answer):
        self.text = text                      # goes through the property below
        self.category = category
        self.difficulty = difficulty
        self.correct_answer = correct_answer

    @property
    def text(self):
        return self._text

    @text.setter
    def text(self, value):
        if not str(value).strip():
            raise ValueError("question text cannot be empty")
        self._text = str(value).strip()

    # ---- methods every child must override (polymorphism) ----
    def check_answer(self, answer):
        raise NotImplementedError("Child classes must implement check_answer()")

    def points(self):
        raise NotImplementedError("Child classes must implement points()")

    def display(self):
        raise NotImplementedError("Child classes must implement display()")

    def choices(self):
        """Valid inputs the user may type for this question."""
        raise NotImplementedError("Child classes must implement choices()")

    def correct_text(self):
        return str(self.correct_answer)

    def to_dict(self):
        return {
            "type": self.__class__.__name__,
            "text": self.text,
            "category": self.category,
            "difficulty": self.difficulty,
            "correct_answer": self.correct_answer,
        }

    @staticmethod
    def from_dict(data):
        """Factory: build the right child object from a dict (file or API)."""
        kind = data.get("type")
        if kind == "MultipleChoice":
            return MultipleChoice.from_dict(data)
        if kind == "TrueFalse":
            return TrueFalse.from_dict(data)
        raise ValueError(f"unknown question type: {kind}")

    def __str__(self):
        return f"[{self.__class__.__name__}] {self.text}"


class MultipleChoice(Question):
    """Four options, worth 2 points."""

    def __init__(self, text, category, difficulty, options, correct_answer):
        super().__init__(text, category, difficulty, correct_answer)
        self.options = options
        if correct_answer not in self.options:
            raise ValueError("correct answer must be one of the options")

    @property
    def options(self):
        return self._options

    @options.setter
    def options(self, value):
        if len(value) != 4:
            raise ValueError("a multiple choice question needs exactly 4 options")
        self._options = list(value)

    def check_answer(self, answer):
        """answer is the option number as text: '1'..'4'."""
        try:
            return self.options[int(answer) - 1] == self.correct_answer
        except (ValueError, IndexError):
            return False

    def points(self):
        return 2

    def display(self):
        lines = [self.text]
        for i, option in enumerate(self.options, 1):
            lines.append(f"  {i}. {option}")
        return "\n".join(lines)

    def choices(self):
        return ["1", "2", "3", "4"]

    def to_dict(self):
        data = super().to_dict()
        data["options"] = self.options
        return data

    @classmethod
    def from_dict(cls, data):
        return cls(data["text"], data.get("category", "General"),
                   data.get("difficulty", "easy"),
                   data["options"], data["correct_answer"])


class TrueFalse(Question):
    """True/False question, worth 1 point."""

    def __init__(self, text, category, difficulty, correct_answer):
        if not isinstance(correct_answer, bool):
            raise ValueError("correct answer must be True or False")
        super().__init__(text, category, difficulty, correct_answer)

    def check_answer(self, answer):
        """answer: '1' means True, '2' means False."""
        return (answer == "1") == self.correct_answer

    def points(self):
        return 1

    def display(self):
        return f"{self.text}\n  1. True\n  2. False"

    def choices(self):
        return ["1", "2"]

    def correct_text(self):
        return "True" if self.correct_answer else "False"

    @classmethod
    def from_dict(cls, data):
        return cls(data["text"], data.get("category", "General"),
                   data.get("difficulty", "easy"), data["correct_answer"])


class Player:
    """A player and the history of his/her results."""

    def __init__(self, name, history=None):
        self.name = name
        self.history = history or []   # list of result dicts

    def add_result(self, score, total):
        percent = round(score / total * 100) if total else 0
        record = {"name": self.name, "score": score, "total": total,
                  "percent": percent, "date": datetime.now().date().isoformat()}
        self.history.append(record)
        return record

    def best_score(self):
        return max(self.history, key=lambda r: r["percent"], default=None)

    def average(self):
        if not self.history:
            return 0
        return sum(r["percent"] for r in self.history) / len(self.history)


class Leaderboard:
    """Stores all results and returns the best ones."""

    def __init__(self, records=None):
        self.records = records or []

    def add(self, record):
        self.records.append(record)

    def top(self, n=10):
        ranked = sorted(self.records, key=lambda r: (-r["percent"], -r["score"], r["date"]))
        return ranked[:n]

    def player_history(self, name):
        return [r for r in self.records if r["name"].lower() == name.lower()]


class Quiz:
    """Question bank + running a quiz."""

    def __init__(self, questions=None):
        self.questions = questions or []

    def add(self, question):
        """Add a question unless one with the same text already exists."""
        if any(q.text == question.text for q in self.questions):
            return False
        self.questions.append(question)
        return True

    def load_local(self, dict_list):
        """Build objects from a list of dicts; bad items are skipped. Returns skipped count."""
        skipped = 0
        for item in dict_list:
            try:
                self.add(Question.from_dict(item))
            except (ValueError, KeyError, TypeError):
                skipped += 1
        return skipped

    def load_online(self, dict_list):
        """Same path as local: dicts from api.py -> objects. Returns number added."""
        before = len(self.questions)
        self.load_local(dict_list)
        return len(self.questions) - before

    def pick(self, n):
        """Random questions without repeats (all of them if n is too big)."""
        return random.sample(self.questions, min(n, len(self.questions)))

    def run(self, player, count, ui):
        """Run one quiz. `ui` provides ask_question / success / error / warning."""
        chosen = self.pick(count)
        if count > len(self.questions):
            ui.warning(f"Only {len(self.questions)} questions available - using all of them.")
        score = total = 0
        for number, question in enumerate(chosen, 1):
            total += question.points()
            answer = ui.ask_question(number, len(chosen), question)
            if question.check_answer(answer):          # polymorphism
                score += question.points()
                ui.success(f"Correct! +{question.points()}")
            else:
                ui.error(f"Wrong. Correct answer: {question.correct_text()}")
        record = player.add_result(score, total)
        return record
