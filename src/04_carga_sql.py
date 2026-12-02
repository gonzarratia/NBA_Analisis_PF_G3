import pandas as pd
import pyodbc

# ---------------------------------------------------------
# 1. CONEXIÓN A SQL SERVER
# ---------------------------------------------------------
server = r'DESKTOP-MOF17F3\SQLEXPRESS'
database = 'DB_NBA'
driver = 'ODBC Driver 17 for SQL Server'

conn_str = f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};Trusted_Connection=yes;"
conn = pyodbc.connect(conn_str)
cursor = conn.cursor()
print("Conexión exitosa a SQL Server.")

def to_int(val, default=0):
    return int(float(val)) if pd.notnull(val) else default

def to_float(val, default=0.0):
    return float(val) if pd.notnull(val) else default

# ---------------------------------------------------------
# 2. CARGA TABLA TEAM
# ---------------------------------------------------------
df_team = pd.read_csv("data/team_limpio.csv")
for _, row in df_team.iterrows():
    cursor.execute("SELECT 1 FROM Team WHERE team_id = ?", to_int(row["id"]))
    if not cursor.fetchone():
        cursor.execute("""
            INSERT INTO Team (team_id, full_name, abbreviation, nickname, city, state, year_founded)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, to_int(row["id"]), str(row["full_name"]), str(row["abbreviation"]), str(row["nickname"]),
             str(row["city"]), str(row["state"]), to_int(row["year_founded"]))
conn.commit()
print("-> Tabla Team actualizada.")

# ---------------------------------------------------------
# 3. CARGA TABLA PLAYERS
# ---------------------------------------------------------
df_player = pd.read_csv("data/players_info_limpio.csv")
for _, row in df_player.iterrows():
    cursor.execute("SELECT 1 FROM Players WHERE player_id = ?", to_int(row["player_id"]))
    if not cursor.fetchone():
        cursor.execute("""
            INSERT INTO Players (player_id, first_name, last_name, full_name, is_active, birthdate, country, height, weight)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, to_int(row["player_id"]), str(row["first_name"]), str(row["last_name"]), str(row["full_name"]),
             to_int(row["is_active"]), row["birthdate"] if pd.notnull(row["birthdate"]) else None,
             str(row["country"]), to_float(row["height"]), to_float(row["weight"]))
conn.commit()
print("-> Tabla Players actualizada.")

# ---------------------------------------------------------
# 4. CARGA TABLA GAME_SUMMARY (Filtrando filas sin equipos válidos)
# ---------------------------------------------------------
df_game = pd.read_csv("data/game_summary_limpio.csv")
df_game = df_game.dropna(subset=["game_id", "home_team_id", "visitor_team_id", "game_date_est"])

for _, row in df_game.iterrows():
    try:
        cursor.execute("""
            INSERT INTO Game_Summary (
                game_id, game_date_est, game_sequence, game_status_id, game_status_text,
                gamecode, home_team_id, visitor_team_id, season, live_period
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, to_int(row["game_id"]), str(row["game_date_est"]), to_int(row["game_sequence"], 1),
             to_int(row["game_status_id"], 3), str(row["game_status_text"]), str(row.get("gamecode", "")),
             to_int(row["home_team_id"]), to_int(row["visitor_team_id"]),
             to_int(row["season"], 2025), to_int(row["live_period"], 4))
    except pyodbc.IntegrityError:
        continue
conn.commit()
print("-> Tabla Game_Summary actualizada.")

# ---------------------------------------------------------
# 5. CARGA TABLA LINE_SCORE
# ---------------------------------------------------------
df_line = pd.read_csv("data/line_score_limpio.csv")
df_line = df_line.dropna(subset=["game_id", "team_id_home", "team_id_away", "game_date_est"])

cols_line = [
    "game_date_est", "game_sequence", "game_id", "team_id_home", "team_abbreviation_home",
    "team_wins_losses_home", "pts_qtr1_home", "pts_qtr2_home", "pts_qtr3_home", "pts_qtr4_home",
    "pts_ot1_home", "pts_ot2_home", "pts_ot3_home", "pts_ot4_home", "pts_ot5_home",
    "pts_ot6_home", "pts_ot7_home", "pts_ot8_home", "pts_ot9_home", "pts_ot10_home", "pts_home",
    "team_id_away", "team_abbreviation_away", "team_wins_losses_away", "pts_qtr1_away", "pts_qtr2_away",
    "pts_qtr3_away", "pts_qtr4_away", "pts_ot1_away", "pts_ot2_away", "pts_ot3_away", "pts_ot4_away",
    "pts_ot5_away", "pts_ot6_away", "pts_ot7_away", "pts_ot8_away", "pts_ot9_away", "pts_ot10_away", "pts_away"
]

for _, row in df_line.iterrows():
    try:
        valores = [
            str(row["game_date_est"]), to_int(row["game_sequence"], 1), to_int(row["game_id"]),
            to_int(row["team_id_home"]), str(row["team_abbreviation_home"]), str(row["team_wins_losses_home"]),
            *[to_float(row[c]) for c in cols_line[6:21]],
            to_int(row["team_id_away"]), str(row["team_abbreviation_away"]), str(row["team_wins_losses_away"]),
            *[to_float(row[c]) for c in cols_line[24:39]]
        ]
        cursor.execute(f"""
            INSERT INTO Line_Score ({', '.join(cols_line)})
            VALUES ({', '.join(['?'] * len(cols_line))})
        """, valores)
    except pyodbc.IntegrityError:
        continue
conn.commit()
print("-> Tabla Line_Score actualizada.")

# ---------------------------------------------------------
# 6. CARGA TABLA INACTIVE_PLAYERS
# ---------------------------------------------------------
df_inactive = pd.read_csv("data/inactive_players_limpio.csv")
df_inactive = df_inactive.dropna(subset=["game_id", "player_id", "team_id"])

for _, row in df_inactive.iterrows():
    try:
        cursor.execute("""
            INSERT INTO Inactive_Players (game_id, player_id, first_name, last_name, jersey_num, team_id, team_abbreviation)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, to_int(row["game_id"]), to_int(row["player_id"]), str(row["first_name"]),
             str(row["last_name"]), str(row["jersey_num"]), to_int(row["team_id"]), str(row["team_abbreviation"]))
    except pyodbc.IntegrityError:
        continue
