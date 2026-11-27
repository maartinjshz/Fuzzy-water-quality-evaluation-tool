import numpy as np
import pandas as pd
from pathlib import Path

def evaluate_makrophytes_river(df, path_to_mir_index_df = '/src/config/evaluation_data/MIR indekss tabula.csv'):
    # Read the data for water quality
 
    df_mir_index = pd.read_csv(
        path_to_mir_index_df,
        delimiter=';', 
        decimal=',', 
        encoding='utf-8-sig'
        )
 
    nominator = 0
    denominator = 0

    for _, row in df.iterrows():
        taksona_nosaukums = row["Taksona nosaukums"]
        
        if pd.notna(taksona_nosaukums):
            taksona_nosaukums_latin = taksona_nosaukums.split(",", 1)[0].strip()

       

        reference_names = df_mir_index["Suga latīniski"].astype("string").str.strip()
 
        mir_rows = df_mir_index.loc[
            reference_names.eq(taksona_nosaukums_latin)
            | reference_names.str.startswith(taksona_nosaukums_latin + " ")
        ]
    
        if not mir_rows.empty:
            
            mir_row = mir_rows.iloc[0]

            weight = mir_row["W (svērtā vērtība)"]
            trophic_level = mir_row["L (sugas trofijas pakāpe)"]
            frequency = row["Taksona sastopamības biežums"]

            denominator += weight * frequency
            nominator += weight * frequency * trophic_level
            
    MIR = nominator / denominator * 10

    EQR = np.clip((MIR - 24.5)/(49.5 - 24.5), 0, 1)

    if EQR >= 0.75:
        quality_class = 1
    elif EQR >= 0.55:
        quality_class = 2
    elif EQR >= 0.35:
        quality_class = 3
    elif EQR >= 0.15:
        quality_class = 4
    else:
        quality_class = 5

    return {"EQR": EQR,  "crisp_evaluation": quality_class}
    