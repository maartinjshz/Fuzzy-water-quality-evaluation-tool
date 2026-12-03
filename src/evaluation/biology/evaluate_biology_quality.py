import pandas as pd
import numpy as np
import json 
from pathlib import Path
# import pyreadr

from src.evaluation.biology.makrophytes_evaluation import evaluate_makrophytes_river
from src.evaluation.biology.biological_parameter_evaluation import evaluate_zoobenthos_quality
from src.evaluation.biology.ips_index_calculation import calculate_ips_index 
from src.evaluation.biology.matching_diatom_names import perform_diatom_matching
from src.evaluation.biology.phytoplankton import evaluate_phytoplankton_quality

from fuzzy_inference.rule_bases.Implicative_model import ImplicativeInferenceSystem
from fuzzy_inference.fuzzy_utils.fuzzy_sets import FuzzyNumber
    

# def read_biology_data(biology_data, match_ips_species_names=False):
    
        

    
#     # https://www.isprambiente.gov.it/files2025/pubblicazioni/rapporti/ispra-rapporto-408_2025.pdf
#     # https://github.com/limnolab/DiaThor/tree/master/datas
    
#     ips_index_values = pd.read_csv(
#         f'src/config/evaluation_data/IPS_index_values.csv',
#         delimiter=',', 
#         decimal=',', 
#         encoding='utf-8-sig'
#         )
    
#     # if match_ips_species_names:
#     #     # Load the mapping from a JSON file
#     #     matched_df, llm_summary = perform_diatom_matching(df_fithobentoss,
#     #                     ips_index_values,
#     #                     path_to_save=path_to_data)
        
#     #     return df_makrophytes, matched_df, df_fithobentoss, ips_index_values
        
#     return df_makrophytes, df_zoobenthos, df_fithobentoss, ips_index_values
    
def take_samples_from_df(df_makrophytes, df_zoobenthos,
                         df_fithobentoss, df_Phytoplankton,
                         df_hlorophyll,
                         year, station_name):

    def select_sample(df, year_column, station_column):
        if df is None:
            return pd.DataFrame()
        return df.loc[
            (df[year_column] == year)
            & (df[station_column] == station_name)
        ]

    df_zoobenthos_sample = select_sample(
        df_zoobenthos, "Gads", "Stacijas nosaukums"
    )
    df_makrophytes_sample = select_sample(
        df_makrophytes, "Gads", "Satcijas nosaukums"
    )
    df_fitobentos_sample = select_sample(
        df_fithobentoss, "Gads", "Novērojumu stacija"
    )
    df_Phytoplankton_sample = select_sample(
        df_Phytoplankton, "Gads", "Stacijas nosaukums"
    )
    df_hlorophyll_sample = select_sample(
        df_hlorophyll, "year", "Novērojumu stacija"
    )

    return df_makrophytes_sample, df_zoobenthos_sample, df_fitobentos_sample, df_Phytoplankton_sample, df_hlorophyll_sample

