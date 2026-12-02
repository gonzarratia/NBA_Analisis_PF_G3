import os
import time
import pandas as pd
from nba_api.stats.static import teams, players
from nba_api.stats.endpoints import (
    commonplayerinfo,
    leaguedashplayerstats,
    leaguegamefinder
)

# Crear carpeta data si no existe
os.makedirs("data", exist_ok=True)
TEMPORADAS = ["2025-26", "2026-27"]

# ---------------------------------------------------------
# 1. TABLA TEAM (Instantánea)
# ---------------------------------------------------------
print("Descargando equipos...")
df_team = pd.DataFrame(teams.get_teams())
df_team.to_csv("data/team.csv", index=False)
print("-> data/team.csv guardado.")

# ---------------------------------------------------------
# 2. TABLA PLAYER_STATS (1 consulta por temporada)
# ---------------------------------------------------------
print("Descargando estadísticas de jugadores...")
lista_stats = []
for temp in TEMPORADAS:
    stats = leaguedashplayerstats.LeagueDashPlayerStats(
        season=temp,
        per_mode_detailed="PerGame"
    ).get_data_frames()[0]
    stats["Year"] = temp
    lista_stats.append(stats)
    time.sleep(1.5)

df_stats_raw = pd.concat(lista_stats, ignore_index=True)

df_stats_mapeado = pd.DataFrame({
    "player_id": df_stats_raw["PLAYER_ID"],
    "Pos": "G-F",  # Se refinará luego con CommonPlayerInfo
    "Age": df_stats_raw["AGE"],
    "Tm": df_stats_raw["TEAM_ABBREVIATION"],
    "G": df_stats_raw["GP"],
    "GS": df_stats_raw["GP"],
    "MP": df_stats_raw["MIN"],
    "FG": df_stats_raw["FGM"],
    "FGA": df_stats_raw["FGA"],
    "FG%": df_stats_raw["FG_PCT"],
    "3P": df_stats_raw["FG3M"],
    "3PA": df_stats_raw["FG3A"],
    "3P%": df_stats_raw["FG3_PCT"],
    "2P": (df_stats_raw["FGM"] - df_stats_raw["FG3M"]).round(1),
    "2PA": (df_stats_raw["FGA"] - df_stats_raw["FG3A"]).round(1),
    "2P%": ((df_stats_raw["FGM"] - df_stats_raw["FG3M"]) / (df_stats_raw["FGA"] - df_stats_raw["FG3A"])).fillna(0).round(3),
    "eFG%": ((df_stats_raw["FGM"] + 0.5 * df_stats_raw["FG3M"]) / df_stats_raw["FGA"]).fillna(0).round(3),
    "FT": df_stats_raw["FTM"],
    "FTA": df_stats_raw["FTA"],
    "FT%": df_stats_raw["FT_PCT"],
    "ORB": df_stats_raw["OREB"],
    "DRB": df_stats_raw["DREB"],
    "TRB": df_stats_raw["REB"],
    "AST": df_stats_raw["AST"],
    "STL": df_stats_raw["STL"],
    "BLK": df_stats_raw["BLK"],
    "TOV": df_stats_raw["TOV"],
    "PF": df_stats_raw["PF"],
    "PTS": df_stats_raw["PTS"],
    "Year": df_stats_raw["Year"],
    "team_id": df_stats_raw["TEAM_ID"]
})
df_stats_mapeado.to_csv("data/NBA_players_stats_final.csv", index=False)
print("-> data/NBA_players_stats_final.csv guardado.")

# ---------------------------------------------------------
# 3. TABLA PARTIDOS BASE (LeagueGameFinder - 1 consulta por temporada)
# ---------------------------------------------------------
print("Descargando partidos...")
lista_partidos = []
for temp in TEMPORADAS:
    finder = leaguegamefinder.LeagueGameFinder(
        season_nullable=temp,
        league_id_nullable="00"
    ).get_data_frames()[0]
    finder["SEASON"] = temp
    lista_partidos.append(finder)
    time.sleep(1.5)

df_partidos = pd.concat(lista_partidos, ignore_index=True)
df_partidos.to_csv("data/partidos_api_raw.csv", index=False)
print("-> data/partidos_api_raw.csv guardado.")

# ---------------------------------------------------------
# 4. TABLA PLAYERS & COMMON_PLAYER_INFO (Solo jugadores activos)
# ---------------------------------------------------------
df_player_base = pd.DataFrame(players.get_players())
df_player_base.to_csv("data/player.csv", index=False)

ids_activos = df_stats_raw["PLAYER_ID"].unique()
info_jugadores = []

print(f"Descargando información biográfica de {len(ids_activos)} jugadores activos...")
for i, pid in enumerate(ids_activos, 1):
    try:
        info = commonplayerinfo.CommonPlayerInfo(player_id=pid, timeout=30).get_data_frames()[0]
        info_jugadores.append(info)
        if i % 50 == 0:
            print(f"   Progreso: {i}/{len(ids_activos)} jugadores...")
        time.sleep(0.7)  # Pausa de seguridad anti-bloqueo
    except Exception as e:
        print(f"   Aviso con player_id {pid}: {e}")
        time.sleep(3)

df_common = pd.concat(info_jugadores, ignore_index=True)
df_common.columns = [c.lower() for c in df_common.columns]
df_common.to_csv("data/common_player_info.csv", index=False)
print("-> data/common_player_info.csv guardado. ¡Extracción inicial lista!")