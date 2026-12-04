"""File access for the Online Quiz.

Every read and write goes through this module. Problems (missing or damaged
files) never crash the program: they are collected as warnings that the UI
prints, and the caller receives a safe default value instead.
"""
import json
import os
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"  # relative to THIS file, not the terminal
WARNINGS: list[str] = []


def warn(message: str) -> None:
    """Remember a warning so the UI can show it later."""
    WARNINGS.append(message)


def pop_warnings() -> list[str]:
    """Return all collected warnings and clear the list."""
    messages = WARNINGS[:]
    WARNINGS.clear()
    return messages


def load_json(filename: str, default):
    """Read a JSON file. If it is missing or damaged, return `default`."""
    path = DATA_DIR / filename
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        warn(f"data/{filename} was not found - starting with default data.")
    except ValueError:  # JSONDecodeError and UnicodeDecodeError
        warn(f"data/{filename} is damaged - starting with default data.")
    except OSError as exc:
        warn(f"data/{filename} could not be read ({exc.strerror}).")
    return default


def load_list(filename: str) -> list:
    """Like load_json, but guarantees that a list comes back."""
    data = load_json(filename, [])
    if not isinstance(data, list):
        warn(f"data/{filename} has an unexpected format - ignoring it.")
        return []
    return data


def save_json(filename: str, data) -> bool:
    """Write JSON safely (temp file + replace). Returns True on success."""
    tmp_path = DATA_DIR / f"{filename}.tmp"
    try:
        DATA_DIR.mkdir(exist_ok=True)
        with open(tmp_path, "w", encoding="utf-8") as f:  # "w" replaces the whole file
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, DATA_DIR / filename)
        return True
    except OSError as exc:
        warn(f"data/{filename} could not be saved ({exc.strerror}).")
        return False
