import pandas as pd
import numpy as np

from src.evaluation.evaluate_pyschemistry import perform_physchemical_evaluation
from src.evaluation.biology.evaluate_biology_quality import perform_biology_evaluation

from fuzzy_inference.rule_bases.Implicative_model import ImplicativeInferenceSystem

def run_evaluation(filtered_df, biology_data, selected_station, selected_year, settings):
    
    try:
        zoobentoss = biology_data.get('Zoobentoss')
        makrophytes_river = biology_data.get('Makrofīti_upes')
        makrophytes_lake = biology_data.get('Makrofīti_ezeri')
        fitoplanktons = biology_data.get('Fitoplanktons')
        fitobentoss = biology_data.get('Fitobentoss')
        hlorophyl = biology_data.get('Hlorofils')
    except Exception as e:
        print(f"Failed to process biology data: {e}")
    
    ms_tips_list = None
    station_columns = (
        "Stacijas nosaukums",
        "Satcijas nosaukums",
        "Novērojumu stacija",
    )
    for sheet in biology_data.values():
        if not isinstance(sheet, pd.DataFrame) or "MS tips" not in sheet.columns:
            continue

        station_column = next(
            (column for column in station_columns if column in sheet.columns),
            None,
        )
        if station_column is None:
            continue

        matching_tips = sheet.loc[
            sheet[station_column] == selected_station,
            "MS tips",
        ].dropna()
        if not matching_tips.empty:
            ms_tips_list = matching_tips.iloc[0]
            break

    if ms_tips_list is None:
        raise ValueError(
            f"No biology data with selected station be found:  "
            f"{selected_station!r}."
        )
 
    water_class = ms_tips_list[0]
    water_type = int(ms_tips_list[1])

    Biology_results, crisp_biology = perform_biology_evaluation(
        zoobentoss, makrophytes_river,
        makrophytes_lake, fitoplanktons, hlorophyl,
        fitobentoss, selected_year,
        selected_station, water_type, water_class,
        settings.inference
    )

    physCemistry_results = perform_physchemical_evaluation(filtered_df, water_class, water_type, settings.inference)

    print(f"For Biology: makrofīti: {crisp_biology[0]}, zoobentoss: {crisp_biology[1]}, IPS index: {crisp_biology[2]}")
    
    mapping = np.array([[1, 2, 3, 4, 5],
                        [2, 2, 3, 4, 5],
                        [3, 3, 3, 4, 5],
                        [3, 3, 3, 4, 5],
                        [3, 3, 3, 4, 5]]) - 1
    
    quality_grid = np.array([[0, 0.25, 0.5, 0.75, 1.0],
                             [0, 0.25, 0.5, 0.75, 1.0]])
    total_quality_eval_syst = ImplicativeInferenceSystem(quality_grid, type_of_modifier= settings.inference.type_of_modifier,
                                                    number_of_grid_points= settings.inference.number_of_grid_points,
                                                    type_of_input_funs='Gaussian',
                                                    type_of_tnorm= settings.inference.type_of_tnorm, 
                                                    aggregate_with_same_tnorm= settings.inference.aggregate_with_same_tnorm,
                                                    mapping_to_consequent=lambda x: mapping[int(x[0]), int(x[1])])
        
    total_result = total_quality_eval_syst.inference(np.array([1 - physCemistry_results.mean_of_maxima, 1 - Biology_results.mean_of_maxima]))
    
    return physCemistry_results, Biology_results, -1 * (total_result-1)