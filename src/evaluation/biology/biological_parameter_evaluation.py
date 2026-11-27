import pandas as pd
import numpy as np
import requests
from collections import defaultdict

from .taxa_lists import ASPT_SCORES, ERISTALINI_GENERA, CASE_BEARING_FAMILIES
from .Danish_Stream_Fauna_Index_groups import IG_1, check_diversity_group


def get_taxonomy_from_gbif(scientific_name):
    """Fetches the taxonomic hierarchy for a given species name using the GBIF API."""
    url = f"https://api.gbif.org/v1/species/match?name={scientific_name}"
    response = requests.get(url)
    
    if response.status_code == 200:
        data = response.json()
        # Return a dictionary of the relevant taxonomic ranks
        if data.get('genus') in ERISTALINI_GENERA:
            return {
                'genus': data.get('genus'),
                'family': data.get('family'),
                'order': data.get('order'),
                'class': data.get('class'),
                'tribe': "Eristalini"  # Added tribe for Eristalini checks
            }
        else:
            return {
                'genus': data.get('genus'),
                'family': data.get('family'),
                'order': data.get('order'),
                'class': data.get('class'),
                'tribe': None
            }
    else:
        print(f"Error fetching data for {scientific_name}")
        return None

def calculate_shannon_h(counts: list[int]) -> float:
    """
    Calculates the Shannon-Wiener Index (H) using natural log.
    
    :param counts: List of specimen counts for each unique taxon (e.g., [2, 6, 11, ...])
    :return: Shannon-Wiener Index H (rounded to 3 decimal places)
    """
    # Filter out zero or negative counts
    valid_counts = [c for c in counts if c > 0]
    
    total_specimens = sum(valid_counts)
    if total_specimens == 0:
        return 0.0

    shannon_h = 0.0
    for count in valid_counts:
        p_i = count / total_specimens
        shannon_h -= p_i * np.log(p_i)  # math.log uses natural log (ln)
 
    return round(shannon_h, 3)


def calculate_ips_by_station_year(
    matched_df: pd.DataFrame,
    ips_coefficients: pd.DataFrame,
    station_col: str = "Nov?rojumu stacija",
    year_col: str = "Gads",
    species_col: str = "IPS species",
    abundance_col: str = "V?ci?u skaits paraug?",
    coefficient_species_col: str = "fullspecies",
    sensitivity_col: str = "ips_s",
    indicator_value_col: str = "ips_v",
) -> pd.DataFrame:
    """Calculate the IPS diatom index for every station and year.

    The IPS formula is ``4.75 * weighted_mean(ips_s) - 3.75``, where
    ``ips_v`` is used as the weighting value and abundances determine the
    relative abundance of each taxon in a sample.
    """
    required_data_columns = {
        station_col,
        year_col,
        species_col,
        abundance_col,
    }
    missing_data_columns = required_data_columns - set(matched_df.columns)
    if missing_data_columns:
        raise KeyError(
            f"Missing columns in matched_df: {sorted(missing_data_columns)}"
        )

    required_coefficient_columns = {
        coefficient_species_col,
        sensitivity_col,
        indicator_value_col,
    }
    missing_coefficient_columns = (
        required_coefficient_columns - set(ips_coefficients.columns)
    )
    if missing_coefficient_columns:
        raise KeyError(
            "Missing columns in ips_coefficients: "
            f"{sorted(missing_coefficient_columns)}"
        )

    observations = matched_df[
        [station_col, year_col, species_col, abundance_col]
    ].copy()
    observations[species_col] = (
        observations[species_col]
        .astype("string")
        .str.strip()
    )
    observations[abundance_col] = pd.to_numeric(
        observations[abundance_col], errors="coerce"
    )
    observations = observations.loc[
        observations[species_col].notna()
        & ~observations[species_col].isin(["", "None", "none", "NaN", "nan"])
        & observations[abundance_col].notna()
        & (observations[abundance_col] > 0)
    ]

    grouped_observations = (
        observations
        .groupby(
            [station_col, year_col, species_col],
            dropna=False,
            as_index=False,
        )[abundance_col]
        .sum()
    )

    coefficients = ips_coefficients[
        [coefficient_species_col, sensitivity_col, indicator_value_col]
    ].copy()
    coefficients[coefficient_species_col] = (
        coefficients[coefficient_species_col]
        .astype("string")
        .str.strip()
    )
    coefficients[sensitivity_col] = pd.to_numeric(
        coefficients[sensitivity_col], errors="coerce"
    )
    coefficients[indicator_value_col] = pd.to_numeric(
        coefficients[indicator_value_col], errors="coerce"
    )
    coefficients = coefficients.dropna(
        subset=[
            coefficient_species_col,
            sensitivity_col,
            indicator_value_col,
        ]
    ).drop_duplicates(subset=[coefficient_species_col])

    merged = grouped_observations.merge(
        coefficients,
        left_on=species_col,
        right_on=coefficient_species_col,
        how="left",
    )
    merged["has_ips_coefficients"] = merged[
        [sensitivity_col, indicator_value_col]
    ].notna().all(axis=1)

    def calculate_group(group: pd.DataFrame) -> pd.Series:
        valid = group.loc[group["has_ips_coefficients"]].copy()
        total_abundance = group[abundance_col].sum()
        valid_abundance = valid[abundance_col].sum()
        denominator = (
            valid[abundance_col] * valid[indicator_value_col]
        ).sum()

        if denominator == 0:
            ips_value = np.nan
        else:
            weighted_sensitivity = (
                valid[abundance_col]
                * valid[sensitivity_col]
                * valid[indicator_value_col]
            ).sum() / denominator
            ips_value = 4.75 * weighted_sensitivity - 3.75

        return pd.Series({
            "IPS": ips_value,
            "total_abundance": total_abundance,
            "matched_abundance": valid_abundance,
            "taxa_count": group[species_col].nunique(),
            "matched_taxa_count": valid[species_col].nunique(),
        })

    result = (
        merged
        .groupby([station_col, year_col], dropna=False)
        .apply(calculate_group, include_groups=False)
        .reset_index()
    )
    result["matched_abundance_share"] = (
        result["matched_abundance"] / result["total_abundance"]
    )
    return result


