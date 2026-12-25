"""Chargement, nettoyage et feature engineering sans fuite de données.

Principe anti-fuite : toute variable décrivant un match est calculée uniquement
à partir des matchs ANTÉRIEURS de l'équipe (décalage .shift(1) avant toute
moyenne mobile). Les statistiques du match lui-même ne sont jamais utilisées
comme variables explicatives.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Statistiques de match conservées pour construire les moyennes mobiles
ROLL_STATS = [
    "PTS", "OPP_PTS", "PLUS_MINUS", "FG_PCT", "FG3_PCT", "FT_PCT",
    "FGA", "FG3A", "FTA", "OREB", "DREB", "AST", "TOV", "STL", "BLK", "PF",
]


def load_raw(path: str) -> pd.DataFrame:
    """Lit le CSV brut NocturneBear (une ligne = une équipe dans un match)."""
    df = pd.read_csv(path, dtype={"GAME_ID": str})
    df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"])
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoyage : colonnes inutiles, doublons, variables dérivées simples."""
    out = df.copy()
    # Colonnes *_RANK : classements calculés par la source (redondants) ;
    # AVAILABLE_FLAG : codage incohérent (1, 1.0, 2, vide) et sans sens métier.
    drop = [c for c in out.columns if c.endswith("_RANK")] + ["AVAILABLE_FLAG"]
    out = out.drop(columns=drop)
    out = out.drop_duplicates()
    out = out.drop_duplicates(subset=["GAME_ID", "TEAM_ID"])
    # Variables dérivées
    out["WIN"] = (out["WL"] == "W").astype(int)
    out["HOME"] = out["MATCHUP"].str.contains(" vs. ", regex=False).astype(int)
    out["OVERTIME"] = (out["MIN"] > 48.5).astype(int)
    # Points encaissés = points marqués - écart (PLUS_MINUS = PTS - PTS adverses)
    out["OPP_PTS"] = out["PTS"] - out["PLUS_MINUS"]
    return out.sort_values(["GAME_DATE", "GAME_ID", "HOME"]).reset_index(drop=True)


def team_rolling_features(df: pd.DataFrame, window: int | None = 10,
                          min_periods: int = 5) -> pd.DataFrame:
    """Moyennes mobiles des matchs précédents, par équipe et par saison.

    window=None => moyenne cumulée depuis le début de saison (expanding).
    Le .shift(1) garantit que le match courant n'entre jamais dans le calcul.
    """
    df = df.sort_values(["TEAM_ID", "GAME_DATE"]).copy()
    g = df.groupby(["TEAM_ID", "SEASON_YEAR"], group_keys=False)
    feats = pd.DataFrame(index=df.index)
    for col in ROLL_STATS + ["WIN"]:
        past = g[col].shift(1)
        grp = past.groupby([df["TEAM_ID"], df["SEASON_YEAR"]])
        if window is None:
            roll = grp.expanding(min_periods=min_periods).mean()
        else:
            roll = grp.rolling(window, min_periods=min_periods).mean()
        feats[f"R_{col}"] = roll.reset_index(level=[0, 1], drop=True)
    # Forme sur toute la saison (bilan victoires avant le match)
    feats["SEASON_WIN_PCT"] = (
        g["WIN"].shift(1).groupby([df["TEAM_ID"], df["SEASON_YEAR"]])
        .expanding().mean().reset_index(level=[0, 1], drop=True)
    )
    feats["GAMES_PLAYED"] = g.cumcount()  # nb de matchs déjà joués
    rest = g["GAME_DATE"].diff().dt.days
    feats["REST_DAYS"] = rest.fillna(7).clip(upper=7)  # 1er match : repos long
    feats["BACK_TO_BACK"] = (rest == 1).astype(int)
    keep = df[["GAME_ID", "GAME_DATE", "SEASON_YEAR", "TEAM_ID",
               "TEAM_ABBREVIATION", "HOME", "WIN"]]
    return pd.concat([keep, feats], axis=1)


