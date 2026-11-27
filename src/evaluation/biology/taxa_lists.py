### Source:
# https://www.miteco.gob.es/content/dam/miteco/es/agua/temas/estado-y-calidad-de-las-aguas/aguas-superficiales/programas-seguimiento/protocolos-de-muestreo,-laboratorio-y-c%C3%A1lculo-de-%C3%ADndices/210126MACROINVERTEBRADOS-RIOS-CALCULO-ONLINE_MITERD.pdf
#
ASPT_SCORES = {
# Arácnidos
    'Acariformes': 4,

    # Coleópteros
    'Chrysomelidae': 4,
    'Curculionidae': 4,
    'Dryopidae': 5,
    'Dytiscidae': 3,
    'Elmidae': 5,
    'Gyrinidae': 3,
    'Haliplidae': 4,
    'Helophoridae': 5,
    'Hydraenidae': 5,
    'Hydrochidae': 5,
    'Hydrophilidae': 3,
    'Hygrobiidae': 3,
    'Noteridae': 3,
    'Psephenidae': 3,
    'Scirtidae': 3,
    'Helodidae': 3,  # Synonym for Scirtidae listed in table

    # Crustáceos
    'Asellidae': 3,
    'Astacidae': 8,
    'Atyidae': 6,
    'Corophiidae': 6,
    'Gammaridae': 6,
    'Ostracoda': 3,
    'Palaemonidae': 6,

    # Dípteros
    'Anthomyiidae': 4,
    'Athericidae': 10,
    'Blephariceridae': 10,
    'Ceratopogonidae': 4,
    'Chironomidae': 2,
    'Culicidae': 2,
    'Dixidae': 4,
    'Dolichopodidae': 4,
    'Empididae': 4,
    'Ephydridae': 2,
    'Limoniidae': 4,
    'Psychodidae': 4,
    'Ptychopteridae': 4,
    'Rhagionidae': 4,
    'Scatophagidae': 4,
    'Sciomyzidae': 4,
    'Simuliidae': 5,
    'Stratiomyidae': 4,
    'Syrphidae': 1,
    'Tabanidae': 4,
    'Thaumaleidae': 2,
    'Tipulidae': 5,
    # Efemerópteros
    'Baetidae': 4,
    'Caenidae': 4,
    'Ephemerellidae': 7,
    'Ephemeridae': 10,
    'Heptageniidae': 10,
    'Leptophlebiidae': 10,
    'Oligoneuriidae': 5,
    'Polymitarcidae': 5,
    'Potamanthidae': 10,
    'Prosopistomatidae': 7,
    'Siphlonuridae': 10,

    # Heterópteros
    'Aphelocheiridae': 10,
    'Corixidae': 3,
    'Gerridae': 3,
    'Hydrometridae': 3,
    'Mesoveliidae': 3,
    'Naucoridae': 3,
    'Nepidae': 3,
    'Notonectidae': 3,
    'Pleidae': 3,
    'Veliidae': 3,

    # Hirudíneos
    'Erpobdellidae': 3,
    'Glossiphoniidae': 3,
    'Hirudidae': 3,
    'Hirudinidae': 3,  # Synonym listed in table
    'Piscicolidae': 4,

    # Neurópteros
    'Sialidae': 4,

    # Lepidópteros
    'Crambidae': 4,
    'Pyralidae': 4,  # Synonym listed in table

    # Moluscos
    'Ancylidae': 6,
    'Bithyniidae': 3,
    'Ferrissia': 6,
    'Hydrobiidae': 3,
    'Lymnaeidae': 3,
    'Neritidae': 6,
    'Physidae': 3,
    'Planorbidae': 3,
    'Sphaeriidae': 3,
    'Thiaridae': 6,
    'Unionidae': 6,
    'Valvatidae': 3,
    'Viviparidae': 6,

    # Odonatos
    'Aeshnidae': 8,
    'Calopterygidae': 8,
    'Coenagrionidae': 6,
    'Cordulegastridae': 8,
    'Corduliidae': 8,
    'Gomphidae': 8,
    'Lestidae': 8,
    'Libellulidae': 8,
    'Platycnemididae': 6,

    # Oligoquetos
    'Oligochaeta': 1,  # Applies to all ("Todos")

    # Plecópteros
    'Capniidae': 10,
    'Chloroperlidae': 10,
    'Leuctridae': 10,
    'Nemouridae': 7,
    'Perlidae': 10,
    'Perlodidae': 10,
    'Taeniopterygidae': 10,
    # Tricópteros
    'Beraeidae': 10,
    'Brachycentridae': 10,
    'Calamoceratidae': 10,
    'Ecnomidae': 7,
    'Glossosomatidae': 8,
    'Goeridae': 10,
    'Hydropsychidae': 5,
    'Hydroptilidae': 6,
    'Lepidostomatidae': 10,
    'Leptoceridae': 10,
    'Limnephilidae': 7,
    'Molannidae': 10,
    'Odontoceridae': 10,
    'Philopotamidae': 8,
    'Phryganeidae': 10,
    'Polycentropodidae': 7,
    'Psychomyiidae': 8,
    'Rhyacophilidae': 7,
    'Sericostomatidae': 10,
    'Uenoidae': 10,
    'Thremmatidae': 10,  # Synonym listed in table

    # Turbelarios
    'Dendrocoelidae': 5,
    'Dugesiidae': 5,
    'Planariidae': 5,
}


ERISTALINI_GENERA = {
    'Eristalis', 
    'Eristalinus', 
    'Helophilus', 
    'Myathropa', 
    'Mallota', 
    'Anasimyia', 
    'Lejops'
}

CASE_BEARING_FAMILIES = {
    'Limnephilidae', 'Goeridae', 'Sericostomatidae', 'Glossosomatidae',
    'Leptoceridae', 'Brachycentridae', 'Phryganeidae', 'Odontoceridae',
    'Molannidae', 'Lepidostomatidae', 'Beraeidae', 'Apataniidae'
}