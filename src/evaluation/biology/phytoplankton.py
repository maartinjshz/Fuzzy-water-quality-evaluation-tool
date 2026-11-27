import numpy as np
import pandas as pd


def append_functional_group_weights(
    df_phytoplankton: pd.DataFrame,
    df_functional_groups: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    """Append the river functional-group weight for each phytoplankton species."""
    species_column = "Taksona nosaukums"
    taxonlist_sheet = df_functional_groups.get("taxonlist")
    group_sheet = next(
        (
            sheet
            for name, sheet in df_functional_groups.items()
            if name != "taxonlist"
        ),
        None,
    )

    if taxonlist_sheet is None:
        raise ValueError("Functional-group workbook must contain a 'taxonlist' sheet.")
    if group_sheet is None:
        raise ValueError(
            "Functional-group workbook must contain a functional-groups sheet."
        )
    if species_column not in df_phytoplankton.columns:
        raise ValueError(
            f"Phytoplankton data must contain the '{species_column}' column."
        )

    required_taxon_columns = {"Species", "kodon_river"}
    missing_taxon_columns = required_taxon_columns - set(taxonlist_sheet.columns)
    if missing_taxon_columns:
        raise ValueError(
            f"'taxonlist' is missing columns: {', '.join(sorted(missing_taxon_columns))}."
        )

    required_group_columns = {"Funkcionālā grupa", "F vērtība"}
    missing_group_columns = required_group_columns - set(group_sheet.columns)
    if missing_group_columns:
        raise ValueError(
            "The functional-groups sheet is missing columns: "
            f"{', '.join(sorted(missing_group_columns))}."
        )

    taxonlist = taxonlist_sheet[["Species", "kodon_river"]].copy()
    taxonlist["Species"] = taxonlist["Species"].astype("string").str.strip()
    taxonlist["kodon_river"] = taxonlist["kodon_river"].astype("string").str.strip()
    taxon_to_group = taxonlist.set_index("Species")["kodon_river"]
    genus_to_group = (
        taxonlist.dropna(subset=["Species", "kodon_river"])
        .assign(Genus=lambda frame: frame["Species"].str.split().str[0])
        .groupby("Genus")["kodon_river"]
        .agg(lambda groups: groups.mode().iloc[0])
    )

    group_weights = group_sheet[["Funkcionālā grupa", "F vērtība"]].copy()
    group_weights["Funkcionālā grupa"] = (
        group_weights["Funkcionālā grupa"].astype("string").str.strip()
    )
    weight_by_group = group_weights.set_index("Funkcionālā grupa")["F vērtība"]

    result = df_phytoplankton.copy()
    species = result[species_column].astype("string").str.strip()
    functional_groups = species.map(taxon_to_group)
    generic_species = species.str.extract(
        r"^(?P<Genus>\S+)\s+sp\.?$", expand=False
    )
    functional_groups = functional_groups.fillna(generic_species.map(genus_to_group))
    result["functional_group_weight"] = functional_groups.map(weight_by_group)
    return result


def perform_Phytoplankton_evaluation(
    df_Phytoplankton: pd.DataFrame,
    df_functional_groups: dict[str, pd.DataFrame],
) -> float:
    
    phytoplankton_with_weights = append_functional_group_weights(
        df_Phytoplankton, df_functional_groups
    )
    
    total_biomas_value = phytoplankton_with_weights['Biomasa, mg/l'].sum()
    if total_biomas_value == 0:
        return 0
    else:
        phytoplankton_with_weights['weighted_biomass'] = (
            phytoplankton_with_weights['Biomasa, mg/l'] * phytoplankton_with_weights['functional_group_weight']
        )
        total_weighted_biomass = phytoplankton_with_weights['weighted_biomass'].sum()
        phytoplankton_quality = total_weighted_biomass / total_biomas_value      
        
        return phytoplankton_quality*0.2 - 0.1
    
def evauate_hlorophyll_a_quality(df_hlorophyll):
    average_concentration = df_hlorophyll['Vērtība'].mean()
    return (0.0013 * average_concentration)**2 - (0.071*average_concentration) + 1.1706
def evaluate_phytoplankton_quality(df_Phytoplankton, df_hlorophyll, df_functional_groups):
    
    Quality_of_phytoplankton = perform_Phytoplankton_evaluation(
    df_Phytoplankton,
    df_functional_groups,
)
    
    Quality_of_hlorophyll_a = evauate_hlorophyll_a_quality(df_hlorophyll)
    final_phytoplankton_quality_EQR = (Quality_of_phytoplankton + Quality_of_hlorophyll_a) / 2
    
    if final_phytoplankton_quality_EQR > 0.8:
        crisp_evaluation = 1
    elif final_phytoplankton_quality_EQR > 0.6:
        crisp_evaluation = 2
    elif final_phytoplankton_quality_EQR > 0.4:
        crisp_evaluation = 3
    elif final_phytoplankton_quality_EQR > 0.2:
        crisp_evaluation = 4
    else:
        crisp_evaluation = 5
    
    df_results = pd.DataFrame({
        'phytoplankton_quality': [final_phytoplankton_quality_EQR],
        'crisp_evaluation': [crisp_evaluation]})
    return df_results