"""Génère le notebook autonome notebooks/basketball_data_mining.ipynb (cellules markdown + code).

Usage : python src/make_notebook.py [chemin_de_sortie.ipynb]
        (sans argument : écrit notebooks/basketball_data_mining.ipynb)
Le notebook est ensuite exécuté avec :
    jupyter nbconvert --to notebook --execute --inplace notebooks/basketball_data_mining.ipynb

Le notebook produit est autonome : il télécharge le CSV et src/features.py depuis GitHub
(commit figé 49e9d2c, empreintes SHA-256 vérifiées) et écrit ses résultats dans
./basketball_data_mining/ à côté du notebook (ou /kaggle/working/basketball_data_mining/ sur Kaggle).
"""
import sys
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
INTERP_FILE = ROOT / "src" / "interpretations.py"

cells = []


def md(text: str):
    cells.append(nbf.v4.new_markdown_cell(text.strip("\n")))


def code(text: str):
    cells.append(nbf.v4.new_code_cell(text.strip("\n")))


# Interprétations rédigées après lecture des résultats réels (voir interpretations.py)
I = {}
if INTERP_FILE.exists():
    ns = {}
    exec(INTERP_FILE.read_text(encoding="utf-8"), ns)
    I = ns["INTERP"]


def interp(key: str):
    if key in I:
        md("> **Interprétation.** " + I[key].strip())


# ---------------------------------------------------------------------------
md("""
# Data Mining – Sport et performance : Basketball (NBA)

## Peut-on prédire la victoire ou la défaite d'une équipe NBA à partir de ses performances lors des matchs précédents ?

**Type de problème :** apprentissage supervisé – classification binaire (cible : victoire / défaite).

**Objectifs de l'étude**
1. Identifier les facteurs statistiques liés à la victoire.
2. Analyser les performances des équipes (2010-11 → 2023-24).
3. Construire des modèles prédictifs **sans fuite de données** (uniquement les matchs antérieurs).
4. Comparer plusieurs algorithmes du cours : Arbre de décision, Random Forest, K-NN (+ Régression logistique comme référence).
5. Identifier le meilleur modèle et l'améliorer par itérations.

**Démarche** – le notebook suit le *processus Data Mining* du cours :
1. Définition du problème → 2. Collecte et prétraitement → 3. Choix du modèle → 4. Évaluation → 5. Formalisation (rapport + présentation).
""")

md("""
> ### Mode d'emploi (Kaggle)
> 1. Sur Kaggle : **Create → New Notebook**, puis **File → Import Notebook** et choisir ce fichier.
> 2. Dans le panneau **Settings** : **Internet → On**. Aucun GPU n'est nécessaire (**Accelerator : None**).
> 3. Cliquer sur **Run All**. L'exécution complète prend environ 5 à 10 minutes sur un processeur Kaggle.
>
> Aucun fichier n'est à ajouter. Le notebook télécharge lui-même le jeu de données et le module `features.py` depuis le dépôt GitHub public du projet,
> à un commit figé, et vérifie leur intégrité (SHA-256). Tous les résultats (figures, métriques, données préparées) sont écrits dans
> `/kaggle/working/basketball_data_mining/` et sont visibles dans l'onglet **Output**.
>
> Le notebook fonctionne aussi hors de Kaggle (Jupyter local avec accès Internet) : les fichiers sont alors placés dans `./basketball_data_mining/`.
""")

md("""
## 0. Configuration de l'environnement

Cette section prépare l'exécution en trois étapes :
1. **Dépendances** : vérification des bibliothèques nécessaires. Seules celles qui sont absentes ou plus anciennes que les versions testées sont installées. Les autres ne sont pas modifiées, pour ne pas perturber l'environnement Kaggle.
2. **Ressources** : téléchargement du jeu de données original et du module `features.py` depuis le dépôt GitHub [soukainahabet/Basketball-DataMining](https://github.com/soukainahabet/Basketball-DataMining), au commit figé `49e9d2c`. Chaque fichier est contrôlé (taille et empreinte SHA-256).
3. **Configuration** : imports, chemins de travail, graine aléatoire et style des graphiques.
""")
md("### 0.1 Vérification des dépendances")
code(r"""
# 0.1 Dépendances : installer uniquement ce qui manque ou est trop ancien
import sys, subprocess, importlib.metadata as _md

# paquet pip -> (nom d'import, version minimale testée)
REQUIS = {
    "numpy":        ("numpy",      (1, 26)),
    "pandas":       ("pandas",     (2, 2)),
    "scikit-learn": ("sklearn",    (1, 5)),
    "matplotlib":   ("matplotlib", (3, 8)),
    "seaborn":      ("seaborn",    (0, 12)),
}

def _version(v):
    out = []
    for part in v.split(".")[:2]:
        num = "".join(ch for ch in part if ch.isdigit())
        out.append(int(num) if num else 0)
    return tuple(out)

a_installer = []
for paquet, (module, minimum) in REQUIS.items():
    try:
        v = _md.version(paquet)
        ok = _version(v) >= minimum
        print(f"{paquet:13s} {v:10s} {'OK' if ok else 'trop ancien (minimum ' + '.'.join(map(str, minimum)) + ')'}")
    except _md.PackageNotFoundError:
        ok = False
        print(f"{paquet:13s} {'absent':10s} à installer")
    if not ok:
        a_installer.append(f"{paquet}>={'.'.join(map(str, minimum))}")

if a_installer:
    print("Installation :", a_installer)
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", *a_installer])
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            "Échec de l'installation des dépendances. Sur Kaggle, vérifiez que Internet est activé "
            "(Settings → Internet → On), puis relancez le notebook.") from e
    print("Installation terminée. Si numpy ou pandas ont été mis à jour, redémarrez le noyau "
          "(Run → Restart & clear cell outputs) puis relancez Run All.")
else:
    print("Toutes les dépendances sont présentes : aucune installation nécessaire.")
""")

