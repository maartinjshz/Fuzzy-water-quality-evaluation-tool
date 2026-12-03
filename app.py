import sys
import traceback
import os
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import pandas as pd

from shiny import App, ui, render, reactive, req
 
from src.config.evaluation_data.settings import (
    DEFAULTS,
    DEFAULT_SETTINGS,
    InferenceSettings,
    Settings,
    save_settings,
)
from src.evaluation.run_evaluation import run_evaluation

STATION_COL = "Novērojumu stacija"
DATE_COL = "Datums"

inf = DEFAULTS.inference

d = os.path.join(os.path.dirname(__file__), "src", "config", "evaluation_data")
print("DIR:", d, os.path.isdir(d), flush=True)
print("FILES:", os.listdir(d) if os.path.isdir(d) else "missing", flush=True)

APP_DIR = Path(__file__).resolve().parent
ABOUT_TEXT = (APP_DIR / "docs" /  "about.md").read_text(encoding="utf-8")
METHODOLOGY_TEXT = (APP_DIR / "docs" / "methodology.md").read_text(encoding="utf-8")
DUMMY_PHCH_FILE = APP_DIR / "src" / "dummy_data" / "phchem_dummy_data.csv"
DUMMY_BIOLOGY_FILE = APP_DIR / "src" / "dummy_data" / "Biology_data_dummy.xlsx"

app_ui = ui.page_navbar(
    ui.nav_panel(
        "Evaluation",
        ui.layout_sidebar(
            ui.sidebar(
                ui.input_file("file_phchem", "Physico-chemical data (.csv / .xlsx)",
                              accept=[".csv", ".xlsx"]),
                ui.output_ui("phchem_file_status"),
                ui.input_file("file_biology", "Biology data (.xlsx)", accept=[".xlsx"]),
                ui.output_ui("biology_file_status"),
                ui.input_action_button("load_dummy_data", "Import dummy data"),
                ui.input_select("station", "Station", choices=[]),
                ui.input_select("year", "Year", choices=[]),
                
                ui.accordion(                           
                    ui.accordion_panel(                #    above the evaluate button
                        "Inference settings",
                        ui.input_select("type_of_modifier", "Modifier type",
                                        choices=["altm", 'atm', 'atl'], selected=inf.type_of_modifier),
                        ui.input_select(
                            "type_of_tnorm", "T-norm",
                            choices=["luk", "prod", 'min'],              
                            selected=inf.type_of_tnorm,
                        ),
                        ui.input_numeric(
                            "number_of_grid_points", "Grid points",
                            value=inf.number_of_grid_points, min=10, max=5000, step=10,
                        ),
                        ui.input_switch(
                            "aggregate_with_same_tnorm", "Aggregate with same t-norm",
                            value=inf.aggregate_with_same_tnorm,
                        ),
                        ui.input_action_button("reset_settings", "Reset to defaults"),
                        ui.output_text("settings_status"),
                    ),
                    open=False,
                ),
                
                ui.input_action_button("evaluate", "Perform evaluation", class_="btn-primary"),
                width=320,
            ),
            ui.layout_columns(
                ui.card(ui.card_header("Physico-chemical"), ui.output_plot("plot_phchem")),
                ui.card(ui.card_header("Biology"), ui.output_plot("plot_biology")),
                col_widths=(6, 6),
            ),
            
            ui.layout_columns(
                            ui.card(ui.card_header("Final quality"), ui.output_plot("plot_total")),
                            ui.card(ui.card_header("Results"), ui.output_code("result_text")),
                            col_widths=(6, 6),
                        ),
            ui.card(ui.card_header("Error details"), ui.output_code("error_box")),
        ),
    ),
    ui.nav_panel("About", ui.markdown(ABOUT_TEXT)),
    ui.nav_panel("Methodology", ui.markdown(METHODOLOGY_TEXT)),
    title="Water quality evaluation",
)


