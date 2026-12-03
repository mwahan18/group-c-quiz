"""Download questions from Open Trivia DB."""
import html
import random
import requests

OPENTDB_URL = "https://opentdb.com/api.php"


def fetch_questions(amount=5, difficulty="easy", qtype="multiple"):
    """Return a list of question dicts, or [] on any problem."""
    params = {"amount": amount, "type": qtype, "difficulty": difficulty}
    try:
        response = requests.get(OPENTDB_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        if data["response_code"] != 0:
            return []
        questions = []
        for item in data["results"]:
            text = html.unescape(item["question"])
            category = html.unescape(item["category"])
            if qtype == "boolean":
                questions.append({
                    "type": "TrueFalse", "text": text, "category": category,
                    "difficulty": item["difficulty"],
                    "correct_answer": item["correct_answer"] == "True",
                })
            else:
                options = item["incorrect_answers"] + [item["correct_answer"]]
                random.shuffle(options)
                questions.append({
                    "type": "MultipleChoice", "text": text, "category": category,
                    "difficulty": item["difficulty"],
                    "options": [html.unescape(o) for o in options],
                    "correct_answer": html.unescape(item["correct_answer"]),
                })
        return questions
    except (requests.RequestException, KeyError, ValueError, TypeError):
        return []