md("""
### 0.2 Téléchargement des ressources du projet

Les fichiers sont téléchargés depuis GitHub à un **commit figé** (et non depuis une branche qui pourrait évoluer). Ainsi, le notebook utilise toujours exactement les mêmes données et le même code. Une empreinte SHA-256 différente de celle attendue arrête l'exécution.
""")
code(r"""
# 0.2 Téléchargement et vérification des ressources
import os, hashlib, shutil, time, urllib.request, urllib.error
from pathlib import Path

GITHUB_REPO   = "soukainahabet/Basketball-DataMining"
GITHUB_COMMIT = "49e9d2cb4e7521b07c062f29bb85e35585183682"   # commit publié du projet (vérifié)
RAW_URL = f"https://raw.githubusercontent.com/{GITHUB_REPO}/{GITHUB_COMMIT}/"

# chemin dans le dépôt -> (SHA-256 attendu, taille attendue en octets)
RESSOURCES = {
    "data/raw/regular_season_totals_2010_2024.csv":
        ("b63367be8c58155f978c841bb966f5b19e334cec833a37ddae2915a29cd352d9", 9_130_719),
    "src/features.py":
        ("3c01bf40d72815adf791ce4ef40d04ad8a74c02349c8ad015cc2ef1ff4b781e9", 6_514),
}

KAGGLE = "KAGGLE_KERNEL_RUN_TYPE" in os.environ or Path("/kaggle/working").is_dir()
BASE = Path("/kaggle/working/basketball_data_mining") if KAGGLE else Path.cwd() / "basketball_data_mining"
BASE_AFFICHE = str(BASE) if KAGGLE else "./basketball_data_mining"

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()

def fichier_valide(path, empreinte, taille):
    return path.is_file() and path.stat().st_size == taille and sha256(path) == empreinte

def internet_disponible(timeout=10):
    try:
        urllib.request.urlopen(urllib.request.Request(RAW_URL + "src/features.py", method="HEAD"), timeout=timeout)
        return True
    except Exception:
        return False

def telecharger(rel, empreinte, taille, essais=3):
    dest = BASE / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    if fichier_valide(dest, empreinte, taille):
        return "déjà présent"
    tmp = dest.with_name(dest.name + ".part")
    derniere_erreur = None
    for essai in range(1, essais + 1):
        try:
            with urllib.request.urlopen(RAW_URL + rel, timeout=60) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f)
            if tmp.stat().st_size == 0:
                raise IOError("fichier téléchargé vide")
            if tmp.stat().st_size != taille or sha256(tmp) != empreinte:
                raise IOError(f"taille ou empreinte SHA-256 inattendue ({tmp.stat().st_size} octets)")
            tmp.replace(dest)
            return "téléchargé"
        except urllib.error.HTTPError as e:
            derniere_erreur = f"HTTP {e.code} pour {RAW_URL + rel}"
            if e.code == 404:
                break
        except Exception as e:
            derniere_erreur = str(e)
        time.sleep(2 * essai)
    if tmp.exists():
        tmp.unlink()
    raise RuntimeError(f"Échec du téléchargement de {rel} : {derniere_erreur}")

print("Environnement :", "Kaggle" if KAGGLE else "hors Kaggle")
print("Dossier de travail :", BASE_AFFICHE)

manquants = [r for r, (e, t) in RESSOURCES.items() if not fichier_valide(BASE / r, e, t)]
if manquants and not internet_disponible():
    raise RuntimeError(
        "Pas d'accès Internet : impossible de télécharger les données du projet.\n"
        "Sur Kaggle : panneau Settings → Internet → On, puis Run All.\n"
        f"(source : https://github.com/{GITHUB_REPO}, commit {GITHUB_COMMIT[:7]})")

for rel, (empreinte, taille) in RESSOURCES.items():
    etat = telecharger(rel, empreinte, taille)
    print(f"  ✔ {rel:46s} {taille:>10,d} octets  SHA-256 vérifié ({etat})".replace(",", " "))
""")

md("### 0.3 Imports et configuration")
code("""
# 0.3 Imports et configuration
import sys, inspect, json, warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, MinMaxScaler, FunctionTransformer
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier, plot_tree
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, confusion_matrix, ConfusionMatrixDisplay)

from sklearn.exceptions import ConvergenceWarning
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=ConvergenceWarning)  # rég. logistique sans normalisation (voir 3.7)
# Ressources téléchargées en 0.2 : module features.py et CSV original
ROOT = BASE
sys.path.insert(0, str(ROOT / "src"))
import features as F
RAW = ROOT / "data" / "raw" / "regular_season_totals_2010_2024.csv"

PROC = ROOT / "data" / "processed"
FIG = ROOT / "results" / "figures"
MET = ROOT / "results" / "metrics"
for d in (PROC, FIG, MET):
    d.mkdir(parents=True, exist_ok=True)

SEED = 42
np.random.seed(SEED)
sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "savefig.bbox": "tight"})

def save(fig, name):
    fig.savefig(FIG / f"{name}.png")
    plt.show()

print("Environnement :", "Kaggle" if KAGGLE else "hors Kaggle", "| résultats écrits dans", BASE_AFFICHE)
print("Python", sys.version.split()[0], "| pandas", pd.__version__,
      "| scikit-learn", __import__("sklearn").__version__)
""")

# ---------------------------------------------------------------------------
md("""
## 1. Le jeu de données

**Source :** [NocturneBear/NBA-Data-2010-2024](https://github.com/NocturneBear/NBA-Data-2010-2024) (GitHub, licence MIT, données issues de NBA.com).
Fichier utilisé : `regular_season_totals_2010_2024.csv` – **une ligne = les statistiques d'une équipe dans un match** de saison régulière.

Nous n'utilisons que la saison régulière : les playoffs ont une dynamique différente (séries contre le même adversaire) et un volume trop faible.
""")
code("""
raw = F.load_raw(RAW)
print("Dimensions :", raw.shape)
raw.head(3)
""")

md("## 2. Exploration des données")
md("### 2.1 Dimensions et types de variables")
code("""
n_rank = sum(c.endswith("_RANK") for c in raw.columns)
types = pd.DataFrame({"type": raw.dtypes.astype(str), "nb_valeurs_uniques": raw.nunique()})
print(f"{raw.shape[0]} lignes x {raw.shape[1]} colonnes, dont {n_rank} colonnes *_RANK")
print(types["type"].value_counts().to_string())
types[~types.index.str.endswith("_RANK")]
""")
md("""
**Typologie (cours : types de données)**
- *Qualitatives nominales* : `TEAM_NAME`, `TEAM_ABBREVIATION`, `MATCHUP`, `WL` (cible), identifiants (`GAME_ID`, `TEAM_ID`).
- *Qualitative ordinale / temporelle* : `SEASON_YEAR`, `GAME_DATE`.
- *Quantitatives* : statistiques de match (points, tirs, rebonds, passes, pertes de balle…) et pourcentages (ratios).
- Les colonnes `*_RANK` sont des **classements calculés par la source** : redondants avec les statistiques brutes.
""")
code("""
key = ["PTS","FGM","FGA","FG_PCT","FG3M","FG3A","FG3_PCT","FTM","FTA","FT_PCT",
       "OREB","DREB","REB","AST","TOV","STL","BLK","PF","PLUS_MINUS","MIN"]
raw[key].describe().T.round(3)
""")
interp("describe")

md("### 2.2 Valeurs manquantes")
code("""
na = raw.isna().sum()
na = na[na > 0].to_frame("nb_manquants")
na["pourcentage"] = (na["nb_manquants"] / len(raw) * 100).round(2)
print(na)
print("\\nModalités de AVAILABLE_FLAG :", raw["AVAILABLE_FLAG"].value_counts(dropna=False).to_dict())
""")
interp("missing")

