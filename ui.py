"""Everything the user sees: all rich code lives here.

Other modules never call print(); they use the functions of this file.
"""
from __future__ import annotations

import time
from collections import Counter

from rich import box
from rich.align import Align
from rich.bar import Bar
from rich.columns import Columns
from rich.console import Console, Group
from rich.markup import escape
from rich.padding import Padding
from rich.panel import Panel
from rich.progress import (BarColumn, Progress, SpinnerColumn, TaskProgressColumn,
                           TextColumn, TimeElapsedColumn)
from rich.progress_bar import ProgressBar
from rich.prompt import Confirm, IntPrompt, Prompt
from rich.rule import Rule
from rich.table import Table
from rich.text import Text
from rich.theme import Theme
from rich.tree import Tree

THEME = Theme({
    "success": "bold green",
    "warning": "bold yellow",
    "error": "bold red",
    "info": "bold cyan",
    "muted": "dim",
})
console = Console(theme=THEME)

ADMIN_USER = "admin"
ADMIN_PASSWORD = "Py@12345"
DIFFICULTY_COLORS = {"easy": "green", "medium": "yellow", "hard": "red"}
TYPE_COLORS = {"MultipleChoice": "bright_blue", "TrueFalse": "magenta"}
MENU_ITEMS = [
    ("1", "📋", "Show questions", "Browse the question bank"),
    ("2", "➕", "Add question", "Create a question by hand"),
    ("3", "🌐", "Load from internet", "Download questions from opentdb.com"),
    ("4", "🎯", "Start quiz", "Take a random quiz and earn points"),
    ("5", "🏆", "Leaderboard", "Top 10 players"),
    ("6", "📊", "Player statistics", "History, best result and average"),
    ("7", "📈", "Chart", "Distribution of all scores"),
    ("8", "💾", "Exit", "Save everything and quit"),
]


# ---------------------------------------------------------------- helpers
def _ask(prompt: str, **kwargs) -> str:
    return Prompt.ask(prompt, console=console, **kwargs)


def _percent_style(percent: float) -> str:
    return "green" if percent >= 80 else "yellow" if percent >= 50 else "red"


def _short(text: str, limit: int = 55) -> str:
    return text if len(text) <= limit else text[: limit - 3] + "..."


def gradient(text: str, colors: list[str]) -> Text:
    """Text whose letters fade through the given colours."""
    result = Text()
    last = max(len(text) - 1, 1)
    for i, char in enumerate(text):
        result.append(char, style=colors[round(i / last * (len(colors) - 1))])
    return result


# ------------------------------------------------------------- messages
def success(message: str) -> None:
    console.print(Text.assemble(("✔ Success: ", "success"), message))


def warning(message: str) -> None:
    console.print(Text.assemble(("⚠ Warning: ", "warning"), message))


def error(message: str) -> None:
    console.print(Text.assemble(("✖ Error: ", "error"), message))


def info(message: str) -> None:
    console.print(Text.assemble(("ℹ ", "info"), message))


def show_warnings(messages: list[str]) -> None:
    for message in messages:
        warning(message)


def pause() -> None:
    _ask("[muted]Press Enter to return to the menu[/]", default="", show_default=False)


def status(message: str):
    """Spinner context manager: `with ui.status("Loading..."):`"""
    return console.status(f"[cyan]{message}[/]", spinner="dots")


# ---------------------------------------------------------- start screens
def banner() -> None:
    title = gradient("O N L I N E   Q U I Z", ["#00c6ff", "#0072ff", "#7f00ff", "#e100ff"])
    title.stylize("bold")
    body = Group(
        Align.center(title),
        Align.center(Text("Python Final Project · Group C", style="muted")),
        Align.center(Text("MultipleChoice  ·  TrueFalse  ·  Leaderboard", style="italic cyan")),
    )
    console.print(Align.center(Panel.fit(
        body, box=box.DOUBLE, border_style="bright_blue", padding=(1, 8), subtitle="v1.0")))


