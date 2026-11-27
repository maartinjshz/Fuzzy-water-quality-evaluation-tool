import pandas as pd
import numpy as np
import json 
import re

from tqdm.auto import tqdm
from ddgs import DDGS

from rapidfuzz import process, fuzz
import requests


def find_unique_diatom_names_in_dataframe(df_fithobentoss, ips_index_values):
    
    if "IPS species" in df_fithobentoss.columns:
        ips_species_values = (
            df_fithobentoss["IPS species"]
            .astype("string")
            .str.strip()
        )

        missing_ips_mask = (
            ips_species_values.isna()
            | ips_species_values.isin(["", "None", "none", "NaN", "nan", None])
        )

        ips_species_values = ips_species_values.mask(missing_ips_mask)

        unique_taxon_types = (
            ips_species_values
            .combine_first(
                df_fithobentoss["Sugas nosaukums"]
                .astype("string")
                .str.strip()
            )
            .dropna()
            .unique()
        )
    else:
        unique_taxon_types = (
            df_fithobentoss["Sugas nosaukums"]
            .dropna()
            .astype(str)
            .str.strip()
            .unique()
        )
        
        fithobentoss_species = set(
        df_fithobentoss["Sugas nosaukums"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    unique_taxon_types_clean = set(
        pd.Series(unique_taxon_types)
        .dropna()
        .astype(str)
        .str.replace(r"\bvar\.(?=\S)", "var. ", regex=True)
        .str.split("(", n=1)
        .str[0]
        .str.strip()
    )

    ips_species = set(
        ips_index_values["fullspecies"]
        .dropna()
        .astype(str)
        .str.strip()
    )
    
    missing_species = sorted(unique_taxon_types_clean - ips_species)
    
    
    return missing_species, ips_species, missing_species




def fuzzy_mathching_candiates(ips_species, missing_species):
    score_threshold = 95

    ips_choices = sorted(ips_species)
    matches = []

    for missing_name in missing_species:
        match = process.extractOne(
            missing_name,
            ips_choices,
            scorer=fuzz.WRatio,
            score_cutoff=score_threshold
        )

        if match is None:
            matches.append({
                "missing_species": missing_name,
                "matched_species": None,
                "score": None
            })
        else:
            matched_name, score, _ = match
            matches.append({
                "missing_species": missing_name,
                "matched_species": matched_name,
                "score": score
            })

    matches_df = pd.DataFrame(matches)

    # Keep only scores above the configured threshold.
    species_mapping = (
        matches_df.loc[matches_df["score"] > score_threshold]
        .set_index("missing_species")["matched_species"]
        .to_dict()
    )

    return species_mapping


def apply_species_mappings(df_fithobentoss, ips_species, species_mapping):
    """Preserve existing matches, then apply exact and fuzzy mappings."""
    df_fithobentoss = df_fithobentoss.copy()

    df_fithobentoss["clean_species"] = (
        df_fithobentoss["Sugas nosaukums"]
        .astype("string")
        .str.replace(r"\bvar\.(?=\S)", "var. ", regex=True)
        .str.split("(", n=1)
        .str[0]
        .str.strip()
    )

    if "IPS species" not in df_fithobentoss.columns:
        df_fithobentoss["IPS species"] = pd.NA

    existing_ips = (
        df_fithobentoss["IPS species"]
        .astype("string")
        .str.strip()
    )
    missing_mask = (
        existing_ips.isna()
        | existing_ips.isin(["", "None", "none", "NaN", "nan"])
    )

    exact_mapping = {species: species for species in ips_species}
    exact_matches = (
        df_fithobentoss.loc[missing_mask, "clean_species"]
        .map(exact_mapping)
    )
    df_fithobentoss.loc[missing_mask, "IPS species"] = exact_matches

    existing_ips = (
        df_fithobentoss["IPS species"]
        .astype("string")
        .str.strip()
    )
    missing_mask = (
        existing_ips.isna()
        | existing_ips.isin(["", "None", "none", "NaN", "nan"])
    )
    df_fithobentoss.loc[missing_mask, "IPS species"] = (
        df_fithobentoss.loc[missing_mask, "clean_species"]
        .map(species_mapping)
    )

    return df_fithobentoss.drop(columns="clean_species")


def normalize_species_name(name):
    value = str(name).casefold()
    value = re.sub(r"\([^)]*\)", " ", value)
    value = re.sub(r"\b(var|ssp|subsp)\.?(?=\S)", r"\1 ", value)
    value = re.sub(r"\bspecies\b", "sp", value)
    value = re.sub(r"[^\w]+", " ", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip()


def get_candidates(species_name, choices, limit=100, score_cutoff=55):
    normalized_query = normalize_species_name(species_name)
    normalized_choices = {
        normalize_species_name(choice): choice
        for choice in choices
    }

    scorers = {
        "WRatio": fuzz.WRatio,
        "token_set_ratio": fuzz.token_set_ratio,
        "ratio": fuzz.ratio,
    }
    best_scores = {}

    for scorer_name, scorer in scorers.items():
        matches = process.extract(
            normalized_query,
            normalized_choices.keys(),
            scorer=scorer,
            limit=limit,
            score_cutoff=score_cutoff
        )

        for normalized_match, score, _ in matches:
            original_name = normalized_choices[normalized_match]
            current = best_scores.get(original_name)
            if current is None or score > current["score"]:
                best_scores[original_name] = {
                    "score": score,
                    "scorer": scorer_name
                }

    ranked_candidates = sorted(
        best_scores.items(),
        key=lambda item: item[1]["score"],
        reverse=True
    )[:limit]

    return [
        (name, details["score"], details["scorer"])
        for name, details in ranked_candidates
    ]
    
    
def find_genus_fallback(species_name, allowed_species):
    if not isinstance(species_name, str):
        return None
        
    normalized_input = normalize_species_name(species_name)
    words = normalized_input.split()
    if not words:
        return None

    # Setup our fallback targets
    species_binomial = f"{words[0]} {words[1]}" if len(words) >= 2 else None
    genus = words[0]

    # Tracking variables for the single loop
    longest_exact_match = None
    binomial_match = None
    genus_match = None

    for name in allowed_species:
        norm_name = normalize_species_name(name)

        # 1. Primary Check: Starts with the full input (exact match or more specific)
        if norm_name.startswith(normalized_input):
            # Keep the longest one (replaces the max() function)
            if longest_exact_match is None or len(norm_name) > len(normalize_species_name(longest_exact_match)):
                longest_exact_match = name
                
        # 2. Fallback A: Matches the 2-word binomial exactly (e.g. Ulnaria ulna)
        elif species_binomial and norm_name == species_binomial:
            binomial_match = name
            
        # 3. Fallback B: Matches the 1-word genus exactly
        elif norm_name == genus:
            genus_match = name

    # Return the highest priority match found after the loop finishes
    if longest_exact_match:
        return longest_exact_match
    if binomial_match:
        return binomial_match
    if genus_match:
        return genus_match

    return None


def find_specific_taxon_match(species_name, allowed_species):
    """Find a more specific IPS name that starts with the input taxon."""
    normalized_input = normalize_species_name(species_name)
    prefix = f"{normalized_input} "

    specific_candidates = [
        name for name in allowed_species
        if normalize_species_name(name).startswith(prefix)
        and normalize_species_name(name).split()[1:] not in [["sp"], ["species"]]
    ]

    if specific_candidates:
        return max(specific_candidates, key=len)

    return None




def ollama_match(species_name, candidates, web_context="", allowed_species=None):
    candidate_names = [candidate[0] for candidate in candidates[:10]]
    allowed_species = set(allowed_species or candidate_names)

    prompt = f"""
You are matching diatom species names.

Input name:
{species_name}

Suggested candidates from the IPS table:
{json.dumps(candidate_names, ensure_ascii=False)}

Internet search evidence:
{web_context or "No useful web evidence was found."}

Choose a valid name from the IPS table only.
Prefer the suggested candidates, but you may choose another IPS name if the
internet evidence supports it. Do not invent or modify a name.
If no IPS name is reliable, return null.

Return JSON only:
{{"match": "IPS name or null", "confidence": 0.0, "reason": "short reason"}}
"""

    response = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "llama3.1:8b",
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0,
                "num_predict": 120
            }
        },
        timeout=300
    )
    response.raise_for_status()
    raw_result = response.json()["message"]["content"]

    try:
        result = json.loads(raw_result)
    except json.JSONDecodeError:
        return json.dumps({
            "proposed_match": None,
            "match": None,
            "confidence": 0.0,
            "reason": "The model returned invalid JSON."
        })

    model_match = result.get("match")
    result["proposed_match"] = model_match

    allowed_lookup = {
        str(name).strip().casefold(): name
        for name in allowed_species
    }
    canonical_match = allowed_lookup.get(
        str(model_match).strip().casefold()
    )

    specific_match = find_specific_taxon_match(
        species_name,
        allowed_species
    )

    if specific_match is not None:
        result["match"] = specific_match
        result["confidence"] = max(
            float(result.get("confidence", 0.0)),
            0.7
        )
        result["reason"] = (
            "A more specific IPS taxon was found from the input name."
        )
    elif canonical_match is None:
        fallback_match = find_genus_fallback(
            species_name,
            allowed_species
        )

        if fallback_match is not None:
            result["match"] = fallback_match
            result["confidence"] = 0.5
            result["reason"] = (
                "Exact species was not found; "
                "matched to the available genus-level IPS entry."
            )
        else:
            result["match"] = None
            result["confidence"] = 0.0
            result["reason"] = (
                "No exact or genus-level IPS match was found."
            )
    else:
        result["match"] = canonical_match

    return json.dumps(result, ensure_ascii=False)

 