md("### 2.3 Doublons et cohérence")
code("""
print("Lignes entièrement dupliquées :", raw.duplicated().sum())
print("Doublons (GAME_ID, TEAM_ID)   :", raw.duplicated(["GAME_ID","TEAM_ID"]).sum())
per_game = raw.groupby("GAME_ID").size()
print("Lignes par match :", per_game.value_counts().to_dict())
wl = raw.groupby("GAME_ID")["WL"].apply(lambda s: "".join(sorted(s)))
print("Combinaisons W/L par match :", wl.value_counts().to_dict())
pm = raw.groupby("GAME_ID")["PLUS_MINUS"].sum()
print("Somme des PLUS_MINUS par match = 0 :", (pm.abs() < 1e-9).mean().round(4))
abbr = raw.groupby("TEAM_ID")["TEAM_ABBREVIATION"].unique()
print("Équipes (TEAM_ID) :", raw["TEAM_ID"].nunique(), "| sigles :", raw["TEAM_ABBREVIATION"].nunique())
print(abbr[abbr.apply(len) > 1])
""")
interp("duplicates")

code("""
games_per_season = raw.groupby("SEASON_YEAR")["GAME_ID"].nunique()
fig, ax = plt.subplots(figsize=(10, 3.8))
games_per_season.plot.bar(ax=ax, color="#4C72B0")
ax.axhline(1230, ls="--", c="grey", lw=1); ax.text(0, 1245, "saison complète = 1230 matchs", fontsize=8)
ax.set_title("Nombre de matchs par saison"); ax.set_xlabel(""); ax.set_ylabel("matchs")
save(fig, "01_matchs_par_saison")
games_per_season.to_frame("matchs").T
""")
interp("season_counts")

md("### 2.4 Distributions des principales statistiques")
code("""
cols = ["PTS", "FG_PCT", "FG3A", "AST", "TOV", "PLUS_MINUS"]
fig, axes = plt.subplots(2, 3, figsize=(12, 6))
for ax, c in zip(axes.ravel(), cols):
    sns.histplot(raw[c], bins=40, kde=True, ax=ax, color="#4C72B0")
    ax.set_title(c); ax.set_xlabel("")
fig.suptitle("Distribution des statistiques d'une équipe dans un match", y=1.02)
fig.tight_layout(); save(fig, "02_distributions")
raw[cols].agg(["mean","std","skew"]).T.round(3)
""")
interp("distributions")

code("""
season_avg = raw.groupby("SEASON_YEAR")[["PTS","FG3A","FG3_PCT","FGA"]].mean()
fig, ax1 = plt.subplots(figsize=(10, 4))
ax1.plot(season_avg.index, season_avg["FG3A"], marker="o", label="Tirs à 3 pts tentés (FG3A)")
ax1.plot(season_avg.index, season_avg["PTS"], marker="s", label="Points marqués (PTS)")
ax1.set_ylabel("moyenne par équipe et par match"); ax1.tick_params(axis="x", rotation=45)
ax1.legend(); ax1.set_title("Évolution du jeu NBA : la révolution du tir à 3 points")
save(fig, "03_evolution_saisons")
season_avg.round(2).T
""")
interp("evolution")

code("""
home_rate = raw[raw["MATCHUP"].str.contains(" vs. ")].groupby("SEASON_YEAR")["WL"].apply(lambda s: (s=="W").mean())
fig, ax = plt.subplots(figsize=(10, 3.8))
home_rate.plot.bar(ax=ax, color="#55A868")
ax.axhline(0.5, ls="--", c="grey", lw=1)
ax.set_ylim(0.4, 0.65); ax.set_ylabel("% victoires à domicile"); ax.set_xlabel("")
ax.set_title("Avantage du terrain : taux de victoire de l'équipe à domicile")
save(fig, "04_avantage_domicile")
print("Taux de victoire à domicile – moyenne des saisons :", round(home_rate.mean(), 4),
      "| sur l'ensemble des matchs :", round((raw[raw["MATCHUP"].str.contains(" vs. ")]["WL"] == "W").mean(), 4))
home_rate.round(3).to_frame("taux").T
""")
interp("home")

md("### 2.5 Valeurs aberrantes (méthode IQR)")
code("""
def iqr_outliers(s, k=1.5):
    q1, q3 = s.quantile([.25, .75]); iqr = q3 - q1
    return ((s < q1 - k*iqr) | (s > q3 + k*iqr)).sum()

out_cols = ["PTS","FG_PCT","FG3A","FG3_PCT","FT_PCT","OREB","DREB","AST","TOV","STL","BLK","PF","PLUS_MINUS","MIN"]
outl = pd.DataFrame({"nb_aberrants_IQR": [iqr_outliers(raw[c]) for c in out_cols]}, index=out_cols)
outl["pourcentage"] = (outl["nb_aberrants_IQR"] / len(raw) * 100).round(2)
fig, ax = plt.subplots(figsize=(12, 4))
z = (raw[out_cols] - raw[out_cols].mean()) / raw[out_cols].std()
sns.boxplot(data=z, ax=ax, fliersize=1.5, color="#8172B2")
ax.set_title("Boîtes à moustaches (variables centrées-réduites)"); ax.set_ylabel("z-score")
ax.tick_params(axis="x", rotation=45)
save(fig, "05_boxplots_aberrants")
print("Répartition des minutes jouées :", raw["MIN"].round(0).value_counts().sort_index().to_dict())
print("Score maximal :", raw["PTS"].max(), "| minimal :", raw["PTS"].min())
outl
""")
interp("outliers")

md("### 2.6 Corrélations entre statistiques")
code("""
corr_cols = ["PTS","FGM","FGA","FG_PCT","FG3M","FG3A","FG3_PCT","FTM","FTA","FT_PCT",
             "OREB","DREB","REB","AST","TOV","STL","BLK","PF","PLUS_MINUS"]
C = raw[corr_cols].corr()
fig, ax = plt.subplots(figsize=(11, 9))
sns.heatmap(C, cmap="RdBu_r", center=0, vmin=-1, vmax=1, annot=True, fmt=".2f",
            annot_kws={"size": 6.5}, ax=ax, cbar_kws={"shrink": .7})
ax.set_title("Matrice de corrélation (Pearson) des statistiques de match")
save(fig, "06_correlations")
pairs = C.where(np.triu(np.ones(C.shape, bool), 1)).stack().sort_values(key=abs, ascending=False)
pairs.head(8).round(3).to_frame("r")
""")
interp("corr")