def login(max_attempts: int = 3) -> bool:
    console.print(Rule("[bold cyan]Login[/]", style="cyan"))
    for attempt in range(1, max_attempts + 1):
        user = _ask("[cyan]Username[/]")
        password = _ask("[cyan]Password[/]", password=True)
        if user == ADMIN_USER and password == ADMIN_PASSWORD:
            success("Welcome back, admin!")
            return True
        error("Wrong username or password.")
        if attempt < max_attempts:
            warning(f"{max_attempts - attempt} attempt(s) left.")
    return False


def loading_screen(tasks: list[tuple[str, callable]]) -> list:
    """Run (label, function) pairs behind an animated progress bar."""
    results = []
    with Progress(SpinnerColumn(style="cyan"),
                  TextColumn("[progress.description]{task.description}"),
                  BarColumn(bar_width=30), TaskProgressColumn(), TimeElapsedColumn(),
                  console=console, transient=True) as progress:
        task = progress.add_task("Starting...", total=len(tasks))
        for label, function in tasks:
            progress.update(task, description=label)
            results.append(function())
            time.sleep(0.35)
            progress.advance(task)
    return results


def show_menu(question_count: int, result_count: int) -> str:
    console.clear()
    banner()
    stats = Columns([
        Panel(Align.center(Text(str(question_count), style="bold cyan")),
              title="Questions", border_style="cyan", width=18),
        Panel(Align.center(Text(str(result_count), style="bold magenta")),
              title="Quizzes played", border_style="magenta", width=18),
    ])
    console.print(Align.center(stats))
    grid = Table.grid(padding=(0, 2))
    grid.add_column(justify="center")
    grid.add_column()
    grid.add_column(style="muted")
    for key, icon, title, description in MENU_ITEMS:
        grid.add_row(Text(f" {key} ", style="bold black on bright_cyan"),
                     f"{icon}  [bold]{title}[/]", description)
    console.print(Align.center(Panel(grid, title="[bold]Main Menu[/]", box=box.ROUNDED,
                                     border_style="bright_blue", padding=(1, 3))))
    return _ask("[bold cyan]Choose an option[/]", choices=[k for k, *_ in MENU_ITEMS])


def goodbye() -> None:
    message = gradient("Thanks for playing - goodbye! 👋", ["#00c6ff", "#7f00ff", "#e100ff"])
    console.print(Align.center(Panel.fit(Align.center(message), box=box.DOUBLE,
                                         border_style="bright_blue", padding=(1, 6))))


# ------------------------------------------------------------- input
def ask_int(prompt: str, default: int, minimum: int, maximum: int) -> int:
    while True:
        value = IntPrompt.ask(f"[cyan]{prompt}[/]", console=console, default=default)
        if minimum <= value <= maximum:
            return value
        warning(f"Please enter a number between {minimum} and {maximum}.")


def ask_choice(prompt: str, choices: list[str], default: str) -> str:
    return _ask(f"[cyan]{prompt}[/]", choices=choices, default=default)


def ask_player_name() -> str:
    while True:
        name = _ask("[cyan]Player name[/]").strip()
        if name:
            return name
        warning("The name must not be empty.")


def confirm(prompt: str, default: bool = True) -> bool:
    return Confirm.ask(f"[cyan]{prompt}[/]", console=console, default=default)


def ask_new_question() -> dict:
    """Collect a new question from the user (validation happens in models.py)."""
    console.print(Rule("[bold cyan]➕ Add a question[/]", style="cyan"))
    kind = _ask("[cyan]Type[/] ([bold]mc[/] = multiple choice, [bold]tf[/] = true/false)",
                choices=["mc", "tf"], default="mc")
    text = _ask("[cyan]Question text[/]")
    category = _ask("[cyan]Category[/]", default="General")
    difficulty = _ask("[cyan]Difficulty[/]", choices=["easy", "medium", "hard"], default="easy")
    data = {"text": text, "category": category, "difficulty": difficulty}
    if kind == "mc":
        options = [_ask(f"[cyan]Option {i}[/]") for i in range(1, 5)]
        number = _ask("[cyan]Number of the correct option[/]", choices=["1", "2", "3", "4"])
        # a wrong number can still be caught by models.py (e.g. duplicate options)
        return {**data, "type": "MultipleChoice", "options": options,
                "correct_answer": options[int(number) - 1]}
    answer = _ask("[cyan]Correct answer[/]", choices=["True", "False"])
    return {**data, "type": "TrueFalse", "correct_answer": answer == "True"}


