import pandas as pd
import numpy as np
from pathlib import Path

def calculate_ips_index(df_fitobentos, ips_reference):
    ips_reference['fullspecies'] = ips_reference['fullspecies'].astype(str).str.strip()
    
    SRC_DIR = Path(__file__).resolve().parents[2]   # biology -> evaluation -> src
    DATA_DIR = SRC_DIR / "config" / "evaluation_data"
    data_to_reference_names = pd.read_csv(DATA_DIR / 'diathom_names.csv', delimiter=',', decimal=',', encoding='utf-8-sig')

 
    species_mapping = data_to_reference_names.set_index("Sugas nosaukums")["IPS species"].to_dict()

    # 2. Create the new 'IPS species' column by mapping it against 'Sugas nosaukums'
    df_fitobentos["IPS species"] = df_fitobentos["Sugas nosaukums"].map(species_mapping)
    df_fitobentos['IPS species'] = df_fitobentos['IPS species'].astype(str).str.strip()

    # 3. Now run your merge
    merged_df = df_fitobentos.merge(
        ips_reference[['fullspecies', 'ips_s', 'ips_v']],
        left_on='IPS species',
        right_on='fullspecies',
        how='left'
    )
    
    # 1. Convert text/strings to numbers (handling potential comma decimals like "4,8")
    for col in ['Vāciņu skaits paraugā', 'ips_s', 'ips_v']:
        if merged_df[col].dtype == 'object':
            merged_df[col] = merged_df[col].astype(str).str.replace(',', '.')
        
        # Convert to float/int, coercing invalid values to NaN
        merged_df[col] = pd.to_numeric(merged_df[col], errors='coerce')

    # 2. Re-run your calculation safely
    calc_df = merged_df.dropna(subset=['ips_s', 'ips_v']).copy()

    calc_df['numerator'] = calc_df['Vāciņu skaits paraugā'] * calc_df['ips_s'] * calc_df['ips_v']
    calc_df['denominator'] = calc_df['Vāciņu skaits paraugā'] * calc_df['ips_v']

    
    # 3. Group by the sample site to sum the values
    ips_results = calc_df.groupby(['Novērojumu stacija', 'Gads'])[['numerator', 'denominator']].sum().reset_index()

    # 4. Calculate the 1-5 scale IPS
    ips_results['ips_5'] = ips_results['numerator'] / ips_results['denominator']

    # 5. Convert to the standard 1-20 scale WFD IPS
    ips_results['ips_20'] = (4.75 * ips_results['ips_5']) - 3.75

    # Clean up the output dataframe
    ips_results = ips_results[['ips_5', 'ips_20']].reset_index() 
    ips_results["ips_eqr"] =  np.clip((ips_results["ips_20"] - 8.5) / (17.5 - 8.5), 0, 1)
 
    # 6. Evaluate the crisp value
    if ips_results["ips_eqr"].values > 0.7:
        ips_results['crisp_evaluation'] = 1
    elif ips_results["ips_eqr"].values >= 0.5:
        ips_results['crisp_evaluation'] = 2
    elif ips_results["ips_eqr"].values >= 0.3:
        ips_results['crisp_evaluation'] = 3
    elif ips_results["ips_eqr"].values >= 0.1:
        ips_results['crisp_evaluation'] = 4
    else:
        ips_results['crisp_evaluation'] = 5
        
    return ips_results