def compute_elo(df: pd.DataFrame, k: float = 20.0, home_adv: float = 100.0,
                carry: float = 0.75) -> pd.DataFrame:
    """Classement Elo AVANT chaque match (calcul séquentiel, passé uniquement).

    En début de saison, l'Elo est ramené vers 1500 (carry = part conservée).
    """
    home = df[df["HOME"] == 1].sort_values(["GAME_DATE", "GAME_ID"])
    away = df[df["HOME"] == 0].set_index("GAME_ID")
    elo: dict[int, float] = {}
    season_of: dict[int, str] = {}
    rows = []
    for r in home.itertuples(index=False):
        a = away.loc[r.GAME_ID]
        h_id, a_id, season = r.TEAM_ID, a["TEAM_ID"], r.SEASON_YEAR
        for t in (h_id, a_id):
            if t not in elo:
                elo[t] = 1500.0
            elif season_of[t] != season:  # changement de saison
                elo[t] = 1500.0 + carry * (elo[t] - 1500.0)
            season_of[t] = season
        eh, ea = elo[h_id], elo[a_id]
        rows.append((r.GAME_ID, eh, ea))
        p_home = 1.0 / (1.0 + 10 ** ((ea - (eh + home_adv)) / 400.0))
        delta = k * (r.WIN - p_home)  # mise à jour APRÈS enregistrement
        elo[h_id] = eh + delta
        elo[a_id] = ea - delta
    return pd.DataFrame(rows, columns=["GAME_ID", "HOME_ELO", "AWAY_ELO"])


def build_game_table(team_feats: pd.DataFrame, elo: pd.DataFrame | None = None,
                     dropna: bool = True) -> pd.DataFrame:
    """Une ligne par match, du point de vue de l'équipe à domicile.

    Cible : HOME_WIN (1 si l'équipe à domicile gagne).
    Variables : forme de l'équipe à domicile (HOME_*), de l'équipe à
    l'extérieur (AWAY_*) et leurs différences (DIFF_*).
    """
    base = ["GAME_ID", "GAME_DATE", "SEASON_YEAR"]
    fcols = [c for c in team_feats.columns
             if c.startswith("R_") or c in ("SEASON_WIN_PCT", "GAMES_PLAYED",
                                            "REST_DAYS", "BACK_TO_BACK")]
    h = team_feats[team_feats["HOME"] == 1][base + ["TEAM_ABBREVIATION", "WIN"] + fcols]
    a = team_feats[team_feats["HOME"] == 0][["GAME_ID", "TEAM_ABBREVIATION"] + fcols]
    h = h.rename(columns={c: f"HOME_{c}" for c in fcols} |
                 {"TEAM_ABBREVIATION": "HOME_TEAM", "WIN": "HOME_WIN"})
    a = a.rename(columns={c: f"AWAY_{c}" for c in fcols} |
                 {"TEAM_ABBREVIATION": "AWAY_TEAM"})
    games = h.merge(a, on="GAME_ID", how="inner")
    for c in fcols:
        games[f"DIFF_{c}"] = games[f"HOME_{c}"] - games[f"AWAY_{c}"]
    if elo is not None:
        games = games.merge(elo, on="GAME_ID", how="left")
        games["DIFF_ELO"] = games["HOME_ELO"] - games["AWAY_ELO"]
    if dropna:
        games = games.dropna().reset_index(drop=True)
    return games.sort_values(["GAME_DATE", "GAME_ID"]).reset_index(drop=True)


def temporal_split(games: pd.DataFrame, train_seasons, val_seasons, test_seasons):
    """Découpage chronologique par saison (aucun mélange aléatoire)."""
    tr = games[games["SEASON_YEAR"].isin(train_seasons)]
    va = games[games["SEASON_YEAR"].isin(val_seasons)]
    te = games[games["SEASON_YEAR"].isin(test_seasons)]
    return tr, va, te
