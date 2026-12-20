"""CSV and PDF report generation for simulation projections and OR-Tools portfolios."""

import csv
import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_projections_csv(sim_summary: dict[str, Any], run_uuid: str) -> str:
    """Serialize player fantasy projections to CSV."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "run_uuid",
            "player_name",
            "team_side",
            "role",
            "expected_points",
            "median_points",
            "p10_points",
            "p90_points",
            "consistency",
            "failure_probability",
            "high_score_probability",
            "confidence_level",
            "data_quality",
        ]
    )
    for p in sim_summary.get("player_projections", []):
        writer.writerow(
            [
                run_uuid,
                p["player_name"],
                p["team_side"],
                p["role"],
                p["expected_points"],
                p["median_points"],
                p["p10_points"],
                p["p90_points"],
                p["consistency"],
                p["failure_probability"],
                p["high_score_probability"],
                p["confidence_level"],
                p["data_quality"],
            ]
        )
    return output.getvalue()


def generate_portfolio_csv(portfolio: dict[str, Any]) -> str:
    """Serialize OR-Tools generated team portfolio to CSV."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "team_number",
            "strategy",
            "scenario_tag",
            "captain",
            "vice_captain",
            "projected_score",
            "ceiling_score",
            "players",
            "explanation",
        ]
    )
    for t in portfolio.get("teams", []):
        player_names = ", ".join(p["player_name"] for p in t.get("players", []))
        writer.writerow(
            [
                t["team_number"],
                t["strategy"],
                t["scenario_tag"],
                t["captain_name"],
                t["vice_captain_name"],
                t["projected_score"],
                t["ceiling_score"],
                player_names,
                t["explanation"],
            ]
        )
    return output.getvalue()


def generate_simulation_pdf(sim_summary: dict[str, Any], run_uuid: str) -> bytes:
    """Generate a structured PDF intelligence report for a simulation run."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    fixture = f"{sim_summary.get('home_team', 'Home')} vs {sim_summary.get('away_team', 'Away')}"
    story.append(Paragraph("CRICKET IQ - Match Simulation & Projection Report", styles["Title"]))
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            f"<b>Fixture:</b> {fixture} | <b>League:</b> {sim_summary.get('league_code', 'T20')} | "
            f"<b>Batches:</b> {sim_summary.get('batches', 0)} | <b>Run UUID:</b> {run_uuid}",
            styles["Normal"],
        )
    )
    story.append(Spacer(1, 12))

    inn1 = sim_summary.get("innings_1_summary", {})
    inn2 = sim_summary.get("innings_2_summary", {})
    summary_table = Table(
        [
            ["Metric", "Value"],
            ["Home Win Probability", f"{round(sim_summary.get('home_win_probability', 0) * 100, 1)}%"],
            ["Away Win Probability", f"{round(sim_summary.get('away_win_probability', 0) * 100, 1)}%"],
            ["1st Innings (P10 / P50 / P90)", f"{inn1.get('p10')} / {inn1.get('p50')} / {inn1.get('p90')}"],
            ["2nd Innings (P10 / P50 / P90)", f"{inn2.get('p10')} / {inn2.get('p50')} / {inn2.get('p90')}"],
        ],
        colWidths=[220, 260],
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0E131B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#00FF87")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 16))

    story.append(Paragraph("Player Fantasy Projections", styles["Heading2"]))
    proj_rows = [["Player", "Side", "Exp", "P10", "P50", "P90", "Quality"]]
    for p in sim_summary.get("player_projections", [])[:22]:
        proj_rows.append(
            [
                p["player_name"],
                p["team_side"],
                str(p["expected_points"]),
                str(p["p10_points"]),
                str(p["median_points"]),
                str(p["p90_points"]),
                p["data_quality"],
            ]
        )
    proj_table = Table(proj_rows, colWidths=[130, 55, 50, 50, 50, 50, 95])
    proj_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0E131B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#00D2FF")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(proj_table)
    doc.build(story)
    return buf.getvalue()