def check_ept_online(taxon_name):
    """
    Veic vaicājumu GBIF tiešsaistes datubāzei un pārbauda, 
    vai taksons pieder Ephemeroptera, Plecoptera vai Trichoptera kārtai.
    """
    url = f"https://api.gbif.org/v1/species/match?name={taxon_name}"
    
    try:
        response = requests.get(url).json()
        order = response.get('order', '')
        
        is_ept = order in ['Ephemeroptera', 'Plecoptera', 'Trichoptera']
        return {
            'Taxon': taxon_name,
            'Order': order,
            'Is_EPT': is_ept
        }
    except Exception as e:
        return {'Taxon': taxon_name, 'Order': 'Error', 'Is_EPT': False}


def evaluate_water_quality_zoobenthos_final(river_type: int, taxa_count: float, ept: float, h_index: float, aspt: float, dsfi: float) -> dict:
    """
    Evaluates macroinvertebrate ecological quality based on Latvian monitoring standards (Table 1.1.1).
    
    :param river_type: River type identifier (1 to 6)
    :param taxa_count: T (Number of species / Taxa richness)
    :param ept: EPT score (Ephemeroptera, Plecoptera, Trichoptera richness)
    :param h_index: H' (Shannon-Wiener Index)
    :param aspt: ASPT score (Average Score Per Taxon)
    :param dsfi: DSFI score (Danish Stream Fauna Index, 1-7)
    :return: Dictionary containing individual index evaluations and overall summary.
    """
    
    
    
    if river_type == 7:
        
        evaluations = {
            'T': {'value': np.clip((taxa_count - 10)/ (35 - 10),0,1) },
            'EPT': {'value': np.clip((ept- 1.22)/(3.98 - 1.22),0,1)},
            'Shannon_wiener_H': {'value': np.clip((h_index- 3.58)/(6.3 - 3.58),0,1)},
            'ASPT': {'value': np.clip((aspt-1)/(13-1),0, 1)},
        }
        
        total_points = sum(item['value'] for item in evaluations.values())/4
        
        if total_points >= 0.88:
            final_quality = 1
        elif total_points >= 0.63:
            final_quality = 2
        elif total_points >= 0.42:
            final_quality = 3
        elif total_points >= 0.2:
            final_quality = 4
        else:
            final_quality = 5
        
        return {
                'index_evaluations': evaluations,
                'total_points': total_points,
                'crisp_evaluation': final_quality,
            }
    
    # --- 1. EVALUATE T (Taxa Richness) ---
    if river_type == 1:
        t_balls = np.clip((taxa_count-16)/(21-16), 0, 1)
    elif river_type == 2:
        t_balls = np.clip((taxa_count-10)/(18-10), 0, 1)
    elif river_type == 3:
        t_balls = np.clip((taxa_count-20)/(35-20), 0, 1)
    elif river_type == 4:
        t_balls = np.clip((taxa_count-16)/(29-16), 0, 1)
    elif river_type in (5, 6):
        t_balls = np.clip((taxa_count-19)/(34-19), 0, 1)
    else:
        raise ValueError(f"Invalid river_type: {river_type}. Must be between 1 and 6.")



    # --- 2. EVALUATE EPT ---
    if river_type == 1:
        ept_balls = np.clip((taxa_count-7)/(13-7), 0, 1)
    elif river_type == 2:
        ept_balls = np.clip((taxa_count-4)/(9-4), 0, 1)
    elif 3 <= river_type <= 6:
        ept_balls = np.clip((taxa_count-9)/(17-9), 0, 1)

    # # --- 3. EVALUATE H' (Shannon-Wiener) ---
    # Not used in https://goodwater.lv/wp-content/uploads/2026/06/C13D6_Deliverable_ekologiska_kvalitate.pdf
    # if river_type in (1, 2):
    #     h_balls = 5 if h_index > 2.1 else (4 if h_index >= 1.9 else (2 if h_index >= 1.4 else 0))
    # elif 3 <= river_type <= 6:
    #     h_balls = 5 if h_index > 2.7 else (4 if h_index >= 2.4 else (2 if h_index >= 1.8 else 0))

    # --- 4. EVALUATE ASPT ---
    if river_type == 1:
        aspt_balls = np.clip((taxa_count-3.6)/(6.1-3.6), 0, 1)
    elif river_type == 2:
        aspt_balls = np.clip((taxa_count-3.9)/(6.6-3.9), 0, 1)
    elif 3 <= river_type <= 6:
        aspt_balls = np.clip((taxa_count-4)/(6.6-4), 0, 1)

    # --- 5. EVALUATE DSFI ---
    # DSFI evaluation applies identically across all river types (1-6)
    dsfi_balls = np.clip((dsfi-3)/(7-3), 0, 1)
    # if dsfi in (6, 7):
    #     dsfi_balls = 5
    # elif dsfi == 5:
    #     dsfi_balls = 4
    # elif dsfi == 4:
    #     dsfi_balls = 2
    # else:  # < 4
    #     dsfi_balls = 0

    # Map point values back to Quality Class names
    balls_to_class = {5: "Augsta", 4: "Laba", 2: "Vidēja", 0: "Slikta/Ļoti slikta"}

    # evaluations = {
    #     'T': {'value': taxa_count, 'points': t_balls, 'class': balls_to_class[t_balls]},
    #     'EPT': {'value': ept, 'points': ept_balls, 'class': balls_to_class[ept_balls]},
    #     'H': {'value': h_index, 'points': h_balls, 'class': balls_to_class[h_balls]},
    #     'ASPT': {'value': aspt, 'points': aspt_balls, 'class': balls_to_class[aspt_balls]},
    #     'DSFI': {'value': dsfi, 'points': dsfi_balls, 'class': balls_to_class[dsfi_balls]}
    # }
    

    evaluations = {'T': {'value': taxa_count, 'points': t_balls},
                    'EPT': {'value': ept, 'points': ept_balls},
                    'ASPT': {'value': aspt, 'points': aspt_balls},
                    'DSFI': {'value': dsfi, 'points': dsfi_balls}}

    # Compute overall average points across all 5 indices
    total_points = sum(item['points'] for item in evaluations.values()) / 4
     
    # if total_points >= 23:
    #     final_quality = 1
    # elif total_points >= 18:
    #     final_quality = 2
    # elif total_points >= 10:
    #     final_quality = 3
    # elif total_points >= 6:
    #     final_quality = 4
    # else:
    #     final_quality = 5
    
    if total_points > 0.92:
        final_quality = 1
    elif total_points > 0.72:
        final_quality = 2
    elif total_points > 0.41:
        final_quality = 3
    elif total_points > 0.26:
        final_quality = 4
    else:
        final_quality = 5

    return {
        'index_evaluations': evaluations,
        'total_points': total_points,
        'crisp_evaluation': final_quality,
    }
        
