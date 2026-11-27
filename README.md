# Fuzzy water quality evaluation tool

Shiny for Python app that evaluates the ecological quality of surface water
bodies (physico-chemical and biological elements) from monitoring data, and
combines the results into a final quality class.

Live app: https://zemarins.shinyapps.io/Water_quality_evaluation/
Methodology: *Ekoloģiskās kvalitātes novērtēšanas metodika* (C13D6)

## Requirements

- Python 3.12 (shinyapps.io supports 3.7 to 3.12, so don't use 3.13+)
- Packages listed in `requirements.txt`

## Setup

```bat
conda create -n water_quality_evaluation_app python=3.12
conda activate water_quality_evaluation_app
pip install -r requirements.txt
```

## Run locally

```bat
shiny run --reload --launch-browser app.py
```

The app opens at http://127.0.0.1:8000.

## Project structure

```
app.py                      Shiny UI and server
about.md                    Text of the About page
requirements.txt
src/
├── evaluation/             Evaluation logic (no UI code)
│   ├── run_evaluation.py
│   └── biology/
└── config/
    └── evaluation_data/    Reference tables (CSV/XLSX)
```

## Input data

The current implementation uses data with column names in Latvian.

**Physico-chemical file** (`.csv` or `.xlsx`)
- Required columns: `Novērojumu stacija`, `Datums`, <other columns>

**Biology file** (`.xlsx`)
- Required sheets: `Zoobentoss`, `Makrofīti_upes`, `Makrofīti_ezeri`,
  `Fitoplanktons`, `Fitobentoss`

## Reference data

The tables in `src/config/evaluation_data/` are the evaluation settings.
- To change them for everyone, edit the file and redeploy.
- File names are case-sensitive on the server (Linux). Use the exact name
  in the code, for example `ips_index_values.csv`.
- Read them through `Path(__file__)`-based paths, never relative paths such
  as `"src/config/..."`.

## Deployment (shinyapps.io)

```bat
pip install rsconnect-python
rsconnect add --account <ACCOUNT> --name <ACCOUNT> --token <TOKEN> --secret <SECRET>
rsconnect deploy shiny . --name <ACCOUNT> --title Water_quality_evaluation
```

- Deploy from the Python 3.12 environment.
- Never commit the token or secret.
- To debug a deployed app, check **Logs** in the shinyapps.io dashboard.

## Known limitations

- Hydromorphological quality is not assessed. That section of the
  methodology is still under development [2].
- <other limitations>

## References

The current implementation is based on the methodology found in the report 

* LVĢMC, 2025.  [Ūdensobjektu ekoloģiskās kvalitātes novērtējums Gaujas,
  Daugavas, Lielupes un Ventas upju baseinu apgabalos](https://goodwater.lv/wp-content/uploads/2026/06/C13D6_Deliverable_ekologiska_kvalitate.pdf), LIFE GoodWater IP, Rīga, 134. lpp.  

## License

The source code is released under the [MIT License](LICENSE).
The methodology and the reference tables derived from it are described below.

<!-- ## Author

<name, institution, email> -->