md("""
### 2.7 Facteurs liés à la victoire (analyse descriptive)

On mesure le lien entre les statistiques **du match lui-même** et la victoire.
⚠️ Ces statistiques ne sont connues **qu'après** le match : elles servent à *expliquer* (modèle descriptif) mais **ne peuvent pas** servir à *prédire* (ce serait une fuite de données – voir section 6).
""")
code("""
raw["WIN"] = (raw["WL"] == "W").astype(int)
fac = ["FG_PCT","FG3_PCT","FT_PCT","FG3M","OREB","DREB","AST","TOV","STL","BLK","PF","FGA","FTA"]
cw = raw[fac + ["WIN"]].corr()["WIN"].drop("WIN").sort_values()
fig, ax = plt.subplots(figsize=(8, 5))
cw.plot.barh(ax=ax, color=["#C44E52" if v < 0 else "#4C72B0" for v in cw])
ax.set_title("Corrélation de chaque statistique du match avec la victoire"); ax.set_xlabel("r (point-bisérial)")
save(fig, "07_correlation_victoire")
cw.round(3).to_frame("r_avec_victoire").T
""")
code("""
# seaborn >= 0.13 : palette associée à hue ; seaborn 0.12 : palette associée à x (même rendu)
_sns_v = tuple(int("".join(ch for ch in p if ch.isdigit()) or 0) for p in sns.__version__.split(".")[:2])
_kw = dict(hue="WL", legend=False) if _sns_v >= (0, 13) else {}
fig, axes = plt.subplots(1, 4, figsize=(13, 3.8))
for ax, c in zip(axes, ["FG_PCT", "DREB", "AST", "TOV"]):
    sns.boxplot(data=raw, x="WL", y=c, order=["L","W"], ax=ax, palette={"L":"#C44E52","W":"#4C72B0"}, **_kw)
    ax.set_title(c); ax.set_xlabel("")
fig.suptitle("Comparaison victoires (W) / défaites (L)", y=1.03); fig.tight_layout()
save(fig, "08_boxplots_victoire")
raw.groupby("WL")[["FG_PCT","FG3_PCT","DREB","AST","TOV","STL"]].mean().round(3)
""")
interp("factors")

# ---------------------------------------------------------------------------
md("""
## 3. Prétraitement

| Étape | Décision | Justification |
|---|---|---|
| Nettoyage | suppression des 26 colonnes `*_RANK` et de `AVAILABLE_FLAG` | redondance / codage incohérent, aucune information utile |
| Doublons | contrôle complet + clé (`GAME_ID`, `TEAM_ID`) | garantir une ligne par équipe et par match |
| Valeurs manquantes | aucune imputation sur les statistiques (aucune absente) ; les moyennes mobiles des 5 premiers matchs de chaque saison sont **supprimées** | imputer une « forme » inexistante créerait du bruit |
| Valeurs aberrantes | **conservées** | ce sont des matchs réels (prolongations, gros écarts) et non des erreurs de saisie |
| Encodage | `WL` → 0/1 ; domicile/extérieur extrait de `MATCHUP` (`vs.` / `@`) ; équipes identifiées par `TEAM_ID` | `NJN→BKN`, `NOH→NOP` : même franchise |
| Feature engineering | moyennes mobiles des matchs **précédents**, bilan de la saison, repos, Elo | variables connues **avant** le coup d'envoi |
| Normalisation | comparée : aucune / min-max / z-score | indispensable pour K-NN (distance euclidienne) |
| Découpage | **chronologique par saison** | pas de fuite du futur vers le passé |
""")
md("### 3.1 Nettoyage")
code("""
df = F.clean(raw.drop(columns=["WIN"]))
print("Avant :", raw.drop(columns=["WIN"]).shape, "→ après nettoyage :", df.shape)
print("Valeurs manquantes restantes :", int(df.isna().sum().sum()))
print("Matchs en prolongation :", int(df.groupby("GAME_ID")["OVERTIME"].max().sum()))
df.to_csv(PROC / "team_games_clean.csv", index=False)
df[["GAME_ID","GAME_DATE","TEAM_ABBREVIATION","MATCHUP","HOME","WL","WIN","PTS","OPP_PTS","PLUS_MINUS"]].head()
""")

md("""
### 3.2 Feature engineering sans fuite de données

Pour chaque équipe et chaque saison, les matchs sont triés par date. Pour le match *n*, la variable `R_X` est la **moyenne de la statistique X sur les matchs n-w … n-1** (`shift(1)` puis moyenne mobile).
Le match courant n'est donc **jamais** utilisé. Variables créées :
- `R_*` : moyennes mobiles (points marqués/encaissés, écart, % de réussite, rebonds, passes, pertes de balle…) et taux de victoire récent `R_WIN` ;
- `SEASON_WIN_PCT` : bilan depuis le début de la saison ; `GAMES_PLAYED` ;
- `REST_DAYS`, `BACK_TO_BACK` : jours de repos depuis le match précédent (connus à l'avance) ;
- `ELO` : classement Elo calculé **séquentiellement** (mise à jour après chaque match, valeur enregistrée *avant* le match).
""")
code("""
print(inspect.getsource(F.team_rolling_features))
""")
code("""
# Vérification automatique de l'absence de fuite : on recalcule à la main R_PTS pour une équipe
tf10 = F.team_rolling_features(df, window=10, min_periods=5)
team = df[(df.TEAM_ABBREVIATION == "BOS") & (df.SEASON_YEAR == "2023-24")].sort_values("GAME_DATE")
feat = tf10.loc[team.index, "R_PTS"]
manual = team["PTS"].shift(1).rolling(10, min_periods=5).mean()
assert np.allclose(feat.dropna(), manual.dropna()), "incohérence"
check = pd.DataFrame({"date": team.GAME_DATE.dt.date, "PTS_du_match": team.PTS,
                      "R_PTS (10 matchs précédents)": feat.round(1)}).iloc[3:9]
print("✔ R_PTS n'utilise que les matchs précédents (le match courant est exclu)")
check
""")

md("### 3.3 Classement Elo (calculé uniquement avec le passé)")
code("""
elo = F.compute_elo(df)
print(inspect.getsource(F.compute_elo).split('\"\"\"')[1])
elo.describe().round(1)
""")

md("""
### 3.4 Construction de la table d'apprentissage (une ligne par match)
Chaque match est vu **du point de vue de l'équipe à domicile** (évite de dupliquer chaque match, dont les deux lignes sont parfaitement symétriques).
Cible : `HOME_WIN` = 1 si l'équipe à domicile gagne.
""")
code("""
games10 = F.build_game_table(tf10, elo)
n_total = df["GAME_ID"].nunique()
print(f"Matchs disponibles : {n_total} → matchs conservés : {len(games10)} "
      f"({n_total-len(games10)} supprimés : moins de 5 matchs d'historique dans la saison)")
games10.to_csv(PROC / "games_features_w10.csv", index=False)
print("Variables candidates :", sum(c.startswith(("HOME_", "AWAY_", "DIFF_")) and c not in ("HOME_TEAM", "AWAY_TEAM", "HOME_WIN") for c in games10.columns))
games10[["GAME_DATE","HOME_TEAM","AWAY_TEAM","HOME_R_PLUS_MINUS","AWAY_R_PLUS_MINUS","DIFF_ELO","HOME_REST_DAYS","HOME_WIN"]].head()
""")