def evaluate_zoobenthos_quality(river_type: int, river_data: pd.DataFrame) -> dict:
    sample_taxa_set = set()
    taxon_counts = defaultdict(int)
    ept_score_val = 0
    bmwp_total_score = 0
    diversity_group = 0  # Placeholder for diversity group calculation
    sample_family_set = set()
    
    matched_taxon = None
    ASPT_score = None

    for _, row in river_data.iterrows():
        taxon = row["Taksona nosaukums"]
        organism_count = row["Organismu skaits, eks."]
    
        full_taxonomy = get_taxonomy_from_gbif(taxon)
        
        if full_taxonomy.get('family') in CASE_BEARING_FAMILIES:
            traits = {'is_case_bearing': True}
        else:
            traits = {'is_case_bearing': False} 
        
        ### Evaluate the EPT score
        ept_evaluation = check_ept_online(taxon)
        if ept_evaluation['Is_EPT']:
            ept_score_val += 1
            
        ### ASPT index  
        for rank in ['genus', 'family', 'suborder', 'order', 'class', 'phylum']:
            taxon_name = full_taxonomy.get(rank)
            if taxon_name and taxon_name in ASPT_SCORES:
                matched_taxon = taxon_name
                ASPT_score = ASPT_SCORES[taxon_name]
                break  # Stop as soon as the most specific match is found

        # Deduplicate by matched taxon name
        if ASPT_score is not None and matched_taxon not in sample_taxa_set:
            bmwp_total_score += ASPT_score
            sample_taxa_set.add(matched_taxon)
                
        
        # if river_type == 7:
        #     continue  # Skip further processing for river type 7
        
        if full_taxonomy.get('family'):
            sample_taxa_set.add(full_taxonomy['family'])
        if full_taxonomy.get('genus'):
            sample_taxa_set.add(full_taxonomy['genus'])
        if full_taxonomy.get('tribe'):  # e.g., Eristalini
            sample_taxa_set.add(full_taxonomy['tribe'])
            
        genus = full_taxonomy.get('genus')
        if genus:
            taxon_counts[genus] += organism_count
            sample_taxa_set.add(genus)
        
        if genus == 'Trichoptera':
            if full_taxonomy.get('family') not in CASE_BEARING_FAMILIES:
                taxon_counts['Other_Trichoptera'] += organism_count

        # 2. Map Family
        family = full_taxonomy.get('family')
        if family:
            taxon_counts[family] += organism_count
            sample_taxa_set.add(family)
        
        ### Find the diversity group for the current taxon and add it to the cumulative diversity group score 
        ## for Danish Index calculation. This is done by checking the taxonomy and traits of the current taxon.  
        diversity_group += check_diversity_group(full_taxonomy, traits=traits, abundance=organism_count)
            
    scoring_taxa_count = len(sample_taxa_set)
    ASPT_index = (bmwp_total_score / scoring_taxa_count) if scoring_taxa_count > 0 else 0.0       
    # ASPT_index = ASPT_index / len(sample_family_set) if sample_family_set else 0
    
    if river_type == 7:
        IG1_score = None
    else:
        IG1_score = IG_1(sample_taxa_set, diversity_group, taxon_counts)

    return evaluate_water_quality_zoobenthos_final(river_type, len(river_data), 
                                                   ept_score_val, calculate_shannon_h(river_data["Organismu skaits, eks."].values), 
                                                   ASPT_index, IG1_score)
    