def evaluate_smaller_rivers(df_makrophytes, df_zoobenthos,
                            df_fithobentoss, df_Phytoplankton, df_hlorophyll,
                            selected_year, selected_station, river_type,
                            settings_inference,
                            match_ips_species_names = False):
    
    SRC_DIR = Path(__file__).resolve().parents[2]   # biology -> evaluation -> src
    DATA_DIR = SRC_DIR / "config" / "evaluation_data"
    ips_reference = pd.read_csv(
            DATA_DIR / "ips_index_values.csv",
            delimiter=',', 
            decimal=',', 
            encoding='utf-8-sig'
            )
    
    df_functional_groups = pd.read_excel(
        DATA_DIR / "phytoplankton_functional_groups.xlsx",
        sheet_name=None,
    )
    
    # Read the data for water quality
    # df_makrophytes, df_zoobenthos, df_fithobentoss, ips_reference = read_biology_data(biology_data, match_ips_species_names)
    df_data_list = take_samples_from_df(df_makrophytes, 
                                        df_zoobenthos, 
                                        df_fithobentoss, 
                                        df_Phytoplankton,
                                        df_hlorophyll,
                                        int(selected_year), 
                                        selected_station)
    
    df_makrophytes_sample = df_data_list[0]
    df_zoobenthos_sample = df_data_list[1]
    df_fitobentos_sample = df_data_list[2] 
    df_Phytoplankton_sample = df_data_list[3]
    df_hlorophyll_sample = df_data_list[4]

    
    
    # Evaluate macrophytes quality
    if df_makrophytes_sample.empty:
        print(f"No Makrofīti_upes data available for station {selected_station} in year {selected_year}.")
        makrophytes_results = pd.DataFrame({'EQR': [np.nan], 'crisp_evaluation': [np.nan]})
    else:
        path_to_mir_index_df = DATA_DIR / "mir indekss tabula.csv"
        makrophytes_results = evaluate_makrophytes_river(df_makrophytes_sample, path_to_mir_index_df)

    # Evaluate zoobenthos quality
    if df_zoobenthos_sample.empty:
        print(f"No Zoobentoss data available for station {selected_station} in year {selected_year}.")
        zoobenthos_results = pd.DataFrame({'total_points': [np.nan], 'crisp_evaluation': [np.nan]})
    else:
        zoobenthos_results = evaluate_zoobenthos_quality(river_type, df_zoobenthos_sample)

    # Calculate IPS index
    if df_fitobentos_sample.empty:
        print(f"No Fitobentoss data available for station {selected_station} in year {selected_year}.")
        ips_results = pd.DataFrame({'ips_5': [np.nan], 'ips_20': [np.nan], 'ips_eqr': [np.nan]})
    else:
        ips_results = calculate_ips_index(df_fitobentos_sample, ips_reference)

    # phytoplankton evaluation:
    if df_Phytoplankton_sample.empty:
        print(f"No Phytoplankton data available for station {selected_station} in year {selected_year}.")
        phytoplankton_results = pd.DataFrame({'phytoplankton_quality': [np.nan], 'crisp_evaluation': [np.nan]})
    elif df_hlorophyll_sample.empty:
        print(f"No Hlorofils data available for station {selected_station} in year {selected_year}; skipping the combined phytoplankton evaluation.")
        phytoplankton_results = pd.DataFrame({'phytoplankton_quality': [np.nan], 'crisp_evaluation': [np.nan]})
    else:
        phytoplankton_results = evaluate_phytoplankton_quality(df_Phytoplankton_sample,
                                                               df_hlorophyll_sample, 
                                                               df_functional_groups)

    # # Combine results into a single dictionary
    # combined_results = {
    #     "makrophytes": makrophytes_results ,
    #     "zoobenthos": zoobenthos_results ,
    #     "ips_index": ips_results 
    # }
 
    # final_quality = np.amax(np.array([makrophytes_results['crisp_evaluation'], zoobenthos_results['crisp_evaluation'], ips_results['crisp_evaluation'].iloc[0]]))
    
    list_of_grids = []
    list_of_sample = []
    
    if not df_makrophytes_sample.empty:
        makrophyte_grid = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1]
        list_of_grids.append(makrophyte_grid)
        list_of_sample.append(makrophytes_results['EQR'])
    if not df_zoobenthos_sample.empty:
        #makrozoobenthos_grid = [0, 5, 7, 8, 11, 16, 19, 21, 24, 25] # TODO vai šis ir pareizi?????
        makrozoobenthos_grid = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1]
        list_of_grids.append(makrozoobenthos_grid)
        list_of_sample.append(zoobenthos_results['total_points'])
    if not df_fitobentos_sample.empty:
        Fitobentos_grid = [0, 0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 1]
        list_of_grids.append(Fitobentos_grid)
        list_of_sample.append(ips_results['ips_eqr'].iloc[0])
    if not df_Phytoplankton_sample.empty and not df_hlorophyll_sample.empty:
        Phytoplankton_grid = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1]
        list_of_grids.append(Phytoplankton_grid)
        list_of_sample.append(phytoplankton_results['phytoplankton_quality'].iloc[0])    

    if not list_of_sample:
        raise ValueError(
            f"No biology samples available for station {selected_station!r} "
            f"in year {selected_year}."
        )
    
    print(list_of_sample)
 
    quality_grid = np.array(list_of_grids)
    # sigma_config = {'sigma_factor':  [0.360674, 0.20287899, 0.09016844, 0.20287899, 0.360674]}
    type_1_system = ImplicativeInferenceSystem(quality_grid, type_of_modifier=settings_inference.type_of_modifier,
                                                    number_of_grid_points=settings_inference.number_of_grid_points,
                                                    type_of_input_funs='Trapezoidal',
                                                    type_of_tnorm=settings_inference.type_of_tnorm,
                                                    aggregate_with_same_tnorm=settings_inference.aggregate_with_same_tnorm,
                                                    mapping_to_consequent=lambda x: min(x))
    # print(np.array([makrophytes_results['EQR'], zoobenthos_results['total_points'], ips_results['ips_eqr'].iloc[0]]))
    fuzzy_biology_eval = type_1_system.inference(np.array(list_of_sample))
 
    return fuzzy_biology_eval, [makrophytes_results, zoobenthos_results, ips_results['ips_eqr'], phytoplankton_results] #final_quality, fuzzy_biology_eval, combined_results


def perform_biology_evaluation(zoobentoss, makrophytes_river,
        makrophytes_lake, fitoplanktons, hlorophyl, fitobentoss, 
        selected_year, selected_station, water_type, water_class, settings_inference):
    
    if water_class == 'L':
        raise ValueError(f"Currently not implemented for lakes. Please provide a river station.")
    elif water_class == 'R':
            return evaluate_smaller_rivers(makrophytes_river, zoobentoss,
                                    fitobentoss, fitoplanktons, hlorophyl, selected_year,
                                    selected_station, water_type, settings_inference)
    else:
        raise ValueError(f"Unknown water class: {water_class}. Expected 'L' or 'R'.")