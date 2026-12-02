import os
import time
import pandas as pd
from nba_api.stats.endpoints import boxscoresummaryv3

df_raw = pd.read_csv("data/partidos_api_raw.csv", dtype={"GAME_ID": str})
df_raw = df_raw[df_raw["GAME_ID"].str.startswith(("002", "004"))]
game_ids = df_raw["GAME_ID"].unique()

archivo_summary = "data/game_summary.csv"
archivo_linescore = "data/line_score.csv"
archivo_inactivos = "data/inactive_players.csv"

def cargar_previos():
    df_s = pd.read_csv(archivo_summary, dtype={"game_id": str}) if os.path.exists(archivo_summary) else pd.DataFrame()
    df_l = pd.read_csv(archivo_linescore, dtype={"game_id": str}) if os.path.exists(archivo_linescore) else pd.DataFrame()
    df_i = pd.read_csv(archivo_inactivos, dtype={"game_id": str}) if os.path.exists(archivo_inactivos) else pd.DataFrame()
    return df_s, df_l, df_i

df_sum_prev, df_ls_prev, df_in_prev = cargar_previos()
procesados = set(df_sum_prev["game_id"].unique()) if not df_sum_prev.empty else set()
pendientes = [gid for gid in game_ids if gid not in procesados]

print(f"Total partidos oficiales: {len(game_ids)} | Ya guardados: {len(procesados)} | Pendientes: {len(pendientes)}")

lista_summary, lista_linescore, lista_inactivos = [], [], []
errores_seguidos = 0

def guardar_lote():
    global df_sum_prev, df_ls_prev, df_in_prev, lista_summary, lista_linescore, lista_inactivos
    if lista_summary:
        df_sum_prev = pd.concat([df_sum_prev] + lista_summary, ignore_index=True)
        df_sum_prev.to_csv(archivo_summary, index=False)
        lista_summary = []
    if lista_linescore:
        df_ls_prev = pd.concat([df_ls_prev, pd.DataFrame(lista_linescore)], ignore_index=True)
        df_ls_prev.to_csv(archivo_linescore, index=False)
        lista_linescore = []
    if lista_inactivos:
        df_in_prev = pd.concat([df_in_prev] + lista_inactivos, ignore_index=True)
        df_in_prev.to_csv(archivo_inactivos, index=False)
        lista_inactivos = []

for i, gid in enumerate(pendientes, 1):
    try:
        box = boxscoresummaryv3.BoxScoreSummaryV3(game_id=gid, timeout=30)
        dfs = box.get_data_frames()

        # En V3: dfs[0] = GameSummary, dfs[3] = InactivePlayers, dfs[4] = LineScore
        df_s = dfs[0].copy()
        df_s.columns = [c.lower() for c in df_s.columns]
        # Normalizar nombres de columnas de V3 al esquema de V2
        df_s = df_s.rename(columns={
            "gameid": "game_id",
            "gametimeutc": "game_date_est",
            "gamestatus": "game_status_id",
            "gamestatustext": "game_status_text",
            "gamecode": "gamecode",
            "hometeamid": "home_team_id",
            "awayteamid": "visitor_team_id",
            "period": "live_period"
        })
        if "game_sequence" not in df_s.columns:
            df_s["game_sequence"] = 1
        if "season" not in df_s.columns:
            df_s["season"] = int("20" + gid[3:5])
        lista_summary.append(df_s)

        if len(dfs) > 3 and not dfs[3].empty:
            df_i = dfs[3].copy()
            df_i.columns = [c.lower() for c in df_i.columns]
            df_i = df_i.rename(columns={
                "personid": "player_id",
                "firstname": "first_name",
                "familyname": "last_name",
                "jerseynum": "jersey_num",
                "teamid": "team_id",
                "teamtricode": "team_abbreviation"
            })
            df_i["game_id"] = gid
            lista_inactivos.append(df_i)

        if len(dfs) > 4 and len(dfs[4]) == 2:
            df_l = dfs[4].copy()
            df_l.columns = [c.lower() for c in df_l.columns]
            s_row = df_s.iloc[0]
            home_id = s_row["home_team_id"]
            home = df_l[df_l["teamid"] == home_id].iloc[0]
            away = df_l[df_l["teamid"] != home_id].iloc[0]

            fila_line = {
                "game_date_est": s_row["game_date_est"],
                "game_sequence": s_row["game_sequence"],
                "game_id": gid,
                "team_id_home": home["teamid"],
                "team_abbreviation_home": home.get("teamtricode", ""),
                "team_wins_losses_home": f"{home.get('wins', 0)}-{home.get('losses', 0)}",
                "pts_home": home.get("points", 0),
                "team_id_away": away["teamid"],
                "team_abbreviation_away": away.get("teamtricode", ""),
                "team_wins_losses_away": f"{away.get('wins', 0)}-{away.get('losses', 0)}",
                "pts_away": away.get("points", 0),
            }
            for idx_q, q in enumerate(["qtr1", "qtr2", "qtr3", "qtr4", "ot1", "ot2", "ot3", "ot4", "ot5", "ot6", "ot7", "ot8", "ot9", "ot10"], 1):
                fila_line[f"pts_{q}_home"] = home.get(f"period{idx_q}score", 0)
                fila_line[f"pts_{q}_away"] = away.get(f"period{idx_q}score", 0)
            lista_linescore.append(fila_line)

        errores_seguidos = 0
        if i % 25 == 0:
            guardar_lote()
            print(f"   Progreso guardado: {i}/{len(pendientes)} partidos...")
        time.sleep(1.0)

    except Exception as e:
        errores_seguidos += 1
        print(f"   Aviso en partido {gid} ({errores_seguidos} seguidos): {e}")
        if errores_seguidos >= 5:
            guardar_lote()
            print("   Pausando 45 segundos para enfriar conexión...")
            time.sleep(45)
            errores_seguidos = 0
        else:
            time.sleep(3)

guardar_lote()
print("¡Extracción de detalle de partidos completada!")