conn.commit()
print("-> Tabla Inactive_Players actualizada.")

# ---------------------------------------------------------
# 7. CARGA TABLA PLAYER_STATS
# ---------------------------------------------------------
df_stats = pd.read_csv("data/player_stats_limpio.csv")
df_stats.rename(columns={
    "FG%": "FG_pct", "3P": "Three_P", "3PA": "Three_PA", "3P%": "Three_P_pct",
    "2P": "Two_P", "2PA": "Two_PA", "2P%": "Two_P_pct", "eFG%": "eFG_pct", "FT%": "FT_pct"
}, inplace=True)

df_stats = pd.read_csv("data/player_stats_limpio.csv")
df_stats = df_stats.rename(columns={
    "FG%": "FG_pct", "3P": "Three_P", "3PA": "Three_PA", "3P%": "Three_P_pct",
    "2P": "Two_P", "2PA": "Two_PA", "2P%": "Two_P_pct", "eFG%": "eFG_pct", "FT%": "FT_pct"
})

# Convertir posiciones largas de la API a siglas cortas para SQL Server
mapa_pos_corto = {
    "Guard": "G",
    "Forward": "F",
    "Center": "C",
    "Guard-Forward": "G-F",
    "Forward-Guard": "F-G",
    "Forward-Center": "F-C",
    "Center-Forward": "C-F"
}
df_stats["Pos"] = df_stats["Pos"].replace(mapa_pos_corto).str[:5]

for _, row in df_stats.iterrows():
    try:
        cursor.execute("""
            INSERT INTO Player_Stats (
                player_id, full_name, Pos, Age, Tm, G, GS, MP, FG, FGA, FG_pct,
                Three_P, Three_PA, Three_P_pct, Two_P, Two_PA, Two_P_pct,
                eFG_pct, FT, FTA, FT_pct, ORB, DRB, TRB, AST, STL, BLK,
                TOV, PF, PTS, [Year], team_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, to_int(row["player_id"]), str(row["full_name"]), str(row["Pos"]), to_int(row["Age"]), str(row["Tm"]),
             to_int(row["G"]), to_int(row["GS"]), to_float(row["MP"]), to_float(row["FG"]), to_float(row["FGA"]), to_float(row["FG_pct"]),
             to_float(row["Three_P"]), to_float(row["Three_PA"]), to_float(row["Three_P_pct"]),
             to_float(row["Two_P"]), to_float(row["Two_PA"]), to_float(row["Two_P_pct"]), to_float(row["eFG_pct"]),
             to_float(row["FT"]), to_float(row["FTA"]), to_float(row["FT_pct"]), to_float(row["ORB"]), to_float(row["DRB"]),
             to_float(row["TRB"]), to_float(row["AST"]), to_float(row["STL"]), to_float(row["BLK"]), to_float(row["TOV"]),
             to_float(row["PF"]), to_float(row["PTS"]), str(row["Year"]), to_int(row["team_id"]))
    except pyodbc.IntegrityError:
        continue
conn.commit()
print("-> Tabla Player_Stats actualizada. ¡Carga en SQL Server completada!")
cursor.close()
conn.close()