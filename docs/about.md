# Water quality evaluation tool

This app evaluates uploaded monitoring data for a selected station and year.
The current evaluation code supports **rivers only**; selecting a lake water
body raises an error because lake evaluation is not implemented.


The current implementation is based on the methodology found in the report 

* LVĢMC, 2025.  [Ūdensobjektu ekoloģiskās kvalitātes novērtējums Gaujas,
  Daugavas, Lielupes un Ventas upju baseinu apgabalos](https://goodwater.lv/wp-content/uploads/2026/06/C13D6_Deliverable_ekologiska_kvalitate.pdf), LIFE GoodWater IP, Rīga, 134. lpp.  

The implementation can be found on github [here](https://github.com/maartinjshz/Fuzzy-water-quality-evaluation-tool). 


## How to use the app

1. Upload a physico-chemical data file (`.csv` or `.xlsx`) and a biology
   workbook (`.xlsx`), or click **Import dummy data** to load the demo files
   from `src/dummy_data/`.
2. Select a station and year from the options populated from the
   physico-chemical file.
3. Select **Perform evaluation**.
4. Review the physico-chemical, biology, and final evaluation plots and the
   summary values.

## What is evaluated

### Physico-chemical quality

The app filters the uploaded data to the selected station and year. It uses
the sample measurements and the local
`phisical_chemical_quality_intervals.csv` reference table to run a fuzzy
evaluation for the water-body type and class.

### Biological quality

For rivers, the app evaluates the biological data that is present for the
selected station and year:

- **Macrophytes:** calculates the river MIR score using the local MIR
  reference table.
- **Zoobenthos:** uses taxon and abundance data, including taxonomy retrieved
  from GBIF, in the implemented river scoring rules.
- **Phytobenthos (diatoms):** maps submitted species names to IPS reference
  species and calculates an IPS-based result using the local reference data.
- **Phytoplankton:** combines functional-group-weighted biomass with a
  chlorophyll-a score.

The available biological results are combined using fuzzy inference. The
final result then combines the physico-chemical and biological results using
the app's fuzzy rules and mapping table; it is not a simple average.

## Input data

### Physico-chemical file

Accepted formats are `.csv` and `.xlsx`. The app uses these columns:

- `Novērojumu stacija` — station selection
- `Datums` — year selection
- `Paraugs` — groups measurements into samples
- `Rādītājs` — identifies the measurement, for example `Bioķīmiskais skābekļa
  patēriņš 5 dienās`, `Amonija slāpeklis (N/NH4)`, `Kopējais slāpeklis`,
  `Izšķīdušais skābeklis`, or `Kopējais fosfors`
- `Vērtība` — measurement values

Each sample must contain one row for each of those five indicators. The
evaluation matches values by `Rādītājs`, so the input rows can be in any order.
The aliases and evaluation order are configured by `PARAMETER_INDICATORS` and
`PARAMETER_ORDER` in `src/evaluation/evaluate_pyschemistry.py`.

### Biology workbook

The workbook is read by sheet name. The current river evaluation uses:

- `Zoobentoss`
- `Makrofīti_upes`
- `Fitoplanktons`
- `Fitobentoss`
- `Hlorofils`

The code also looks up `Makrofīti_ezeri`, but does not use it in the current
river workflow. Lake evaluation is not implemented. Column names need to
match the code's expected headers, including:

- `Zoobentoss`: `Gads`, `Stacijas nosaukums`, `MS tips`, `Taksona nosaukums`,
  `Organismu skaits, eks.`
- `Makrofīti_upes`: `Gads`, `Satcijas nosaukums`, `Taksona nosaukums`,
  `Taksona sastopamības biežums`
- `Fitoplanktons`: `Gads`, `Stacijas nosaukums`, `Taksona nosaukums`,
  `Biomasa, mg/l`
- `Fitobentoss`: `Gads`, `Novērojumu stacija`, `Sugas nosaukums`,
  `Vāciņu skaits paraugā`
- `Hlorofils`: `year`, `Novērojumu stacija`, `Vērtība`

`Satcijas nosaukums` is spelled this way in the current code; changing that
header requires updating the code too.

## Results and limitations

The app displays separate plots and summary values for physico-chemical,
biological, and final quality. The calculations use local reference tables
and implemented fuzzy rules. Results depend on the input data, available
reference data, and—when zoobenthos is evaluated—access to GBIF.

This tool reports the results produced by its current implementation. It
does not currently evaluate lakes or hydromorphological quality, and its
results should not be treated as an official assessment without checking
them against the applicable methodology.