md("""
### 3.5 Découpage temporel
- **Entraînement** : 2010-11 → 2020-21 (11 saisons)
- **Validation** : 2021-22
- **Test** : 2022-23 et 2023-24 (évaluation finale, **jamais** utilisé pour les choix)

**Choix des prétraitements et des hyperparamètres : validation temporelle glissante** (*rolling origin*).
Pour chaque saison *s* ∈ {2018-19, 2019-20, 2020-21, 2021-22}, on entraîne sur **toutes les saisons antérieures** à *s* et on mesure l'accuracy sur *s* ; le score retenu est la moyenne des 4 saisons.
Le modèle n'est donc jamais évalué sur un match antérieur à ceux qu'il a appris (pas de fuite du futur vers le passé), et le choix est plus robuste qu'avec une seule saison de validation (≈ 1150 matchs seulement).

Les modèles finaux sont ré-entraînés sur 2010-11 → 2021-22, puis évalués une seule fois sur le test.
""")
code("""
SEASONS = sorted(df.SEASON_YEAR.unique())
TRAIN = SEASONS[:11]; VAL = ["2021-22"]; TEST = ["2022-23", "2023-24"]
assert max(TRAIN) < min(VAL) < min(TEST)
tr, va, te = F.temporal_split(games10, TRAIN, VAL, TEST)
split_info = pd.DataFrame({
    "saisons": [f"{TRAIN[0]} → {TRAIN[-1]}", VAL[0], " / ".join(TEST)],
    "nb_matchs": [len(tr), len(va), len(te)],
    "% victoires domicile": [tr.HOME_WIN.mean(), va.HOME_WIN.mean(), te.HOME_WIN.mean()]},
    index=["Entraînement", "Validation", "Test"]).round(3)
split_info
""")
interp("split")

md("### 3.6 Fonctions d'évaluation")
code("""
def evaluate(model, Xtr, ytr, Xte, yte, name):
    model.fit(Xtr, ytr)
    pred = model.predict(Xte)
    proba = model.predict_proba(Xte)[:, 1] if hasattr(model, "predict_proba") else None
    return {"modele": name,
            "accuracy": accuracy_score(yte, pred),
            "taux_erreur": 1 - accuracy_score(yte, pred),
            "precision": precision_score(yte, pred, zero_division=0),
            "recall": recall_score(yte, pred, zero_division=0),
            "f1": f1_score(yte, pred, zero_division=0),
            "roc_auc": roc_auc_score(yte, proba) if proba is not None else np.nan}, pred

def cols_of(games, kind):
    \"\"\"Jeux de variables : 'raw' = formes HOME_/AWAY_ séparées ; 'diff' = différences.\"\"\"
    if kind == "raw":
        return [c for c in games.columns if c.startswith(("HOME_R_", "AWAY_R_"))]
    if kind == "diff":
        return [c for c in games.columns if c.startswith("DIFF_")]
    raise ValueError(kind)

Y = "HOME_WIN"
CV_FOLDS = ["2018-19", "2019-20", "2020-21", "2021-22"]

def cv_accuracy(est, games, cols):
    \"\"\"Validation temporelle glissante : entraînement sur les saisons < s, validation sur s.\"\"\"
    scores = []
    for s in CV_FOLDS:
        trn, vl = games[games.SEASON_YEAR < s], games[games.SEASON_YEAR == s]
        est.fit(trn[cols], trn[Y])
        scores.append(accuracy_score(vl[Y], est.predict(vl[cols])))
    return float(np.mean(scores))

for s in CV_FOLDS:
    n_tr = (games10.SEASON_YEAR < s).sum(); n_va = (games10.SEASON_YEAR == s).sum()
    print(f"Pli {s} : entraînement {n_tr} matchs (2010-11 → saison précédente) | validation {n_va} matchs")
""")

md("""
### 3.7 Comparaison des méthodes de normalisation (K-NN k = 25 et régression logistique, validation glissante)
Le K-NN repose sur la distance euclidienne : une variable à grande échelle (points ≈ 110) écrase une variable en pourcentage (≈ 0,45). On compare *aucune normalisation*, *min-max* et *z-score* (cours : normalisation).
""")
code("""
Xc = cols_of(games10, "raw")
scalers = {"Aucune": FunctionTransformer(), "Min-Max": MinMaxScaler(), "Z-score": StandardScaler()}
rows = []
for sname, sc in scalers.items():
    for mname, est in [("K-NN (k=25)", KNeighborsClassifier(25)),
                       ("Rég. logistique", LogisticRegression(max_iter=2000))]:
        acc = cv_accuracy(Pipeline([("sc", sc), ("m", est)]), games10, Xc)
        rows.append({"modele": mname, "normalisation": sname, "accuracy": acc})
scal = pd.DataFrame(rows)
scal.to_csv(MET / "comparaison_normalisation.csv", index=False)
piv = scal.pivot(index="normalisation", columns="modele", values="accuracy").loc[list(scalers)]
fig, ax = plt.subplots(figsize=(7, 3.6))
piv.plot.bar(ax=ax, rot=0); ax.set_ylim(0.5, 0.7); ax.set_ylabel("accuracy (validation glissante)")
ax.set_title("Effet de la normalisation"); ax.legend(loc="lower right")
for p in ax.patches: ax.annotate(f"{p.get_height():.3f}", (p.get_x()+p.get_width()/2, p.get_height()+.003), ha="center", fontsize=8)
save(fig, "09_normalisation")
piv.round(4)
""")
interp("scaling")

md("### 3.8 Comparaison des fenêtres de moyenne mobile (validation glissante)")
code("""
windows = {"5 matchs": 5, "10 matchs": 10, "20 matchs": 20, "Saison entière": None}
gw, rows = {}, []
for wname, w in windows.items():
    tf = F.team_rolling_features(df, window=w, min_periods=5)
    g = F.build_game_table(tf, elo)
    gw[wname] = g
    xc = cols_of(g, "raw")
    for mname, est in [("Rég. logistique", Pipeline([("sc", StandardScaler()), ("m", LogisticRegression(max_iter=2000))])),
                       ("Random Forest", RandomForestClassifier(300, min_samples_leaf=20, n_jobs=-1, random_state=SEED))]:
        rows.append({"modele": mname, "fenetre": wname, "accuracy": cv_accuracy(est, g, xc)})
win = pd.DataFrame(rows)
win.to_csv(MET / "comparaison_fenetres.csv", index=False)
pw = win.pivot(index="fenetre", columns="modele", values="accuracy").loc[list(windows)]
fig, ax = plt.subplots(figsize=(7, 3.6))
pw.plot(ax=ax, marker="o"); ax.set_ylabel("accuracy (validation glissante)"); ax.set_xlabel("")
ax.set_title("Taille de la fenêtre de moyenne mobile")
save(fig, "10_fenetres")
pw.round(4)
""")
interp("windows")

