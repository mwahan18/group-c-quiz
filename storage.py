"""All file reading / writing."""
import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"


def load_json(filename, default):
    """Read JSON; if the file is missing or broken return `default`."""
    try:
        with open(DATA_DIR / filename, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        print(f"Warning: {filename} is damaged, starting with empty data.")
        return default


def save_json(filename, data):
    DATA_DIR.mkdir(exist_ok=True)
    with open(DATA_DIR / filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_questions():
    data = load_json("questions.json", [])
    return data if isinstance(data, list) else []


def save_questions(questions):
    save_json("questions.json", [q.to_dict() for q in questions])


def load_scores():
    data = load_json("scores.json", [])
    return data if isinstance(data, list) else []


def save_scores(records):
    save_json("scores.json", records)
