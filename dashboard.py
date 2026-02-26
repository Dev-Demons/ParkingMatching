"""
Parking Quote Dashboard
Reads output files and renders a rich terminal UI.

Usage:
    python -m parking_matching.dashboard
    python -m parking_matching.dashboard --airports JFK LGA --start 2026-02-26 --end 2026-02-27 --run
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from rich import box
from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

OUTPUT_DIR = Path(__file__).parent / "output"
console = Console()


def load_json(filename: str) -> list:
    path = OUTPUT_DIR / filename
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def render_summary(normalized: list, matches: list, aggregated: list) -> None:
    providers = {}
    airports = set()
    for lot in normalized:
        p = lot["provider"]
        providers[p] = providers.get(p, 0) + 1
        airports.add(lot["airport_code"])

    panels = []
    for provider, count in sorted(providers.items()):
        color = {
            "spothero": "green",
            "airportparking": "blue",
            "parkwhiz": "magenta",
            "cheapairportparking": "yellow",
        }.get(provider, "white")
        panels.append(Panel(
            f"[bold]{count}[/bold] lots",
            title=f"[{color}]{provider}[/{color}]",
            width=22,
        ))

    panels.append(Panel(f"[bold]{len(matches)}[/bold] matched pairs",  title="[cyan]matches[/cyan]",    width=22))
    panels.append(Panel(f"[bold]{len(aggregated)}[/bold] facilities",   title="[cyan]aggregated[/cyan]", width=22))

    console.print()
    console.print(Panel(
        Columns(panels),
        title=f"[bold white] Parking Quote Aggregator — {', '.join(sorted(airports))} [/bold white]",
        border_style="bright_blue",
    ))


def render_aggregated(aggregated: list) -> None:
    if not aggregated:
        console.print("[yellow]No aggregated data found.[/yellow]")
        return

    # Group by airport
    by_airport: dict[str, list] = {}
    for fac in aggregated:
        by_airport.setdefault(fac["airport_code"], []).append(fac)

    for airport, facilities in sorted(by_airport.items()):
        table = Table(
            title=f"[bold]{airport} — Matched Facilities[/bold]",
            box=box.ROUNDED,
            show_lines=True,
            header_style="bold cyan",
            min_width=80,
        )
        table.add_column("Facility",         style="white",   min_width=35)
        table.add_column("AirportParking",   justify="right", style="blue")
        table.add_column("SpotHero",         justify="right", style="green")
        table.add_column("ParkWhiz",         justify="right", style="magenta")
        table.add_column("CheapAirportPkg",  justify="right", style="yellow")
        table.add_column("Cheapest",         justify="center", style="bold green")
        table.add_column("Score",            justify="right", style="dim")

        for fac in sorted(facilities, key=lambda x: x.get("confidence_score", 0), reverse=True):
            providers = fac.get("providers", {})

            def fmt(key):
                val = providers.get(key)
                return f"${val:.2f}" if val is not None else "[dim]—[/dim]"

            cheapest = fac.get("cheapest_provider", "")
            score    = fac.get("confidence_score", 0)

            score_color = "green" if score >= 0.85 else "yellow" if score >= 0.75 else "red"

            table.add_row(
                fac.get("canonical_name", ""),
                fmt("airportparking"),
                fmt("spothero"),
                fmt("parkwhiz"),
                fmt("cheapairportparking"),
                cheapest,
                f"[{score_color}]{score:.2f}[/{score_color}]",
            )

        console.print(table)
        console.print()


def render_matches(matches: list) -> None:
    if not matches:
        console.print("[yellow]No matches found.[/yellow]")
        return

    table = Table(
        title="[bold]Cross-Provider Matches[/bold]",
        box=box.ROUNDED,
        show_lines=True,
        header_style="bold cyan",
        min_width=90,
    )
    table.add_column("Lot A",          style="blue",    min_width=30)
    table.add_column("Lot B",          style="green",   min_width=30)
    table.add_column("Score",          justify="right")
    table.add_column("Distance (m)",   justify="right", style="dim")
    table.add_column("Name Sim",       justify="right", style="dim")
    table.add_column("Method",         justify="center", style="dim")

    for m in sorted(matches, key=lambda x: x.get("score", 0), reverse=True):
        score = m.get("score", 0)
        score_color = "green" if score >= 0.85 else "yellow" if score >= 0.75 else "red"
        dist = m.get("geo_distance_meters")
        dist_str = f"{dist:.1f}" if dist is not None else "—"

        table.add_row(
            m.get("lot_a", ""),
            m.get("lot_b", ""),
            f"[{score_color}]{score:.3f}[/{score_color}]",
            dist_str,
            f"{m.get('name_similarity', 0):.3f}",
            m.get("match_method", ""),
        )

    console.print(table)
    console.print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Parking Quote Dashboard")
    parser.add_argument("--run", action="store_true",
                        help="Re-fetch data before displaying")
    parser.add_argument("--airports", nargs="+", default=["JFK", "LGA"])
    parser.add_argument("--start", default="2026-02-26")
    parser.add_argument("--end",   default="2026-02-27")
    args = parser.parse_args()

    if args.run:
        console.print("[bold cyan]Fetching live data...[/bold cyan]")
        cmd = [
            sys.executable, "-m", "parking_matching.main",
            "--airports", *args.airports,
            "--start", args.start,
            "--end",   args.end,
            "--clear",
        ]
        subprocess.run(cmd, cwd=Path(__file__).parent.parent)
        console.print()

    normalized  = load_json("normalized_data.json")
    matches     = load_json("matches.json")
    aggregated  = load_json("aggregated.json")

    if not normalized:
        console.print("[red]No data found. Run with --run flag to fetch live data.[/red]")
        console.print("  python -m parking_matching.dashboard --run")
        return

    render_summary(normalized, matches, aggregated)
    render_aggregated(aggregated)
    render_matches(matches)


if __name__ == "__main__":
    main()