# --------------------------------------------------------- question bank
def _question_panel(question, title: str) -> Panel:
    lines = question.display()
    body = [Text(lines[0], style="bold")]
    if len(lines) > 1:
        body.append(Text())
        body.extend(Text(line, style="cyan") for line in lines[1:])
    points = question.points()
    subtitle = Text.assemble(
        (question.category, "muted"), " · ",
        (question.difficulty, DIFFICULTY_COLORS[question.difficulty]), " · ",
        (f"{points} point{'s' if points != 1 else ''}", "bold yellow"))
    return Panel(Group(*body), title=title, subtitle=subtitle, box=box.ROUNDED,
                 border_style=DIFFICULTY_COLORS[question.difficulty], padding=(1, 3))


def show_questions(questions) -> None:
    if not questions:
        warning("The question bank is empty.")
        return
    counts = Counter(q.__class__.__name__ for q in questions)
    table = Table(title="📋 Question Bank", box=box.ROUNDED, header_style="bold magenta",
                  caption=f"{len(questions)} questions · {counts['MultipleChoice']} multiple-choice "
                          f"· {counts['TrueFalse']} true/false")
    table.add_column("ID", justify="right", style="cyan", no_wrap=True)
    table.add_column("Text", max_width=55, overflow="ellipsis", no_wrap=True)
    table.add_column("Type")
    table.add_column("Category")
    table.add_column("Difficulty", justify="center")
    for number, q in enumerate(questions, 1):
        kind, color = q.__class__.__name__, DIFFICULTY_COLORS[q.difficulty]
        table.add_row(str(number), escape(_short(q.text)),
                      f"[{TYPE_COLORS.get(kind, 'white')}]{kind}[/]",
                      escape(q.category), f"[{color}]{q.difficulty}[/]")
    console.print(table)


def show_question_added(question) -> None:
    console.print(_question_panel(question, "🆕 New question"))


# ------------------------------------------------------------- the quiz
def ask_question(question, number: int, total: int) -> str:
    console.print()
    console.print(Rule(f"[bold]Question {number} of {total}[/]", style="cyan"))
    console.print(Align.center(ProgressBar(total=total, completed=number - 1,
                                           width=40, complete_style="green")))
    console.print(_question_panel(question, f"❓ Question {number}"))
    return Prompt(f"[bold cyan]Your answer[/]", console=console,
                  choices=question.choices(), case_sensitive=False)()


def show_feedback(question, correct: bool, earned: int) -> None:
    if correct:
        message = Text.assemble(("✔ Correct!  ", "bold green"), (f"+{earned} point(s)", "green"))
        style = "green"
    else:
        message = Text.assemble(("✖ Wrong.  ", "bold red"), "Correct answer: ",
                                (question.answer_label(_correct_label(question)), "bold green"))
        style = "red"
    console.print(Panel(message, border_style=style, box=box.ROUNDED, expand=False))


def _correct_label(question):
    """The answer the player should have typed (option number for MC)."""
    if hasattr(question, "options"):
        return str(question.options.index(question.correct_answer) + 1)
    return question.correct_answer