md("""
### 3.9 Sélection de variables : redondance des variables de différence

Les corrélations utilisées pour cette sélection sont calculées uniquement sur les saisons d'**entraînement et de validation** (2010-11 → 2021-22) : les saisons de test ne servent à aucun choix.
""")
code("""
BEST_W = pw.mean(axis=1).idxmax()  # meilleure fenêtre (moyenne des deux modèles en validation)
print("Fenêtre retenue :", BEST_W)
g = gw[BEST_W]
g_sel = g[g.SEASON_YEAR.isin(TRAIN + VAL)]   # sélection SANS les saisons de test
dcols = cols_of(g, "diff")
Cd = g_sel[dcols].corr()
fig, ax = plt.subplots(figsize=(10, 8.5))
sns.heatmap(Cd, cmap="RdBu_r", center=0, vmin=-1, vmax=1, ax=ax, cbar_kws={"shrink": .7},
            xticklabels=[c.replace("DIFF_","") for c in dcols], yticklabels=[c.replace("DIFF_","") for c in dcols])
ax.set_title(f"Corrélations entre variables DIFF_* (fenêtre : {BEST_W}, entraînement + validation)")
save(fig, "11_correlation_features")

# Suppression gloutonne des variables corrélées à |r| > 0.85 (on garde la plus liée à la cible)
target_corr = g_sel[dcols].corrwith(g_sel[Y]).abs().sort_values(ascending=False)
selected = []
for c in target_corr.index:
    if all(abs(Cd.loc[c, s]) <= 0.85 for s in selected):
        selected.append(c)
removed = [c for c in dcols if c not in selected]
print(f"{len(dcols)} variables DIFF → {len(selected)} conservées")
print("Supprimées (redondantes) :", removed)
pd.DataFrame({"|r| avec HOME_WIN": target_corr.round(3), "conservée": [c in selected for c in target_corr.index]})
""")
interp("selection")

# ---------------------------------------------------------------------------
md("""
## 4. Itération 1 – Modèles de base

**Configuration V1 (point de départ volontairement simple)**
- Variables : formes séparées `HOME_R_*` et `AWAY_R_*` (fenêtre de 10 matchs, 34 variables), sans Elo ni repos.
- Hyperparamètres **par défaut** de scikit-learn ; normalisation z-score pour K-NN et régression logistique.
- Référence naïve : prédire systématiquement « l'équipe à domicile gagne » (classe majoritaire).

Entraînement sur 2010-11 → 2021-22, test sur 2022-23 / 2023-24.
""")
code("""
trva10 = pd.concat([tr, va]); X1 = cols_of(games10, "raw")
models_v1 = {
    "Référence (domicile gagne)": DummyClassifier(strategy="most_frequent"),
    "Rég. logistique": Pipeline([("sc", StandardScaler()), ("m", LogisticRegression(max_iter=2000))]),
    "Arbre de décision": DecisionTreeClassifier(random_state=SEED),
    "Random Forest": RandomForestClassifier(random_state=SEED, n_jobs=-1),
    "K-NN": Pipeline([("sc", StandardScaler()), ("m", KNeighborsClassifier())]),
}
res_v1, pred_v1 = [], {}
for name, m in models_v1.items():
    r, p = evaluate(m, trva10[X1], trva10[Y], te[X1], te[Y], name)
    res_v1.append(r); pred_v1[name] = p
res_v1 = pd.DataFrame(res_v1).set_index("modele")
res_v1.to_csv(MET / "resultats_v1.csv")
print("Paramètres de l'arbre V1 : profondeur =", models_v1["Arbre de décision"].get_depth(),
      "| feuilles =", models_v1["Arbre de décision"].get_n_leaves())
res_v1.round(4)
""")
interp("v1")

# ---------------------------------------------------------------------------
md("""
## 5. Itération 2 – Améliorations

Améliorations apportées à partir des constats de l'itération 1 :
1. **Fenêtre** de moyenne mobile choisie sur la validation (section 3.8).
2. **Nouvelles variables** : différences domicile – extérieur (`DIFF_*`), Elo, jours de repos, enchaînement de deux matchs.
3. **Sélection de variables** : suppression des variables redondantes (section 3.9).
4. **Réglage des hyperparamètres** par validation temporelle glissante (aucun accès au test).
""")
code("""
X2 = selected
tr2, va2, te2 = F.temporal_split(g, TRAIN, VAL, TEST)
print("Variables V2 :", [c.replace("DIFF_", "") for c in X2])

# Comparaison des jeux de variables (validation glissante)
fs_rows = []
for fname, cols in [("V1 : HOME_/AWAY_ séparés", cols_of(g, "raw")),
                    ("DIFF_* complet", dcols), ("DIFF_* sélectionné", X2)]:
    for mname, est in [("Rég. logistique", Pipeline([("sc", StandardScaler()), ("m", LogisticRegression(max_iter=2000))])),
                       ("Random Forest", RandomForestClassifier(300, min_samples_leaf=20, n_jobs=-1, random_state=SEED))]:
        fs_rows.append({"jeu_de_variables": fname, "nb_variables": len(cols), "modele": mname,
                        "accuracy_validation": cv_accuracy(est, g, cols)})
fs = pd.DataFrame(fs_rows).pivot(index=["jeu_de_variables", "nb_variables"], columns="modele", values="accuracy_validation")
fs.to_csv(MET / "comparaison_jeux_variables.csv", index=False)
fs.round(4)
""")
interp("featuresets")

md("### 5.1 Arbre de décision : profondeur maximale")
code("""
depths = range(1, 16)
trva2_, trva2_y = pd.concat([tr2, va2])[X2], pd.concat([tr2, va2])[Y]
dt_curve = []
for d in depths:
    m = DecisionTreeClassifier(max_depth=d, min_samples_leaf=20, random_state=SEED)
    val = cv_accuracy(m, g, X2)
    m.fit(trva2_, trva2_y)
    dt_curve.append((d, accuracy_score(trva2_y, m.predict(trva2_)), val))
dt_curve = pd.DataFrame(dt_curve, columns=["max_depth", "train", "validation"])
best_depth = int(dt_curve.loc[dt_curve.validation.idxmax(), "max_depth"])
fig, ax = plt.subplots(figsize=(7, 3.6))
ax.plot(dt_curve.max_depth, dt_curve.train, marker="o", label="entraînement")
ax.plot(dt_curve.max_depth, dt_curve.validation, marker="s", label="validation glissante")
ax.axvline(best_depth, ls="--", c="grey"); ax.set_xlabel("max_depth"); ax.set_ylabel("accuracy")
ax.set_title("Arbre de décision : sur-apprentissage selon la profondeur"); ax.legend()
save(fig, "12_arbre_profondeur")
dt_curve.to_csv(MET / "courbe_arbre.csv", index=False)
print("Meilleure profondeur (validation glissante) :", best_depth)
dt_curve.set_index("max_depth").T.round(4)
""")
interp("dt_curve")

md("### 5.2 K-NN : choix de k, de la pondération et de la normalisation")
code("""
ks = [1, 11, 51, 101, 201, 301, 401, 601, 801]
knn_scalers = {"Aucune": FunctionTransformer(), "Min-Max": MinMaxScaler(), "Z-score": StandardScaler()}
knn_rows = []
for sname, sc in knn_scalers.items():
    for w in ["uniform", "distance"]:
        for k in ks:
            m = Pipeline([("sc", sc), ("m", KNeighborsClassifier(k, weights=w))])
            knn_rows.append((sname, w, k, cv_accuracy(m, g, X2)))
knn_curve = pd.DataFrame(knn_rows, columns=["normalisation", "weights", "k", "validation"])
knn_curve.to_csv(MET / "grille_knn.csv", index=False)
bk = knn_curve.loc[knn_curve.validation.idxmax()]
best_k, best_w, best_knn_scaler = int(bk.k), bk.weights, bk.normalisation
fig, ax = plt.subplots(figsize=(8, 3.8))
for (sname, w), d in knn_curve.groupby(["normalisation", "weights"]):
    ax.plot(d.k, d.validation, marker="o", ms=3, label=f"{sname} / {w}")
ax.set_xscale("log"); ax.set_xlabel("k (échelle log)"); ax.set_ylabel("accuracy (validation glissante)")
ax.set_title("K-NN : nombre de voisins, pondération et normalisation"); ax.legend(fontsize=7, ncol=2)
save(fig, "13_knn_k")
print(f"Meilleur K-NN : k = {best_k}, weights = {best_w}, normalisation = {best_knn_scaler} "
      f"(accuracy validation = {bk.validation:.4f})")
knn_curve.groupby("normalisation").validation.max().round(4).to_frame("meilleure accuracy validation")
""")
interp("knn_curve")