def server(input, output, session):
    error_log = reactive.value("")
    settings_message = reactive.value("Changes are saved automatically.")
    active_settings = reactive.value(DEFAULTS)
    dummy_phchem_data = reactive.value(None)
    dummy_biology_data = reactive.value(None)
    use_dummy_phchem = reactive.value(False)
    use_dummy_biology = reactive.value(False)

    def report_error(context, error):
        tb = traceback.format_exc()          # the full traceback
        print(f"[{context}]\n{tb}", file=sys.stderr, flush=True)
        error_log.set(f"[{context}]\n{tb}")
        ui.modal_show(
            ui.modal(
                ui.p(f"{context}: {error}"),
                title="Error",
                footer=ui.modal_button("Close"),
                easy_close=True,
            ),
            session=session,
        )

    @render.text
    def error_box():
        return error_log.get() or "No errors."

    @render.text
    def settings_status():
        return settings_message.get()

    @render.ui
    def phchem_file_status():
        if use_dummy_phchem.get():
            return ui.div(
                f"Demo data loaded: {DUMMY_PHCH_FILE.name}",
                class_="text-success fw-semibold",
                role="status",
            )

        files = input.file_phchem()
        if files:
            return ui.div(
                f"Uploaded: {files[0]['name']}",
                class_="text-success fw-semibold",
                role="status",
            )
        return ui.div(
            "No file loaded",
            class_="text-muted",
            role="status",
        )

    @render.ui
    def biology_file_status():
        if use_dummy_biology.get():
            return ui.div(
                f"Demo data loaded: {DUMMY_BIOLOGY_FILE.name}",
                class_="text-success fw-semibold",
                role="status",
            )

        files = input.file_biology()
        if files:
            return ui.div(
                f"Uploaded: {files[0]['name']}",
                class_="text-success fw-semibold",
                role="status",
            )
        return ui.div(
            "No file loaded",
            class_="text-muted",
            role="status",
        )

    @reactive.effect
    @reactive.event(input.load_dummy_data)
    def _load_dummy_data():
        try:
            if not DUMMY_PHCH_FILE.is_file():
                raise FileNotFoundError(f"Dummy chemistry file not found: {DUMMY_PHCH_FILE}")
            if not DUMMY_BIOLOGY_FILE.is_file():
                raise FileNotFoundError(f"Dummy biology workbook not found: {DUMMY_BIOLOGY_FILE}")

            chemistry_data = pd.read_csv(
                DUMMY_PHCH_FILE,
                encoding="utf-8-sig",
                sep=None,
                engine="python",
            )
            biology_data = pd.read_excel(DUMMY_BIOLOGY_FILE, sheet_name=None)
            dummy_phchem_data.set(chemistry_data)
            dummy_biology_data.set(biology_data)
            use_dummy_phchem.set(True)
            use_dummy_biology.set(True)
            ui.notification_show("Dummy data imported.", type="message")
        except Exception as error:
            report_error("Importing dummy data", error)
            ui.notification_show(f"Could not import dummy data: {error}", type="error")

    @reactive.effect
    def _use_uploaded_phchem_file():
        if input.file_phchem():
            use_dummy_phchem.set(False)

    @reactive.effect
    def _use_uploaded_biology_file():
        if input.file_biology():
            use_dummy_biology.set(False)

    @reactive.effect
    def _save_inference_settings():
        try:
            grid_points = input.number_of_grid_points()
            if grid_points is None or int(grid_points) != grid_points:
                raise ValueError("Grid points must be a whole number.")

            settings = Settings(
                inference=InferenceSettings(
                    type_of_modifier=input.type_of_modifier(),
                    number_of_grid_points=int(grid_points),
                    type_of_tnorm=input.type_of_tnorm(),
                    aggregate_with_same_tnorm=input.aggregate_with_same_tnorm(),
                )
            )
            save_settings(settings)
            active_settings.set(settings)
            settings_message.set("Settings saved.")
        except (OSError, TypeError, ValueError) as error:
            report_error("Saving inference settings", error)
            settings_message.set(f"Could not save settings: {error}")

    @reactive.effect
    @reactive.event(input.reset_settings)
    def _reset_inference_settings():
        defaults = DEFAULT_SETTINGS
        ui.update_select(
            "type_of_modifier", selected=defaults.inference.type_of_modifier
        )
        ui.update_select("type_of_tnorm", selected=defaults.inference.type_of_tnorm)
        ui.update_numeric(
            "number_of_grid_points",
            value=defaults.inference.number_of_grid_points,
        )
        ui.update_switch(
            "aggregate_with_same_tnorm",
            value=defaults.inference.aggregate_with_same_tnorm,
        )
        active_settings.set(defaults)
        try:
            save_settings(defaults)
            settings_message.set("Settings reset to defaults and saved.")
        except (OSError, TypeError, ValueError) as error:
            report_error("Resetting inference settings", error)
            settings_message.set(f"Could not save reset settings: {error}")
    # ---------- data loading ----------
    @reactive.calc
    def phchem_df():
        if use_dummy_phchem.get():
            return dummy_phchem_data.get()

        f = input.file_phchem()
        req(f)
        f = f[0]
        try:
            if f["name"].lower().endswith(".csv"):
                return pd.read_csv(f["datapath"], encoding="utf-8-sig",
                                   sep=None, engine="python")
            return pd.read_excel(f["datapath"])
        except Exception as e:
            report_error(f"Reading phchem file: {f['name']}", e)
            req(False)

    @reactive.calc
    def biology_df():
        if use_dummy_biology.get():
            return dummy_biology_data.get()

        f = input.file_biology()
        req(f)
        f = f[0]
        try:
            if not f["name"].lower().endswith(".xlsx"):
                raise ValueError("Please select an Excel (.xlsx) file.")
            return pd.read_excel(f["datapath"], sheet_name=None)  # dict of sheets
        except Exception as e:
            report_error(f"Reading biology file: {f['name']}", e)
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
        error_log.set("")
        missing_files = []
        if not use_dummy_phchem.get() and not input.file_phchem():
            missing_files.append("physico-chemical")
        if not use_dummy_biology.get() and not input.file_biology():
            missing_files.append("biology")
        if missing_files:
            ui.notification_show(
                f"Please select both data files before evaluating. Missing: {', '.join(missing_files)}.",
                type="warning",
            )
            req(False)

        df = filtered_df()
        bio = biology_df()
        try:
            return run_evaluation(
                df, bio, input.station(), input.year(), active_settings.get()
            )
        except Exception as e:
            report_error("run_evaluation", e)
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

    def draw(result, plot_x_axis = ''):
        req(result is not None and hasattr(result, "plot"))
        fig = Figure()
        ax = fig.subplots()
        result.plot(ax=ax, title=" ", x_label=plot_x_axis, y_label="Membership degree")
        return fig

    @render.plot
    def plot_phchem():
        return draw(evaluation()[0], "Ph-Chemistry quality")

    @render.plot
    def plot_biology():
        return draw(evaluation()[1], "Biology quality")

    @render.plot
    def plot_total():
        return draw(evaluation()[2], "Water quality")


app = App(app_ui, server)