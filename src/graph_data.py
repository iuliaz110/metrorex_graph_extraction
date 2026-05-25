# src/graph_data.py

SEGMENTS = [
    # =========================
    # M1
    # =========================
    ("M1", "Dristor 2", "Piata Muncii", 2),
    ("M1", "Piata Muncii", "Iancului", 2),
    ("M1", "Iancului", "Obor", 2),
    ("M1", "Obor", "Stefan cel Mare", 2),
    ("M1", "Stefan cel Mare", "Piata Victoriei", 2),
    ("M1", "Piata Victoriei", "Gara de Nord", 2),
    ("M1", "Gara de Nord", "Basarab", 2),
    ("M1", "Basarab", "Crangasi", 2),
    ("M1", "Crangasi", "Petrache Poenaru", 2),
    ("M1", "Petrache Poenaru", "Grozavesti", 2),
    ("M1", "Grozavesti", "Eroilor", 2),
    ("M1", "Eroilor", "Izvor", 2),
    ("M1", "Izvor", "Piata Unirii", 2),
    ("M1", "Piata Unirii", "Timpuri Noi", 2),
    ("M1", "Timpuri Noi", "Mihai Bravu", 2),
    ("M1", "Mihai Bravu", "Dristor 1", 2),

    ("M1", "Dristor 1", "Nicolae Grigorescu", 2),
    ("M1", "Nicolae Grigorescu", "Titan", 2),
    ("M1", "Titan", "Costin Georgian", 2),
    ("M1", "Costin Georgian", "Republica", 2),

    # ramura Pantelimon
    ("M1", "Nicolae Grigorescu", "Pantelimon", 3),

    # =========================
    # M2
    # =========================
    ("M2", "Pipera", "Aurel Vlaicu", 2),
    ("M2", "Aurel Vlaicu", "Aviatorilor", 2),
    ("M2", "Aviatorilor", "Piata Victoriei", 2),
    ("M2", "Piata Victoriei", "Piata Romana", 2),
    ("M2", "Piata Romana", "Universitate", 2),
    ("M2", "Universitate", "Piata Unirii", 2),
    ("M2", "Piata Unirii", "Tineretului", 2),
    ("M2", "Tineretului", "Eroii Revolutiei", 2),
    ("M2", "Eroii Revolutiei", "Constantin Brancoveanu", 2),
    ("M2", "Constantin Brancoveanu", "Piata Sudului", 2),
    ("M2", "Piata Sudului", "Aparatorii Patriei", 2),
    ("M2", "Aparatorii Patriei", "Dimitrie Leonida", 2),
    ("M2", "Dimitrie Leonida", "Berceni", 2),
    ("M2", "Berceni", "Tudor Arghezi", 2),

    # =========================
    # M3
    # =========================
    ("M3", "Preciziei", "Pacii", 2),
    ("M3", "Pacii", "Gorjului", 2),
    ("M3", "Gorjului", "Lujerului", 2),
    ("M3", "Lujerului", "Politehnica", 2),
    ("M3", "Politehnica", "Eroilor", 2),
    ("M3", "Eroilor", "Izvor", 2),
    ("M3", "Izvor", "Piata Unirii", 2),
    ("M3", "Piata Unirii", "Timpuri Noi", 2),
    ("M3", "Timpuri Noi", "Mihai Bravu", 2),
    ("M3", "Mihai Bravu", "Dristor 1", 2),
    ("M3", "Dristor 1", "Nicolae Grigorescu", 2),
    ("M3", "Nicolae Grigorescu", "1 Decembrie 1918", 2),
    ("M3", "1 Decembrie 1918", "Nicolae Teclu", 2),
    ("M3", "Nicolae Teclu", "Anghel Saligny", 2),

    # =========================
    # M4
    # =========================
    # folosim "Gara de Nord" ca nume canonic pentru transferul cu M1
    ("M4", "Gara de Nord", "Basarab", 2),
    ("M4", "Basarab", "Grivita", 2),
    ("M4", "Grivita", "1 Mai", 2),
    ("M4", "1 Mai", "Jiului", 2),
    ("M4", "Jiului", "Parc Bazilescu", 2),
    ("M4", "Parc Bazilescu", "Laminorului", 2),
    ("M4", "Laminorului", "Straulesti", 2),
    ("M4", "Straulesti", "Depou Straulesti", 2),

    # =========================
    # M5
    # =========================
    ("M5", "Valea Ialomitei", "Constantin Brancusi", 2),
    ("M5", "Raul Doamnei", "Constantin Brancusi", 2),
    ("M5", "Constantin Brancusi", "Romancierilor", 2),
    ("M5", "Romancierilor", "Parc Drumul Taberei", 2),
    ("M5", "Parc Drumul Taberei", "Tudor Vladimirescu", 2),
    ("M5", "Tudor Vladimirescu", "Favorit", 2),
    ("M5", "Favorit", "Orizont", 2),
    ("M5", "Orizont", "Academia Militara", 2),
    ("M5", "Academia Militara", "Eroilor", 2),
]

TRANSFERS = {
    "Piata Victoriei": [
        ("M1", "M2", 4),
    ],
    "Piata Unirii": [
        ("M1", "M2", 4),
        ("M1", "M3", 4),
        ("M2", "M3", 4),
    ],
    "Eroilor": [
        ("M1", "M3", 4),
        ("M1", "M5", 4),
        ("M3", "M5", 4),
    ],
    "Basarab": [
        ("M1", "M4", 4),
    ],
    "Gara de Nord": [
        ("M1", "M4", 5),
    ],
}

LINE_COLORS = {
    "M1": (241, 179, 0),   # galben
    "M2": (0, 84, 159),    # albastru
    "M3": (226, 30, 38),   # rosu
    "M4": (85, 107, 47),   # verde inchis
    "M5": (245, 169, 0),   # portocaliu/galben
}