md("### 5.3 Random Forest et régression logistique : grille d'hyperparamètres")
code("""
rf_rows = []
for md_ in [4, 8, 12, None]:
    for leaf in [1, 10, 30]:
        m = RandomForestClassifier(300, max_depth=md_, min_samples_leaf=leaf, max_features="sqrt",
                                   n_jobs=-1, random_state=SEED)
        rf_rows.append((md_, leaf, cv_accuracy(m, g, X2)))
rf_grid = pd.DataFrame(rf_rows, columns=["max_depth", "min_samples_leaf", "validation"])
rf_grid.to_csv(MET / "grille_random_forest.csv", index=False)
br = rf_grid.loc[rf_grid.validation.idxmax()]
best_rf = {"max_depth": None if pd.isna(br.max_depth) else int(br.max_depth), "min_samples_leaf": int(br.min_samples_leaf)}

lr_rows = []
for Cv in [0.001, 0.01, 0.1, 1, 10]:
    m = Pipeline([("sc", StandardScaler()), ("m", LogisticRegression(C=Cv, max_iter=2000))])
    lr_rows.append((Cv, cv_accuracy(m, g, X2)))
lr_grid = pd.DataFrame(lr_rows, columns=["C", "validation"])
best_C = float(lr_grid.loc[lr_grid.validation.idxmax(), "C"])
print("Meilleure Random Forest :", best_rf, "| meilleure rég. logistique : C =", best_C)
print(lr_grid.set_index("C").T.round(4))
rf_grid.fillna({"max_depth": -1}).pivot(index="max_depth", columns="min_samples_leaf", values="validation").rename(index={-1: "None"}).round(4)
""")

md("### 5.4 Modèles V2 : entraînement final et test")
code("""
trva2 = pd.concat([tr2, va2])
models_v2 = {
    "Référence (domicile gagne)": DummyClassifier(strategy="most_frequent"),
    "Rég. logistique": Pipeline([("sc", StandardScaler()), ("m", LogisticRegression(C=best_C, max_iter=2000))]),
    "Arbre de décision": DecisionTreeClassifier(max_depth=best_depth, min_samples_leaf=20, random_state=SEED),
    "Random Forest": RandomForestClassifier(300, **best_rf, max_features="sqrt", n_jobs=-1, random_state=SEED),
    "K-NN": Pipeline([("sc", knn_scalers[best_knn_scaler]), ("m", KNeighborsClassifier(best_k, weights=best_w))]),
}
res_v2, pred_v2 = [], {}
for name, m in models_v2.items():
    r, p = evaluate(m, trva2[X2], trva2[Y], te2[X2], te2[Y], name)
    res_v2.append(r); pred_v2[name] = p
res_v2 = pd.DataFrame(res_v2).set_index("modele")
res_v2.to_csv(MET / "resultats_v2.csv")
res_v2.round(4)
""")
interp("v2")

# ---------------------------------------------------------------------------
md("## 6. Évaluation et comparaison")
md("### 6.1 Avant / après amélioration")
code("""
cmp = pd.DataFrame({"accuracy V1": res_v1["accuracy"], "accuracy V2": res_v2["accuracy"],
                    "F1 V1": res_v1["f1"], "F1 V2": res_v2["f1"]})
cmp["gain accuracy (pts)"] = (cmp["accuracy V2"] - cmp["accuracy V1"]) * 100
cmp.to_csv(MET / "comparaison_v1_v2.csv")
fig, ax = plt.subplots(figsize=(10, 4))
cmp[["accuracy V1", "accuracy V2"]].plot.bar(ax=ax, rot=15, color=["#BBBBBB", "#4C72B0"])
ax.set_ylim(0.45, 0.72); ax.set_ylabel("accuracy (test 2022-24)"); ax.set_xlabel("")
ax.set_title("Accuracy sur le test : itération 1 vs itération 2")
for p in ax.patches: ax.annotate(f"{p.get_height():.3f}", (p.get_x()+p.get_width()/2, p.get_height()+.004), ha="center", fontsize=8)
save(fig, "14_v1_vs_v2")
cmp.round(4)
""")
interp("v1v2")

md("### 6.2 Tableau comparatif final (test 2022-23 / 2023-24)")
code("""
final = res_v2.copy()
fig, ax = plt.subplots(figsize=(10, 4))
final[["accuracy", "precision", "recall", "f1", "roc_auc"]].plot.bar(ax=ax, rot=15)
ax.set_ylim(0.4, 1.02); ax.set_xlabel(""); ax.set_title("Métriques des modèles V2 sur le test")
ax.legend(ncol=5, fontsize=8, loc="upper left")
save(fig, "15_metriques_v2")
final.round(4)
""")

md("""
### Les écarts entre modèles sont-ils significatifs ?
On estime un intervalle de confiance à 95 % de l'accuracy par **bootstrap** (1000 ré-échantillonnages des matchs de test), et on ajoute une seconde référence simple : la **règle Elo** (l'équipe dont l'Elo, bonus domicile de 100 points inclus, est le plus élevé gagne – aucune donnée d'apprentissage).
""")
code("""
rng = np.random.default_rng(SEED)
yt = te2[Y].to_numpy(); n = len(yt)
idx = rng.integers(0, n, size=(1000, n))
preds = dict(pred_v2)
preds["Règle Elo (sans apprentissage)"] = (te2["DIFF_ELO"].to_numpy() + 100 > 0).astype(int)
ci = []
for name, p in preds.items():
    correct = (np.asarray(p) == yt).astype(float)
    boots = correct[idx].mean(axis=1)
    ci.append((name, correct.mean(), np.percentile(boots, 2.5), np.percentile(boots, 97.5)))
ci = pd.DataFrame(ci, columns=["modele", "accuracy", "IC95_bas", "IC95_haut"]).set_index("modele").sort_values("accuracy")
ci.to_csv(MET / "intervalles_confiance.csv")
fig, ax = plt.subplots(figsize=(8, 3.8))
ax.errorbar(ci.accuracy, range(len(ci)), xerr=[ci.accuracy - ci.IC95_bas, ci.IC95_haut - ci.accuracy],
            fmt="o", capsize=4, color="#4C72B0")
ax.set_yticks(range(len(ci))); ax.set_yticklabels(ci.index); ax.set_xlabel("accuracy sur le test (IC 95 % bootstrap)")
ax.set_title("Incertitude sur l'accuracy des modèles V2")
save(fig, "19_intervalles_confiance")
ci.round(4)
""")
interp("ci")

