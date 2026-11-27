import sys
from pathlib import Path
import pandas as pd
from PySide6.QtWidgets import QFileDialog, QPushButton, QComboBox, QLabel, QTextEdit
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile
from PySide6.QtWidgets import QWidget, QVBoxLayout

from src.widgets.mpl_canvas import MplCanvas 
from src.evaluation.run_evaluation import run_evaluation
 

class AppWindow:
    def __init__(self):
        # 1. Load the UI file (adjusted path from src/widgets/ up to src/ui/)
        loader = QUiLoader()
        ui_path = Path(__file__).resolve().parent.parent / "ui" / "main_window.ui"
        
        file = QFile(str(ui_path))
        if not file.open(QFile.ReadOnly):
            print(f"Failed to open {ui_path}")
            return
            
        self.window = loader.load(file)
        file.close()

        if self.window is None:
            print(loader.errorString())
            return

        # 2. Find widgets using their exact object names from Qt Designer
        self.biology_container = self.window.findChild(QWidget, "biology_widget")
        self.btn_biology = self.window.findChild(QPushButton, "btn_browse_biology")
        self.lbl_biology = self.window.findChild(QLabel, "lbl_biology_status")
        
        self.ph_chem_container = self.window.findChild(QWidget, "physical_chemistry_widget")
        self.btn_ph_chem = self.window.findChild(QPushButton, "btn_browse_physchemistry")
        self.lbl_ph_chem = self.window.findChild(QLabel, "lbl_physchemistry_status")
        
        self.final_eval_container = self.window.findChild(QWidget, "final_quality_widget")
        
        self.dropdown_station = self.window.findChild(QComboBox, "combo_station")
        self.dropdown_year = self.window.findChild(QComboBox, "combo_year")
        self.btn_evaluate = self.window.findChild(QPushButton, "btn_perofm_evaluate")  
        
        self.result_widget = self.window.findChild(QTextEdit, "result_widget")

        # 2. Add it to your layout (this automatically sets the parent to your window)
        if self.result_widget:
            self.result_widget.setReadOnly(True)
            self.result_widget.setPlainText("System ready.")
 
        
        # 3. Connect Signals to Slots
        if self.btn_biology:
            self.btn_biology.clicked.connect(self.on_browse_biology_clicked)

        if self.btn_ph_chem:
            self.btn_ph_chem.clicked.connect(self.on_browse_ph_chem_clicked)

        if self.dropdown_station:
            self.dropdown_station.currentIndexChanged.connect(self.on_station_changed)
        
        if self.dropdown_year:
            self.dropdown_year.currentIndexChanged.connect(self.on_selection_changed)

        if self.btn_evaluate:
            self.btn_evaluate.clicked.connect(self.on_perform_evaluate_clicked)

        # Store dataframe reference for later use (like plotting!)
        # self.biology_df = None
        self.phchem_df = None
        
        self.canvas_phchem = MplCanvas(self.window, width=5, height=4, dpi=100)
        self.canvas_biology = MplCanvas(self.window, width=5, height=4, dpi=100)
        self.final_quality_canvas = MplCanvas(self.window, width=5, height=4, dpi=100)
        
        # 3. Add the canvas to the physical_chemistry_widget using a layout
        if self.ph_chem_container:
            layout_phchem = QVBoxLayout(self.ph_chem_container)
            layout_phchem.addWidget(self.canvas_phchem)
            layout_phchem.setContentsMargins(0, 0, 0, 0)


        if self.biology_container:
            layout_biology = QVBoxLayout(self.biology_container)
            layout_biology.addWidget(self.canvas_biology)
            layout_biology.setContentsMargins(0, 0, 0, 0)
            
        if self.final_eval_container:
                    final_quality_canvas = QVBoxLayout(self.final_eval_container)
                    final_quality_canvas.addWidget(self.final_quality_canvas)
                    final_quality_canvas.setContentsMargins(0, 0, 0, 0)

    def on_browse_ph_chem_clicked(self):
            """Triggered when the ph_chem file button is clicked"""
            file_name, _ = QFileDialog.getOpenFileName(
                self.window, "Select ph_chem Data File", "", "Data Files (*.csv *.xlsx)"
            )
            
            if file_name:
                print(f"Selected file: {file_name}")
                
                if self.lbl_ph_chem:
                    self.lbl_ph_chem.setText(Path(file_name).name)
                
                try:
                    if file_name.endswith('.csv'):
                        self.phchem_df = pd.read_csv(file_name,
                                                      encoding='utf-8-sig',
                                                      sep=None, 
                                                      engine='python')
                        
                    else:
                        self.phchem_df = pd.read_excel(file_name)
                    
                    print("Data loaded successfully! Total rows:", len(self.phchem_df))
                    
                    # Populate station dropdown automatically
                    if 'Novērojumu stacija' in self.phchem_df.columns:
                        stations = self.phchem_df['Novērojumu stacija'].dropna().unique().tolist()
                        
                        if self.dropdown_station:
                            self.dropdown_station.clear()
                            self.dropdown_station.addItems([str(s) for s in stations])
                            print(f"Populated dropdown with stations: {stations}")
                    else:
                        print("Error: Could not find a 'Station' column in this file.")
                    
                    if 'Datums' in self.phchem_df.columns:
                        # Convert 'Date' column to datetime, extract year, drop blanks, convert to sorted list of strings
                        years_series = pd.to_datetime(self.phchem_df['Datums'], errors='coerce').dt.year
                        years = sorted([int(y) for y in years_series.dropna().unique()])
                        
                        if self.dropdown_year:
                            self.dropdown_year.clear()
                            self.dropdown_year.addItems([str(y) for y in years])
                            print(f"Populated year dropdown with: {years}")
                    else:
                        print("Error: Could not find a 'Date' column.")
                    
                except Exception as e:
                    print(f"Failed to read file: {e}")
    
    
    def on_browse_biology_clicked(self):
        """Triggered when the biology file button is clicked"""
        file_name, _ = QFileDialog.getOpenFileName(
            self.window, "Select Biology Data File", "", "Data Files (*.csv *.xlsx)"
        )
        
        if file_name:
            print(f"Selected file: {file_name}")
            
            if self.lbl_biology:
                self.lbl_biology.setText(Path(file_name).name)
            
            try:
                if file_name.endswith('.xlsx'):
                    self.biology_df = pd.read_excel(file_name, sheet_name=None)
                else:
                    raise ValueError("Unsupported file format. Please select an Excel (.xlsx) file.")    
                
                print("Data loaded successfully!")                
                
            except Exception as e:
                print(f"Failed to read file: {e}")
                
            # try:
            #     self.zoobentoss = self.biology_df.get('Zoobentoss')
            #     self.makrophytes_river = self.biology_df.get('Makrofīti_upes')
            #     self.makrophytes_lake = self.biology_df.get('Makrofīti_ezeri')
            #     self.fitoplanktons = self.biology_df.get('Fitoplanktons')
            #     self.fitobentoss = self.biology_df.get('Fitobentoss')
            # except Exception as e:
            #     print(f"Failed to process biology data: {e}")
                

    def on_station_changed(self, index):
        """Triggered when a different station is selected from the dropdown"""
        if self.dropdown_station:
            selected_station = self.dropdown_station.currentText()
            print(f"Station changed to: {selected_station}")
            
            # If you want to filter your dataframe by this station later:
            if self.phchem_df is not None and 'Novērojumu stacija' in self.phchem_df.columns:
                filtered_df = self.phchem_df[self.phchem_df['Novērojumu stacija'] == selected_station]
                print(f"Filtered rows for this station: {len(filtered_df)}")
                
    def on_selection_changed(self, index):
        """Triggered whenever station or year selection changes"""
        if self.phchem_df is None:
            return

        # Get current values from both dropdowns safely
        selected_station = self.dropdown_station.currentText() if self.dropdown_station else None
        selected_year = self.dropdown_year.currentText() if self.dropdown_year else None

        if selected_station and selected_year:
            # Create a temporary Year column for filtering if it doesn't exist yet
            df = self.phchem_df.copy()
            df['Extracted_Year'] = pd.to_datetime(df['Datums'], errors='coerce').dt.year.astype(str)

            # Filter rows that match both the selected station AND the selected year
            filtered_df = df[
                (df['Novērojumu stacija'].astype(str) == selected_station) & 
                (df['Extracted_Year'] == selected_year)
            ]

            print(f"Active Filter -> Station: {selected_station} | Year: {selected_year}")
            print(f"Matching data points found: {len(filtered_df)}")
            
            # --- NEXT STEP: Pass filtered_df into your Matplotlib plotting function here! ---
    
    def on_perform_evaluate_clicked(self):
        """Triggered when the 'btn_perofm_evaluate' button is pressed"""
        if self.phchem_df is None:
            print("Error: No data loaded yet. Please select a file first.")
            return

        self.result_widget.setPlainText("Starting evaluation...")

        # 1. Get the currently selected station and year from the dropdowns
        selected_station = self.dropdown_station.currentText() if self.dropdown_station else None
        selected_year = self.dropdown_year.currentText() if self.dropdown_year else None

        if not selected_station or not selected_year:
            print("Error: Please make sure both a station and a year are selected.")
            return

        # 2. Filter the DataFrame for all rows matching this specific station and year
        df = self.phchem_df.copy()
        df['Extracted_Year'] = pd.to_datetime(df['Datums'], errors='coerce').dt.year.astype(str)

        filtered_df = df[
            (df['Novērojumu stacija'].astype(str) == selected_station) & 
            (df['Extracted_Year'] == selected_year)
        ]

        print(f"\n--- Triggering Evaluation ---")
        print(f"Station: {selected_station} | Year: {selected_year}")
        print(f"Total rows passing to evaluation: {len(filtered_df)}")

        # 3. Pass the filtered data into your evaluation function
        evaluation_result_phchem, evaluation_result_biology, total_result = run_evaluation(filtered_df, self.biology_df, selected_station, selected_year)
 
        self.result_widget.append(f"The Mean of Maxima for Physico-Chemical is: {evaluation_result_phchem.mean_of_maxima}")
        self.result_widget.append(f"The Mean of Minima for Biology is: {evaluation_result_biology.mean_of_maxima}")
        self.result_widget.append(f"The Total Quality Evaluation is: {total_result.mean_of_maxima}")

        if evaluation_result_phchem and hasattr(evaluation_result_phchem, 'plot'):
            # Pass the embedded canvas axes into the custom class's plot method
            evaluation_result_phchem.plot(ax=self.canvas_phchem.axes, title = ' ', x_label = '', y_label = '')
            
            # Refresh the canvas to display the updated plot
            self.canvas_phchem.draw()
            print("Plot successfully updated inside physical_`chemistry_widget!")
    
        if evaluation_result_biology and hasattr(evaluation_result_biology, 'plot'):
                    # Pass the embedded canvas axes into the custom class's plot method
                    evaluation_result_biology.plot(ax=self.canvas_biology.axes, title = ' ', x_label = '', y_label = '')
                    
                    # Refresh the canvas to display the updated plot
                    self.canvas_biology.draw()
                    print("Plot successfully updated inside physical_`chemistry_widget!")
    
        if total_result and hasattr(total_result, 'plot'):
                    # Pass the embedded canvas axes into the custom class's plot method
                    total_result.plot(ax=self.final_quality_canvas.axes, title = ' ', x_label = '', y_label = '')
                    
                    # Refresh the canvas to display the updated plot
                    self.final_quality_canvas.draw()
                    print("Plot successfully updated inside final quality widget!")

    def show(self):
        self.window.show()