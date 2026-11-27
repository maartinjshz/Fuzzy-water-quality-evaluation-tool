def check_diversity_group(taxonomy, traits=None, abundance=1):
    """Checks the fetched taxonomy and traits against the DSFI table rules."""
    if not taxonomy:
        return "Unknown"

    # 1. Define the table rules
    positive_genera = ['Gammarus', 'Elmis', 'Limnius', 'Elodes', 'Ancylus']
    positive_families = ['Rhyacophilidae']
    positive_orders = ['Plecoptera', 'Ephemeroptera']
    positive_higher_taxa = ['Tricladida'] # Tricladida is an order

    negative_genera = ['Helobdella', 'Erpobdella', 'Asellus', 'Sialis', 'Chironomus', 'Sphaerium', 'Lymnaea']
    negative_families = ['Psychodidae']
    negative_higher_taxa = ['Eristalini'] # Eristalini is a tribe, might need deeper API data or assume genus mapping
    
    # Extract ranks for easy checking
    gen = taxonomy.get('genus')
    fam = taxonomy.get('family')
    ordr = taxonomy.get('order')
    cls = taxonomy.get('class')
    tribe = taxonomy.get('tribe')
    
    traits = traits or {}

    # 2. Check Positive Groups
    if gen in positive_genera: return 1
    if fam in positive_families: return 1
    if ordr in positive_orders: return 1
    if ordr in positive_higher_taxa: return 1
    
    if tribe in negative_higher_taxa: return -1  # Check for negative tribe (Eristalini)
    
    # Trait-based check for Trichoptera
    if ordr == 'Trichoptera':
        if traits.get('is_case_bearing'):
            return 1
        else:
            return 0

    # 3. Check Negative Groups
    if gen in negative_genera: return -1
    if fam in negative_families: return -1
    
    # Abundance-based check for Oligochaeta (Oligochaeta is a subclass)
    if cls == 'Oligochaeta' or taxonomy.get('subclass') == 'Oligochaeta':
        if abundance >= 100:
            return -1
        else:
            return 0

    return 0




def IG_1(taxons, diversity_group, taxon_counts):
    """
    Function to calculate the IG_1 index based on taxonomic data and diversity group.
    This is a placeholder for the actual implementation.
    """
    IG1_TAXA = {
        'Brachyptera', 'Capnia', 'Leuctra', 'Isogenus', 
        'Isoperla', 'Isoptena', 'Perlodes', 'Protonemura', 
        'Siphonoperla', 'Ephemeridae', 'Limnius', 
        'Glossosomatidae', 'Sericostomatidae'
    }
    matched_taxa = set(taxons).intersection(IG1_TAXA)
    
    count = len(matched_taxa)
    # Placeholder logic for IG_1 calculation
    if diversity_group <= -2:
        return IG_2(taxons, diversity_group, taxon_counts)
    if count >= 2:
        if diversity_group >= -1 and diversity_group <= 3:
            return 5
        elif diversity_group >= 4 and diversity_group <= 9:
            return 6
        else:
            return 7
    elif count == 1:
        if diversity_group >= -1 and diversity_group <= 3:
            return 4
        elif diversity_group >= 4 and diversity_group <= 9:
            return 5
        else:
            return 6
    
    return IG_2(taxons, diversity_group, taxon_counts)  # Fallback to IG_2 if no matches



def IG_2(taxons, diversity_group, taxon_counts):
    IG2_TAXA = {
        'Amphinemura', 'Taeniopteryx', 'Ametropodidae', 'Ephemerellidae', 
        'Heptageniidae', 'Leptophlebiidae', 'Siphlonuridae', 'Elmis', 
        'Elodes', 'Rhyacophilidae', 'Goeridae', 'Ancylus'
    }
    matched_taxa = set(taxons).intersection(IG2_TAXA)

    asellus_count = taxon_counts.get('Asellus', 0)
    chironomus_count = taxon_counts.get('Chironomus', 0)

    # 2. Check override rules in order of severity
    # If Chironomus >= 5, downgrade to IG 4
    if chironomus_count >= 5:
        return IG_4(taxons, diversity_group, taxon_counts)
    
    # If Asellus >= 5, downgrade to IG 3
    if asellus_count >= 5:
        return IG_5(taxons, diversity_group, taxon_counts)
    
    if len(matched_taxa) > 0:
        if diversity_group <= 3:
            return 4
        else:
            return 5
    
    return IG_3(taxons, diversity_group, taxon_counts)  # Fallback to IG_1 if no matches