md("### 6.3 Matrices de confusion (V2)")
code("""
names = [n for n in models_v2 if n != "Référence (domicile gagne)"]
fig, axes = plt.subplots(1, len(names), figsize=(4*len(names), 3.6))
cms = {}
for ax, n in zip(axes, names):
    cm = confusion_matrix(te2[Y], pred_v2[n]); cms[n] = cm.tolist()
    ConfusionMatrixDisplay(cm, display_labels=["Défaite dom.", "Victoire dom."]).plot(ax=ax, colorbar=False, cmap="Blues")
    ax.grid(False); ax.set_xlabel("Classe prédite"); ax.set_ylabel("Classe réelle")
    ax.set_title(f"{n}\\nacc = {res_v2.loc[n,'accuracy']:.3f}", fontsize=10)
fig.tight_layout(); save(fig, "16_matrices_confusion")
json.dump(cms, open(MET / "matrices_confusion_v2.json", "w"), indent=1)
pd.DataFrame({n: {"VN": c[0][0], "FP": c[0][1], "FN": c[1][0], "VP": c[1][1]} for n, c in cms.items()}).T
""")
interp("confusion")

md("### 6.4 Robustesse : performance par saison de test")
code("""
rows = []
for n in names + ["Référence (domicile gagne)"]:
    for s in TEST:
        msk = (te2.SEASON_YEAR == s).values
        rows.append((n, s, accuracy_score(te2[Y][msk], pred_v2[n][msk])))
by_season = pd.DataFrame(rows, columns=["modele", "saison", "accuracy"]).pivot(index="modele", columns="saison", values="accuracy")
by_season.to_csv(MET / "accuracy_par_saison_test.csv")
by_season.round(4)
""")
interp("robust")

md("### 6.5 Interprétation : importance des variables et arbre de décision")
code("""
rf = models_v2["Random Forest"]
imp = pd.Series(rf.feature_importances_, index=[c.replace("DIFF_", "") for c in X2]).sort_values()
fig, ax = plt.subplots(figsize=(8, 5))
imp.plot.barh(ax=ax, color="#4C72B0"); ax.set_title("Random Forest : importance des variables (Gini)")
save(fig, "17_importance_variables")
imp.sort_values(ascending=False).round(4).to_frame("importance").to_csv(MET / "importance_variables_rf.csv")
imp.sort_values(ascending=False).round(4).to_frame("importance").T
""")
code("""
small = DecisionTreeClassifier(max_depth=3, min_samples_leaf=20, random_state=SEED).fit(trva2[X2], trva2[Y])
fig, ax = plt.subplots(figsize=(16, 6.5))
plot_tree(small, feature_names=[c.replace("DIFF_", "") for c in X2], class_names=["Défaite dom.", "Victoire dom."],
          filled=True, rounded=True, impurity=False, proportion=True, fontsize=8, ax=ax)
ax.set_title("Arbre de décision simplifié (profondeur 3) – règles lisibles")
save(fig, "18_arbre_decision")
print("Accuracy test de cet arbre simplifié :", round(accuracy_score(te2[Y], small.predict(te2[X2])), 4))
""")
interp("importance")

md("""
### 6.6 Contre-exemple : ce que donnerait une fuite de données
Pour montrer pourquoi les statistiques du match lui-même sont interdites, on entraîne le même arbre de décision sur les statistiques **du match** (tirs, rebonds…, connues seulement après le match).
""")
code("""
hg = df[df.HOME == 1].merge(df[df.HOME == 0][["GAME_ID","FG_PCT","FG3_PCT","FT_PCT","OREB","DREB","AST","TOV","STL","BLK"]],
                            on="GAME_ID", suffixes=("", "_ADV"))
leak_cols = ["FG_PCT","FG3_PCT","FT_PCT","OREB","DREB","AST","TOV","STL","BLK"]
for c in leak_cols: hg[f"D_{c}"] = hg[c] - hg[f"{c}_ADV"]
Lc = [f"D_{c}" for c in leak_cols]
htr, hte = hg[hg.SEASON_YEAR.isin(TRAIN + VAL)], hg[hg.SEASON_YEAR.isin(TEST)]
leak = DecisionTreeClassifier(max_depth=best_depth, min_samples_leaf=20, random_state=SEED).fit(htr[Lc], htr["WIN"])
leak_acc = accuracy_score(hte["WIN"], leak.predict(hte[Lc]))
print(f"Accuracy AVEC fuite (stats du match) : {leak_acc:.4f}  vs  sans fuite (V2) : {res_v2.loc['Arbre de décision','accuracy']:.4f}")
""")
interp("leak")

# ---------------------------------------------------------------------------
md("## 7. Sauvegarde du résumé des résultats")
code("""
summary = {
    "dataset": {"source": "https://github.com/NocturneBear/NBA-Data-2010-2024", "licence": "MIT",
                "fichier": RAW.name, "lignes_brutes": int(raw.shape[0]), "colonnes_brutes": int(raw.drop(columns=["WIN"]).shape[1]),
                "matchs": int(n_total), "matchs_modelises_v2": int(len(g))},
    "split": {"train": TRAIN, "validation": VAL, "test": TEST,
              "n_train": int(len(tr2)), "n_val": int(len(va2)), "n_test": int(len(te2))},
    "home_win_rate_test": float(te2[Y].mean()),
    "v1": {"fenetre": "10 matchs", "variables": len(X1)},
    "v2": {"fenetre": BEST_W, "variables": [c.replace("DIFF_", "") for c in X2],
           "best_depth": best_depth, "best_k": best_k, "best_weights": best_w, "best_knn_scaler": best_knn_scaler, "best_rf": best_rf, "best_C": best_C},
    "resultats_v1": res_v1.round(4).to_dict(orient="index"),
    "resultats_v2": res_v2.round(4).to_dict(orient="index"),
    "accuracy_avec_fuite": round(float(leak_acc), 4),
    "intervalles_confiance": ci.round(4).to_dict(orient="index"),
    "accuracy_arbre_profondeur3": round(float(accuracy_score(te2[Y], small.predict(te2[X2]))), 4),
}
json.dump(summary, open(MET / "summary.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False, default=str)
g.to_csv(PROC / "games_features_final.csv", index=False)
print("Fichiers de métriques :", sorted(p.name for p in MET.iterdir()))
print("Figures :", len(list(FIG.glob('*.png'))))
""")

md("## 8. Conclusion")
md(I.get("conclusion", "_Conclusion rédigée après exécution._"))

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"] = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                  "language_info": {"name": "python"}}
# Format 4.4 sans identifiants de cellule : accepté par Kaggle, Jupyter et Colab
nb["nbformat_minor"] = 4
for c in cells:
    c.pop("id", None)
out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "notebooks" / "basketball_data_mining.ipynb"
src = nbf.writes(nb)
out.write_text(src, encoding="utf-8")
print("Notebook écrit :", out, "|", len(cells), "cellules")
