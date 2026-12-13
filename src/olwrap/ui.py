from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from prompt_toolkit import prompt
from prompt_toolkit.formatted_text import HTML

from olwrap.render_latex import latex_to_md

console = Console()

def print_success(msg):
    console.print(f"{msg}", style="bold green")

def print_error(msg):
    console.print(f"{msg}", style="bold red")

def print_warning(msg):
    console.print(f"{msg}", style="bold yellow")

def print_info(msg):
    console.print(f"{msg}", style="bold blue")

def print_table(rows, headers):
    table = Table(show_header=True, header_style="bold", show_lines=True)

    for header in headers:
        alignment = "left" if header == "SYSTEM PROMPT" else "center"
        table.add_column(str(header), justify=alignment)

    for row in rows:
        table.add_row(*map(str, row))

    console.print(table)

def render_stream(stream, agent, one_shot=False):
    if one_shot:
        console.print()

    total_content = ""

    with Live("", console=console, refresh_per_second=10) as live:
        for fragment in stream:
            total_content += fragment.message.content
            live.update(
                Panel(
                    Markdown(latex_to_md(total_content)),
                    title=agent.name.capitalize(),
                    border_style=agent.colour,
                )
            )

    if not one_shot:
        return total_content

def ask_input(msg, colour="ansigreen"):
    return prompt(HTML(f"<{colour}><b>{msg}</b></{colour}>"))