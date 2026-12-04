"""Open Trivia DB client (https://opentdb.com).

`fetch_questions` returns plain dictionaries that have exactly the same shape
as the ones in data/questions.json, so local and online questions share one
code path (Question.from_dict).
"""
import html
import random

import requests

OPENTDB_URL = "https://opentdb.com/api.php"
DIFFICULTIES = ("easy", "medium", "hard")

RESPONSE_MESSAGES = {
    1: "The server has not enough questions for these settings.",
    2: "The server rejected the request parameters.",
    3: "The server session token was not found.",
    4: "The server session token is exhausted.",
    5: "Rate limit reached - wait a few seconds and try again.",
}


class ApiError(Exception):
    """Raised with a human-readable reason when the API cannot be used."""


def _convert(item: dict) -> dict:
    """Turn one OpenTDB result into a question dict (HTML entities decoded)."""
    base = {
        "text": html.unescape(item["question"]),
        "category": html.unescape(item["category"]),
        "difficulty": item["difficulty"],
    }
    if item["type"] == "boolean":
        # The API sends the strings "True"/"False", not Python booleans
        return {"type": "TrueFalse", **base,
                "correct_answer": item["correct_answer"] == "True"}
    options = item["incorrect_answers"] + [item["correct_answer"]]
    random.shuffle(options)  # the correct option is not always last
    return {"type": "MultipleChoice", **base,
            "options": [html.unescape(o) for o in options],
            "correct_answer": html.unescape(item["correct_answer"])}


def fetch_questions(amount: int = 5, difficulty: str | None = None,
                    question_type: str | None = None) -> list[dict]:
    """Download questions. Raises ApiError (never anything else) on a problem."""
    params = {"amount": max(1, min(int(amount), 50))}
    if difficulty in DIFFICULTIES:
        params["difficulty"] = difficulty
    if question_type in ("multiple", "boolean"):
        params["type"] = question_type
    try:
        response = requests.get(OPENTDB_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        code = data["response_code"]
        if code != 0:
            raise ApiError(RESPONSE_MESSAGES.get(code, f"Server error code {code}."))
        return [_convert(item) for item in data["results"]]
    except requests.Timeout:
        raise ApiError("The server did not answer in time.") from None
    except requests.ConnectionError:
        raise ApiError("No internet connection (or the server is down).") from None
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "?"
        raise ApiError(f"HTTP error {status}.") from None
    except requests.RequestException as exc:
        raise ApiError(f"Request failed: {exc.__class__.__name__}.") from None
    except (ValueError, KeyError, IndexError, TypeError):
        raise ApiError("The server sent an unexpected reply.") from None
