import sys
import traceback
import os
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import pandas as pd

from shiny import App, ui, render, reactive, req
 
from src.evaluation.run_evaluation import run_evaluation

STATION_COL = "Novērojumu stacija"
DATE_COL = "Datums"

d = os.path.join(os.path.dirname(__file__), "src", "config", "evaluation_data")
print("DIR:", d, os.path.isdir(d), flush=True)
print("FILES:", os.listdir(d) if os.path.isdir(d) else "missing", flush=True)

APP_DIR = Path(__file__).resolve().parent
ABOUT_TEXT = (APP_DIR / "about.md").read_text(encoding="utf-8")

app_ui = ui.page_navbar(
    ui.nav_panel(
        "Evaluation",
        ui.layout_sidebar(
            ui.sidebar(
                ui.input_file("file_phchem", "Physico-chemical data (.csv / .xlsx)",
                              accept=[".csv", ".xlsx"]),
                ui.input_file("file_biology", "Biology data (.xlsx)", accept=[".xlsx"]),
                ui.input_select("station", "Station", choices=[]),
                ui.input_select("year", "Year", choices=[]),
                ui.input_action_button("evaluate", "Perform evaluation", class_="btn-primary"),
                width=320,
            ),
            ui.layout_columns(
                ui.card(ui.card_header("Physico-chemical"), ui.output_plot("plot_phchem")),
                ui.card(ui.card_header("Biology"), ui.output_plot("plot_biology")),
                ui.card(ui.card_header("Final quality"), ui.output_plot("plot_total")),
                col_widths=(4, 4, 4),
            ),
            ui.card(ui.card_header("Results"), ui.output_code("result_text")),
            ui.card(ui.card_header("Error details"), ui.output_code("error_box")),
        ),
    ),
    ui.nav_panel("About", ui.markdown(ABOUT_TEXT)),
    title="Water quality evaluation",
)


def server(input, output, session):
    error_log = reactive.value("")

    def report_error(context):
        tb = traceback.format_exc()          # the full traceback
        print(f"[{context}]\n{tb}", file=sys.stderr, flush=True)
        error_log.set(f"[{context}]\n{tb}")

    @render.text
    def error_box():
        return error_log.get() or "No errors."
    # ---------- data loading ----------
    @reactive.calc
    def phchem_df():
        f = input.file_phchem()
        req(f)
        f = f[0]
        try:
            if f["name"].lower().endswith(".csv"):
                return pd.read_csv(f["datapath"], encoding="utf-8-sig",
                                   sep=None, engine="python")
            return pd.read_excel(f["datapath"])
        except Exception as e:
            report_error(f"Reading phchem file: {f['name']}")
            req(False)

    @reactive.calc
    def biology_df():
        f = input.file_biology()
        req(f)
        f = f[0]
        try:
            if not f["name"].lower().endswith(".xlsx"):
                raise ValueError("Please select an Excel (.xlsx) file.")
            return pd.read_excel(f["datapath"], sheet_name=None)  # dict of sheets
        except Exception as e:
            report_error(f"Reading biology file: {f['name']}")
            req(False)

    # ---------- populate dropdowns when the file changes ----------
    @reactive.effect
    def _populate_dropdowns():
        df = phchem_df()
        if STATION_COL in df.columns:
            stations = [str(s) for s in df[STATION_COL].dropna().unique()]
            ui.update_select("station", choices=stations)
        else:
            ui.notification_show(f"Column '{STATION_COL}' not found.", type="error")

        if DATE_COL in df.columns:
            years = pd.to_datetime(df[DATE_COL], errors="coerce").dt.year.dropna()
            ui.update_select("year", choices=[str(y) for y in sorted(years.unique().astype(int))])
        else:
            ui.notification_show(f"Column '{DATE_COL}' not found.", type="error")

    # ---------- filtered data (replaces on_selection_changed) ----------
    @reactive.calc
    def filtered_df():
        df = phchem_df()
        req(input.station(), input.year())
        years = pd.to_datetime(df[DATE_COL], errors="coerce").dt.year.astype("Int64").astype(str)
        return df[(df[STATION_COL].astype(str) == input.station()) & (years == input.year())]

    # ---------- evaluation (runs only on button click) ----------
    @reactive.calc
    @reactive.event(input.evaluate)
    def evaluation():
        df = filtered_df()
        bio = biology_df()
        try:
            return run_evaluation(df, bio, input.station(), input.year())
        except Exception as e:
            report_error("run_evaluation")
            req(False)

    # ---------- outputs ----------
    @render.text
    def result_text():
        if input.evaluate() == 0:
            return "System ready."
        phchem, biology, total = evaluation()
        return (
            f"The Mean of Maxima for Physico-Chemical is: {phchem.mean_of_maxima}\n"
            f"The Mean of Minima for Biology is: {biology.mean_of_maxima}\n"
            f"The Total Quality Evaluation is: {total.mean_of_maxima}"
        )

    def draw(result):
        req(result is not None and hasattr(result, "plot"))
        fig = Figure()
        ax = fig.subplots()
        result.plot(ax=ax, title=" ", x_label="", y_label="")
        return fig

    @render.plot
    def plot_phchem():
        return draw(evaluation()[0])

    @render.plot
    def plot_biology():
        return draw(evaluation()[1])

    @render.plot
    def plot_total():
        return draw(evaluation()[2])


app = App(app_ui, server)