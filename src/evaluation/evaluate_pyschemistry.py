

import pandas as pd
import numpy as np
from pathlib import Path

from fuzzy_inference.rule_bases.Implicative_model import ImplicativeInferenceSystem


PARAMETER_INDICATORS = {
    "param_1": ("Bioķīmiskais skābekļa patēriņš 5 dienās", "BSP5"),
    "param_2": ("Amonija slāpeklis (N/NH4)", "N/NH4+"),
    "param_3": ("Kopējais slāpeklis", "Nkop"),
    "param_4": ("Izšķīdušais skābeklis", "O2"),
    "param_5": ("Kopējais fosfors", "Pkops"),
}
PARAMETER_ORDER = ("param_1", "param_2", "param_3", "param_4", "param_5")
REFERENCE_INDICATOR_COLUMN = "R?d?t?js"
REVERSED_SCORE_TARGET = "param_4"
REVERSED_SCORE_REFERENCE = "param_4"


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
        
    # 2. Find which non-empty interval the value belongs to
    src_index = -1
    non_empty_intervals = [
        (i, vmin, vmax)
        for i, (vmin, vmax) in enumerate(intervals)
        if vmax > vmin
    ]
    for position, (i, vmin, vmax) in enumerate(non_empty_intervals):
        is_last_non_empty = position == len(non_empty_intervals) - 1
        if vmin <= val < vmax or (is_last_non_empty and val == vmax):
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

    grid_by_indicator = numeric_data.set_index(
        filtered_intervals[REFERENCE_INDICATOR_COLUMN]
    )
    reference_indicators = [
        PARAMETER_INDICATORS[parameter][1] for parameter in PARAMETER_ORDER
    ]
    return np.sort(grid_by_indicator.loc[reference_indicators].to_numpy(), axis=1)


def _sample_values_in_parameter_order(sample_data):
    values_by_indicator = sample_data.set_index("Rādītājs")["Vērtība"]
    values_by_parameter = {}

    for parameter in PARAMETER_ORDER:
        indicator = PARAMETER_INDICATORS[parameter][0]
        matching_values = values_by_indicator.loc[
            values_by_indicator.index == indicator
        ]
        if len(matching_values) != 1:
            raise ValueError(
                f"Expected exactly one '{indicator}' measurement in sample; "
                f"found {len(matching_values)}."
            )

        value = pd.to_numeric(matching_values.iloc[0], errors="coerce")
        if pd.isna(value):
            raise ValueError(
                f"Measurement '{indicator}' in sample is not a valid number."
            )
        values_by_parameter[parameter] = float(value)

    return [values_by_parameter[parameter] for parameter in PARAMETER_ORDER]


def perform_physchemical_evaluation(filtered_df, water_class, water_type, settings_inference):

    SRC_DIR = Path(__file__).resolve().parents[1]
    DATA_DIR = SRC_DIR / "config" / "evaluation_data"
    df_quaity_intervals = pd.read_csv(
        DATA_DIR / 'phisical_chemical_quality_intervals.csv',
        delimiter=',',
        encoding='windows-1252',
        decimal=','
    )
    given_type_quality_grid = filter_qualityGrid_from_data(
        df_quaity_intervals, water_type=water_type, water_kind=water_class
    )

    adding_together_crisp_vals = np.zeros((len(PARAMETER_ORDER),))
    for _, sample_data in filtered_df.groupby("Paraugs"):
        data_sample = _sample_values_in_parameter_order(sample_data)
        target_index = PARAMETER_ORDER.index(REVERSED_SCORE_TARGET)
        reference_index = PARAMETER_ORDER.index(REVERSED_SCORE_REFERENCE)
        data_sample[target_index] = reverse_score_from_midpoints(
            data_sample[target_index], given_type_quality_grid[reference_index, :]
        )


        adding_together_crisp_vals += np.asarray(data_sample, dtype=float)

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