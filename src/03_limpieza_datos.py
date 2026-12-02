import pandas as pd

print("Iniciando limpieza de datos...")

# ---------------------------------------------------------
# 1. LIMPIEZA DE PLAYERS_INFO (player.csv + common_player_info.csv)
# ---------------------------------------------------------
df_player = pd.read_csv("data/player.csv")
df_common = pd.read_csv("data/common_player_info.csv")

df_merged = df_player.merge(
    df_common,
    left_on="id",
    right_on="person_id",
    how="inner"  # Nos quedamos con los jugadores activos descargados de las temporadas actuales
)

df_players_final = df_merged[[
    "id", "first_name_x", "last_name_x", "full_name",
    "is_active", "birthdate", "country", "height", "weight", "position"
]].rename(columns={
    "id": "player_id",
    "first_name_x": "first_name",
    "last_name_x": "last_name"
})

df_players_final["birthdate"] = pd.to_datetime(df_players_final["birthdate"], errors="coerce").dt.strftime("%Y-%m-%d")
df_players_final["first_name"] = df_players_final.apply(
    lambda r: r["full_name"].split()[0] if pd.isna(r["first_name"]) else r["first_name"], axis=1
)
df_players_final["country"] = df_players_final["country"].fillna("Other")

def height_to_m(h):
    try:
        feet, inches = str(h).split("-")
        return round(((int(feet) * 12 + int(inches)) * 2.54) / 100, 2)
    except:
        return None

df_players_final["height"] = df_players_final["height"].apply(height_to_m)
df_players_final["weight"] = (pd.to_numeric(df_players_final["weight"], errors="coerce") * 0.453592).round(2)

df_players_final["height"] = df_players_final["height"].fillna(df_players_final["height"].mean()).round(2)
df_players_final["weight"] = df_players_final["weight"].fillna(df_players_final["weight"].mean()).round(2)

# Guardamos mapa de posiciones reales para usar en Player_Stats
mapa_posiciones = df_players_final.set_index("player_id")["position"].to_dict()

df_players_clean = df_players_final.drop(columns=["position"])
df_players_clean.to_csv("data/players_info_limpio.csv", index=False)
print("-> data/players_info_limpio.csv generado.")

# ---------------------------------------------------------
# 2. LIMPIEZA DE TEAM
# ---------------------------------------------------------
df_team = pd.read_csv("data/team.csv")
df_team["year_founded"] = df_team["year_founded"].astype("Int64")
df_team.to_csv("data/team_limpio.csv", index=False)
print("-> data/team_limpio.csv generado.")

# ---------------------------------------------------------
# 3. LIMPIEZA DE INACTIVE_PLAYERS
# ---------------------------------------------------------
df_inactive = pd.read_csv("data/inactive_players.csv", dtype={"game_id": str})
cols_inact = ["game_id", "player_id", "first_name", "last_name", "jersey_num", "team_id", "team_abbreviation"]
df_inactive = df_inactive[[c for c in cols_inact if c in df_inactive.columns]].copy()

df_inactive["first_name"] = df_inactive["first_name"].fillna("Unknown")
df_inactive["last_name"] = df_inactive["last_name"].fillna("Unknown")
df_inactive["jersey_num"] = df_inactive["jersey_num"].fillna("Unknown").astype(str)
df_inactive = df_inactive.dropna(subset=["player_id", "team_id"])
df_inactive["player_id"] = df_inactive["player_id"].astype(int)
df_inactive["team_id"] = df_inactive["team_id"].astype(int)
df_inactive.to_csv("data/inactive_players_limpio.csv", index=False)
print("-> data/inactive_players_limpio.csv generado.")

# ---------------------------------------------------------
# 4. LIMPIEZA DE GAME_SUMMARY
# ---------------------------------------------------------
df_game = pd.read_csv("data/game_summary.csv", dtype={"game_id": str})
cols_game = [
    "game_date_est", "game_sequence", "game_id", "game_status_id",
    "game_status_text", "gamecode", "home_team_id", "visitor_team_id",
    "season", "live_period"
]
df_game = df_game[[c for c in cols_game if c in df_game.columns]].copy()
df_game["game_date_est"] = pd.to_datetime(df_game["game_date_est"], errors="coerce").dt.strftime("%Y-%m-%d")
df_game["game_sequence"] = pd.to_numeric(df_game["game_sequence"], errors="coerce").fillna(1).astype(int)
df_game["game_status_text"] = df_game["game_status_text"].fillna("Final")
df_game = df_game.drop_duplicates(subset=["game_id"])
df_game.to_csv("data/game_summary_limpio.csv", index=False)
print("-> data/game_summary_limpio.csv generado.")

# ---------------------------------------------------------
# 5. LIMPIEZA DE LINE_SCORE
# ---------------------------------------------------------
df_line = pd.read_csv("data/line_score.csv", dtype={"game_id": str})
df_line["game_date_est"] = pd.to_datetime(df_line["game_date_est"], errors="coerce").dt.strftime("%Y-%m-%d")
df_line["game_sequence"] = pd.to_numeric(df_line["game_sequence"], errors="coerce").fillna(1).astype(int)

cols_pts = [c for c in df_line.columns if c.startswith("pts_")]
df_line[cols_pts] = df_line[cols_pts].fillna(0.0)
df_line = df_line.drop_duplicates(subset=["game_id"])
df_line.to_csv("data/line_score_limpio.csv", index=False)
print("-> data/line_score_limpio.csv generado.")

# ---------------------------------------------------------
# 6. LIMPIEZA DE PLAYER_STATS
# ---------------------------------------------------------
df_stats = pd.read_csv("data/NBA_players_stats_final.csv")
df_stats["Age"] = pd.to_numeric(df_stats["Age"], errors="coerce").fillna(0).astype(int)
df_stats["Pos"] = df_stats["player_id"].map(mapa_posiciones).fillna("G-F")

# Normalizar formato de temporada de "2025-26" a "2025-2026" para mantener consistencia con el histórico
df_stats["Year"] = df_stats["Year"].apply(
    lambda y: f"{y.split('-')[0]}-20{y.split('-')[1]}" if len(str(y)) == 7 else str(y)
)

pct_cols = ["FG%", "3P%", "2P%", "eFG%", "FT%"]
df_stats[pct_cols] = df_stats[pct_cols].fillna(0)

# Unir full_name desde players_info_limpio
df_stats = df_stats.merge(df_players_clean[["player_id", "full_name"]], on="player_id", how="left")
df_stats["full_name"] = df_stats["full_name"].fillna("Unknown")

# Reordenar full_name a segunda posición
cols = list(df_stats.columns)
cols.insert(1, cols.pop(cols.index("full_name")))
df_stats = df_stats[cols]

df_stats.to_csv("data/player_stats_limpio.csv", index=False)
print("-> data/player_stats_limpio.csv generado.")
print("¡Limpieza completada con éxito!")