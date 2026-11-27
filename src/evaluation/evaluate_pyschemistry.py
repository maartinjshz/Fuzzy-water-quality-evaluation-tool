

import pandas as pd
import numpy as np
from pathlib import Path

from fuzzy_inference.rule_bases.Implicative_model import ImplicativeInferenceSystem

def reverse_score_from_midpoints(val, midpoints):
    """ Function for mapping the given value to
    the reversed quality evaluation interval.

    Args:
        val (float): data sample value
        midpoints (np.array): midpoints of quality evaluation intervals

    Raises:
        ValueError: Given value falls outside the defined intervals.

    Returns:
        new_val: sample value mapped to the reversed quality evaluation interval
    """    
    # 1. Reconstruct the hidden interval boundaries
    boundaries = [0.0]  # We know the absolute minimum is 0
    
    if val > midpoints[-1]:
        val = midpoints[-1]
    
    for m in midpoints:
        # Calculate the max boundary for this interval
        next_boundary = (2 * m) - boundaries[-1]
        
        # Guard against mathematical rounding errors
        next_boundary = round(next_boundary, 6) 
        boundaries.append(next_boundary)
        
    # Build the list of (min, max) tuples
    intervals = []
    for i in range(len(midpoints)):
        intervals.append((boundaries[i], boundaries[i+1]))
        
    # 2. Find which interval the value belongs to
    src_index = -1
    for i, (vmin, vmax) in enumerate(intervals):
        if vmin <= val < vmax or (i == len(intervals) - 1 and val >= vmax):
            src_index = i
            break
            
    if src_index == -1:
        raise ValueError(f"Value {val} falls outside defined intervals.")

    # 3. Determine target interval
    tgt_index = (len(intervals) - 1) - src_index
    min_src, max_src = intervals[src_index]
    min_tgt, max_tgt = intervals[tgt_index]
    
    # 4. Calculate position p
    p = (val - min_src) / (max_src - min_src)
    
    # 5. Map to target interval with inverted position
    new_val = min_tgt + (1 - p) * (max_tgt - min_tgt)
    
    return new_val

def filter_qualityGrid_from_data(df_quaity_intervals, water_type=1, water_kind="R"):
    """ Function to filter the quality evaluation grid based on water type and kind.

    Args:
        water_type (int): The water type to filter by
        water_kind (str): The water kind to filter by

    Returns:
        np.array : quality evaluation grid for the given water type and kind
    """    
    filtered_intervals = df_quaity_intervals[
        (df_quaity_intervals["Tips"] == water_type)
        & (df_quaity_intervals["Veids"] == water_kind)
    ]

    quality_columns = ["Augsta", "Laba", "Vid?ja", "Slikta", "?oti slikta"]
    numeric_data = filtered_intervals[quality_columns].apply(
        lambda column: pd.to_numeric(
            column.astype(str).str.replace(",", ".", regex=False),
            errors="coerce",
        )
    )

    return np.sort(numeric_data.to_numpy(), axis=1)
def perform_physchemical_evaluation(filtered_df, water_class, water_type, settings_inference):
    
    SRC_DIR = Path(__file__).resolve().parents[1] 
    DATA_DIR = SRC_DIR / "config" / "evaluation_data"
    df_quaity_intervals = pd.read_csv(
        DATA_DIR / 'phisical_chemical_quality_intervals.csv',
        delimiter=',',
        encoding='windows-1252',   
        decimal=',' 
    )
    given_type_quality_grid = filter_qualityGrid_from_data(df_quaity_intervals, water_type=water_type, water_kind=water_class)
    
    adding_together_crisp_vals = np.zeros((5,))
    for sample_date, sample_data in filtered_df.groupby('Paraugs'):
            measurement_values = pd.to_numeric(
                sample_data["Vērtība"],
                errors="coerce"
            ).tolist()
    
            # And take the date when the measurement was taken, converting it to a datetime object
            sample_data["Datums"] = pd.to_datetime(
                sample_data["Datums"],
                format="%Y.%m.%d %H:%M:%S",
                errors="coerce"
            )
  
            data_sample = (
                measurement_values[-2:-1]
                + measurement_values[:-2]
                + measurement_values[-1:]
            )
            
            data_sample[3] = reverse_score_from_midpoints(data_sample[-1], given_type_quality_grid[-1, :])
            
            adding_together_crisp_vals += np.array(data_sample)
    
    adding_together_crisp_vals /= 12
    sigma_config = {'sigma_factor':  [0.360674, 0.20287899, 0.09016844, 0.20287899, 0.360674]}
    fuzzy_inference_system = ImplicativeInferenceSystem(given_type_quality_grid,
                                                        type_of_modifier= settings_inference.type_of_modifier,
                                                        number_of_grid_points= settings_inference.number_of_grid_points,
                                                        type_of_tnorm= settings_inference.type_of_tnorm,
                                                        aggregate_with_same_tnorm= settings_inference.aggregate_with_same_tnorm, 
                                                        outpu_function_config=sigma_config)
    
    results = fuzzy_inference_system.inference(adding_together_crisp_vals)
    return -1 * ( results - 1)