def show_result(result, review, rank: int) -> None:
    percent = result.percent
    style = _percent_style(percent)
    verdict = ("🎉 Outstanding!" if percent == 100 else "🌟 Great job!" if percent >= 80
               else "👍 Good effort." if percent >= 50 else "📚 Keep practising!")
    header = Group(
        Align.center(Text(f"{result.score} / {result.max_score} points", style=f"bold {style}")),
        Align.center(Text(f"{percent:.0f}%", style=f"bold {style}")),
        Align.center(ProgressBar(total=100, completed=percent, width=40, complete_style=style)),
        Align.center(Text(verdict, style="italic")),
    )
    console.print()
    console.print(Panel(header, title=f"🏁 Result for {escape(result.name)}", box=box.DOUBLE,
                        border_style=style, padding=(1, 4),
                        subtitle=f"Rank #{rank} on the leaderboard"))
    tree = Tree("📝 [bold]Review[/]", guide_style="muted")
    for number, (question, answer, correct, earned) in enumerate(review, 1):
        mark = ("✔ ", "green") if correct else ("✖ ", "red")
        branch = tree.add(Text.assemble(mark, (f"Q{number}: ", "bold"), _short(question.text, 60),
                                        (f"  (+{earned})", "green") if correct else ""))
        branch.add(Text(f"Your answer: {question.answer_label(answer)}", style="muted"))
        if not correct:
            branch.add(Text(f"Correct: {question.answer_label(_correct_label(question))}",
                            style="green"))
    console.print(Padding(tree, (0, 2)))


# ----------------------------------------------- leaderboard and stats
def show_leaderboard(results) -> None:
    if not results:
        warning("The leaderboard is empty - play a quiz first!")
        return
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    table = Table(title="🏆 Leaderboard - Top 10", box=box.ROUNDED, header_style="bold magenta")
    table.add_column("Rank", justify="center")
    table.add_column("Player", style="bold")
    table.add_column("Score", justify="center")
    table.add_column("Percent")
    table.add_column("Date", style="muted")
    for rank, r in enumerate(results, 1):
        color = _percent_style(r.percent)
        percent = Text.assemble((f"{r.percent:>5.0f}% ", color), ("█" * round(r.percent / 10), color))
        table.add_row(medals.get(rank, str(rank)), escape(r.name), f"{r.score}/{r.max_score}",
                      percent, r.date.strftime("%Y-%m-%d"))
    console.print(table)


def show_player_stats(player) -> None:
    best = player.best_score()
    average = player.average()
    cards = Columns([
        Panel(Align.center(Text(str(len(player.history)), style="bold cyan")),
              title="Quizzes", border_style="cyan", width=16),
        Panel(Align.center(Text(f"{best.percent:.0f}%", style="bold green")),
              title="Best", border_style="green", width=16),
        Panel(Align.center(Text(f"{average:.1f}%", style=f"bold {_percent_style(average)}")),
              title="Average", border_style="yellow", width=16),
    ])
    console.print(Align.center(cards))
    table = Table(title=f"📊 History of {escape(player.name)}", box=box.ROUNDED,
                  header_style="bold magenta",
                  caption=f"Best: {best.score}/{best.max_score} ({best.percent:.0f}%) · "
                          f"Average: {average:.1f}%")
    table.add_column("Date")
    table.add_column("Score", justify="center")
    table.add_column("Percent")
    for r in player.history:
        color = _percent_style(r.percent)
        star = " ⭐" if r is best else ""
        table.add_row(r.date.strftime("%Y-%m-%d %H:%M"), f"{r.score}/{r.max_score}",
                      Text.assemble((f"{r.percent:.0f}%", color), (star, "")))
    console.print(table)


def show_distribution(counts: list[int]) -> None:
    """Quick histogram drawn right in the terminal."""
    table = Table(title="📈 Score distribution", box=box.SIMPLE_HEAD, header_style="bold magenta")
    table.add_column("Range (%)", justify="right")
    table.add_column("Quizzes", justify="right", style="cyan")
    table.add_column("", min_width=32)
    biggest = max(counts) or 1
    for i, count in enumerate(counts):
        label = f"{i * 10}-{i * 10 + 9}" if i < 9 else "90-100"
        color = "red" if i < 5 else "yellow" if i < 8 else "green"
        table.add_row(label, str(count), Bar(biggest, 0, count, width=30, color=color))
    console.print(table)
