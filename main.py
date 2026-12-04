"""Program entry point: login + menu loop. No business logic lives here."""
import charts
import storage
import ui
from models import Leaderboard, OnlineUnavailableError, Question, Quiz, QuizError


def show_questions(quiz, board):
    ui.show_questions(quiz.questions)


def add_question(quiz, board):
    
    data = ui.ask_new_question()
    try:
        question = Question.from_dict(data)
    except ValueError as exc:
        ui.error(f"Invalid question: {exc}.")
        return
    if quiz.add_question(question):
        ui.success("Question added and saved.")
        ui.show_question_added(question)
    else:
        ui.warning("A question with the same text already exists.")


def load_online(quiz, board):
    amount = ui.ask_int("How many questions to download", default=5, minimum=1, maximum=50)
    difficulty = ui.ask_choice("Difficulty", ["any", "easy", "medium", "hard"], "any")
    try:
        with ui.status("Contacting opentdb.com..."):
            added, received = quiz.load_online(amount, None if difficulty == "any" else difficulty)
    except OnlineUnavailableError as exc:
        ui.error(f"Could not load online questions: {exc}")
        ui.warning(f"Continuing with the {len(quiz.questions)} local questions.")
        return
    ui.success(f"{added} new question(s) added to the bank ({len(quiz.questions)} in total).")
    if added < received:
        ui.info(f"{received - added} duplicate or invalid question(s) were skipped.")


def start_quiz(quiz, board):
    if not quiz.questions:
        ui.warning("The question bank is empty - add or download questions first.")
        return
    name = ui.ask_player_name()
    count = ui.ask_int("How many questions", default=min(5, len(quiz.questions)),
                       minimum=1, maximum=1000)
    player = board.player(name)
    try:
        result, review = quiz.run(player, count, ask=ui.ask_question,
                                  feedback=ui.show_feedback, notify=ui.warning)
    except QuizError as exc:
        ui.error(str(exc))
        return
    board.add(result)
    if not board.save():
        ui.error("The result could not be saved.")
    ui.show_result(result, review, board.rank_of(result))


def show_leaderboard(quiz, board):
    ui.show_leaderboard(board.top(10))


def player_statistics(quiz, board):
    player = board.player(ui.ask_player_name())
    if not player.history:
        ui.warning(f"No results found for '{player.name}'.")
        return
    ui.show_player_stats(player)


def show_chart(quiz, board):
    if not len(board):
        ui.warning("There are no results to draw yet - play a quiz first!")
        return
    ui.show_distribution(board.distribution())
    average = sum(board.percentages()) / len(board)
    try:
        path = charts.show_histogram(board.distribution(), average)
    except charts.ChartError as exc:
        ui.error(str(exc))
        return
    ui.success(f"Chart saved to {path}")


ACTIONS = {"1": show_questions, "2": add_question, "3": load_online, "4": start_quiz,
           "5": show_leaderboard, "6": player_statistics, "7": show_chart}


def main():
    from rich.traceback import install
    install()  # pretty tracebacks if something unexpected happens

    ui.banner()
    if not ui.login():
        ui.error("Too many failed attempts. Goodbye!")
        return

    quiz, board = Quiz(), Leaderboard()
    ui.loading_screen([("Loading questions...", quiz.load_local),
                       ("Loading scores...", lambda: board.__init__(Leaderboard.load().results))])
    ui.show_warnings(storage.pop_warnings())
    if not quiz.questions:
        ui.warning("Starting with an empty question bank.")

    try:
        while True:
            choice = ui.show_menu(len(quiz.questions), len(board))
            if choice == "8":
                break
            ui.console.print()
            ACTIONS[choice](quiz, board)
            ui.show_warnings(storage.pop_warnings())
            ui.pause()
    except (KeyboardInterrupt, EOFError):
        ui.console.print()

    quiz.save()
    board.save()
    ui.show_warnings(storage.pop_warnings())
    ui.goodbye()


if __name__ == "__main__":
    main()
