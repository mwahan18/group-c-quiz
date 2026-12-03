"""Program start and menu loop (no business logic here)."""
import api
import charts
import storage
import ui
from models import Leaderboard, MultipleChoice, Player, Quiz, TrueFalse


def show_questions(quiz):
    rows = []
    for i, q in enumerate(quiz.questions, 1):
        short = q.text if len(q.text) <= 50 else q.text[:47] + "..."
        rows.append([i, short, q.__class__.__name__, q.category, q.difficulty])
    if not rows:
        ui.warning("No questions loaded.")
        return
    ui.show_table("Questions", ["ID", "Text", "Type", "Category", "Difficulty"], rows)


def add_question(quiz):
    kind = ui.ask_choice("Type (1 = Multiple choice, 2 = True/False)", ["1", "2"])
    text = ui.ask_text("Question text")
    category = ui.ask_text("Category")
    difficulty = ui.ask_choice("Difficulty", ["easy", "medium", "hard"])
    try:
        if kind == "1":
            options = [ui.ask_text(f"Option {i}") for i in range(1, 5)]
            number = ui.ask_choice("Number of the correct option", ["1", "2", "3", "4"])
            question = MultipleChoice(text, category, difficulty, options, options[int(number) - 1])
        else:
            answer = ui.ask_choice("Correct answer", ["true", "false"])
            question = TrueFalse(text, category, difficulty, answer == "true")
    except ValueError as err:
        ui.error(str(err))
        return
    if quiz.add(question):
        storage.save_questions(quiz.questions)
        ui.success("Question added.")
    else:
        ui.warning("This question already exists.")


def load_online(quiz):
    amount = ui.ask_int("How many questions (1-20)")
    if not 1 <= amount <= 20:
        ui.error("Please choose a number between 1 and 20.")
        return
    items = api.fetch_questions(amount)
    if not items:
        ui.warning("Could not reach the server - using local questions.")
        return
    added = quiz.load_online(items)
    storage.save_questions(quiz.questions)
    ui.success(f"{added} new questions added.")


def start_quiz(quiz, board):
    if not quiz.questions:
        ui.error("No questions available.")
        return
    name = ui.ask_text("Player name")
    if not name:
        ui.error("Name cannot be empty.")
        return
    count = ui.ask_int("Number of questions")
    if count < 1:
        ui.error("Number must be at least 1.")
        return
    player = Player(name)
    record = quiz.run(player, count, ui)
    board.add(record)
    storage.save_scores(board.records)
    ui.success(f"Final score: {record['score']}/{record['total']} ({record['percent']}%)")


def show_leaderboard(board):
    rows = [[i, r["name"], f"{r['score']}/{r['total']}", f"{r['percent']}%", r["date"]]
            for i, r in enumerate(board.top(10), 1)]
    if not rows:
        ui.warning("No results yet.")
        return
    ui.show_table("Leaderboard", ["Rank", "Player", "Score", "Percent", "Date"], rows)


def show_player_stats(board):
    name = ui.ask_text("Player name")
    player = Player(name, board.player_history(name))
    if not player.history:
        ui.warning("No results for this player.")
        return
    rows = [[r["date"], f"{r['score']}/{r['total']}", f"{r['percent']}%"] for r in player.history]
    ui.show_table(f"History of {name}", ["Date", "Score", "Percent"], rows)
    best = player.best_score()
    ui.success(f"Best: {best['percent']}%   Average: {player.average():.1f}%")


def main():
    ui.banner()
    if not ui.login():
        ui.error("Too many failed attempts.")
        return
    quiz = Quiz()
    skipped = quiz.load_local(storage.load_questions())
    if skipped:
        ui.warning(f"{skipped} invalid questions were skipped.")
    if not quiz.questions:
        ui.warning("Question bank is empty. Add questions or load from the internet.")
    board = Leaderboard(storage.load_scores())

    while True:
        choice = ui.show_menu()
        if choice == "1":
            show_questions(quiz)
        elif choice == "2":
            add_question(quiz)
        elif choice == "3":
            load_online(quiz)
        elif choice == "4":
            start_quiz(quiz, board)
        elif choice == "5":
            show_leaderboard(board)
        elif choice == "6":
            show_player_stats(board)
        elif choice == "7":
            if not charts.show_percent_histogram(board.records):
                ui.warning("No results to draw.")
        else:
            storage.save_questions(quiz.questions)
            storage.save_scores(board.records)
            ui.success("Saved. Goodbye!")
            break


if __name__ == "__main__":
    main()