def IG_3(taxons, diversity_group, taxon_counts):
    # IG1_IG2_TRICHOPTERA = {'Glossosomatidae', 'Sericostomatidae', 'Rhyacophilidae', 'Goeridae'}
    Other_Trichoptera_count = taxon_counts.get('Other_Trichoptera', 0) >= 5
    gammarus = taxon_counts.get('Gammarus', 0) >= 10
    Caenidae = 'Caenidae' in taxons
    
    
    if taxon_counts.get('Chironomus', 0) > 5:
        return IG_4(taxons, diversity_group, taxon_counts)
    
    if Other_Trichoptera_count or gammarus or Caenidae:
        if diversity_group <= -2:
            return 3
        else:
            return 4
    
    return IG_4(taxons, diversity_group, taxon_counts)  # Fallback to IG_4 if no matches

def IG_4(taxons, diversity_group, taxon_counts):
    matched_criteria  = []
    if 'Asellus' in taxons:
        matched_criteria.append('Asellus')

    # 3. Caenidae (Simple Presence)
    if 'Caenidae' in taxons:
        matched_criteria.append('Caenidae')

    # 4. Sialis (Simple Presence)
    if 'Sialis' in taxons:
        matched_criteria.append('Sialis')

    # 5. Other Trichoptera (Simple Presence)
    if taxon_counts.get('Other_Trichoptera', 0) >= 5:
        matched_criteria.append('Other Trichoptera')
        
    if len(matched_criteria) == 1:
        if diversity_group <= -2:
            return 2
        elif diversity_group >= -1 and diversity_group <= 9:
            return 3
    elif len(matched_criteria) > 1:
        if diversity_group <= 3:
            return 3
        elif diversity_group >= 4 and diversity_group <= 9:
            return 4
    
    else:
        return IG_5(taxons, diversity_group, taxon_counts)  # Fallback to IG_5 if no matches
    
    
    
def IG_5(taxons, diversity_group, taxon_counts):
    if taxon_counts.get('Eristalini', 0) >= 2:
        return IG_6(taxons, diversity_group, taxon_counts)
    
    matched_criteria = []
 
    
    gammarus_count = taxon_counts.get('Gammarus', 0)
    if 1 <= gammarus_count < 10:
        matched_criteria.append('Gammarus < 10')

    # Baetidae (Praesentia)
    if 'Baetidae' in taxons:
        matched_criteria.append('Baetidae')

    # Simuliidae >= 25
    if taxon_counts.get('Simuliidae', 0) >= 25:
        matched_criteria.append('Simuliidae >= 25')
 
    if len(matched_criteria) == 1 or taxon_counts.get('Oligochaeta', 0) >= 100:
        if diversity_group <= 3:
            return 2
        elif diversity_group >= 4 and diversity_group <= 9:
            return 3
    
    elif len(matched_criteria) > 1:
        if diversity_group <= -2:
            return 2
        elif diversity_group >= -1 and diversity_group <= 9:
            return 3
    
    
    return IG_6(taxons, diversity_group, taxon_counts)  # Fallback to IG_6 if no matches


def IG_6(taxons, diversity_group, taxon_counts):
    # IG6_TAXA = {'Tubificidae', 'Psychodidae', 'Chironomidae', 'Eristalini'}
    # matched_taxa = set(taxons).intersection(IG6_TAXA)
    
    # if matched_taxa:
    #     if diversity_group <= 3:
    #         return 1
    return 1