def web_search(query, max_results=15):
    return list(
        DDGS().text(
            query,
            max_results=max_results
        )
    )




def match_missing_species_to_ips_species_list(
    ips_species,
    missing_species,
    path_to_save,
    limit=None
):

    ips_choices = sorted(ips_species)
    llm_matches = []

    print("Starting to search and match diatoms")
    names_to_match = (
        missing_species
        if limit is None
        else missing_species[:limit]
    )

    for missing_name in tqdm(
        names_to_match,
        desc="Searching and matching species",
        unit="species"
    ):
        candidates = get_candidates(missing_name, ips_choices, limit=50)

        search_queries = [
            f'"{missing_name}" diatom taxonomy',
            f'"{missing_name}" diatom taxonomy split',
            f'"{missing_name}" diatom taxonomy Europe'
        ]

        web_results = []
        for search_query in search_queries:
            try:
                web_results.extend(
                    web_search(search_query, max_results=5)
                )
            except Exception:
                continue

        unique_web_results = []
        seen_urls = set()
        for item in web_results:
            url = item.get("href", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_web_results.append(item)

        web_context = "\n\n".join(
            f"Title: {item.get('title', '')}\n"
            f"URL: {item.get('href', '')}\n"
            f"Text: {item.get('body', '')[:600]}"
            for item in unique_web_results[:10]
        )

        result = ollama_match(
            missing_name,
            candidates,
            web_context,
            allowed_species=ips_species
        )

        llm_matches.append({
            "missing_species": missing_name,
            "candidates": candidates,
            "search_queries": search_queries,
            "web_results": unique_web_results,
            "llm_result": result
        })
        
        
        
    llm_matches_df = pd.DataFrame(llm_matches)
    llm_matches_df["llm_result_parsed"] = (
        llm_matches_df["llm_result"]
        .apply(json.loads)
    )

    llm_results = pd.json_normalize(
        llm_matches_df["llm_result_parsed"]
    )

    llm_matches_df = pd.concat(
        [
            llm_matches_df.drop(columns="llm_result_parsed"),
            llm_results
        ],
        axis=1
        )
        
        
        # Read the data for water quality
    llm_matches_df.to_csv(
        f'{path_to_save}_raw_llm_data.csv',
        index=False,
        encoding="utf-8-sig"
        )
    
    llm_matches_df["llm_result_dict"] = (
    llm_matches_df["llm_result"]
    .apply(json.loads)
)

    llm_results = pd.json_normalize(
        llm_matches_df["llm_result_dict"]
    )

    llm_summary = pd.concat(
        [
            llm_matches_df[["missing_species"]].reset_index(drop=True),
            llm_results[
                ["match", "confidence", "proposed_match", "reason"]
            ].reset_index(drop=True)
        ],
        axis=1
    )
    llm_summary.to_csv(
            f'{path_to_save}_summary.csv',
            index=False,
            encoding="utf-8-sig"
            )

    return llm_summary


def perform_diatom_matching(
    df_fithobentoss,
    ips_index_values,
    path_to_save,
    llm_limit=None
):
    """Run exact, fuzzy, genus-level, and local-LLM matching."""
    missing_species, ips_species, _ = (
        find_unique_diatom_names_in_dataframe(
            df_fithobentoss,
            ips_index_values
        )
    )

    species_mapping = fuzzy_mathching_candiates(
        ips_species,
        missing_species
    )
    matched_df = apply_species_mappings(
        df_fithobentoss,
        ips_species,
        species_mapping
    )

    remaining_mask = matched_df["IPS species"].isna()
    remaining_species = (
        matched_df.loc[remaining_mask, "Sugas nosaukums"]
        .astype("string")
        .str.replace(r"\bvar\.(?=\S)", "var. ", regex=True)
        .str.split("(", n=1)
        .str[0]
        .str.strip()
        .dropna()
        .unique()
        .tolist()
    )

    llm_summary = pd.DataFrame(
        columns=[
            "missing_species",
            "match",
            "confidence",
            "proposed_match",
            "reason"
        ]
    )
    if remaining_species:
        llm_summary = match_missing_species_to_ips_species_list(
            ips_species,
            remaining_species,
            path_to_save,
            limit=llm_limit
        )

        llm_mapping = (
            llm_summary
            .dropna(subset=["match"])
            .set_index("missing_species")["match"]
            .to_dict()
        )
        matched_df = apply_species_mappings(
            matched_df,
            ips_species,
            llm_mapping
        )

    matched_df.to_csv(
        f"{path_to_save}_matched.csv",
        index=False,
        encoding="utf-8-sig"
    )
    return matched_df, llm_summary