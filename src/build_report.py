"""Génère reports/rapport_projet.pdf à partir des résultats réels du notebook.

Tous les chiffres sont lus dans results/metrics/ et toutes les figures dans
results/figures/ : exécuter le notebook AVANT ce script.
Usage : python src/build_report.py
"""
import json
import re
from datetime import date
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"
MET = ROOT / "results" / "metrics"
OUT = ROOT / "reports" / "rapport_projet.pdf"

ns = {}
exec((ROOT / "src" / "interpretations.py").read_text(encoding="utf-8"), ns)
INTERP = ns["INTERP"]
S = json.loads((MET / "summary.json").read_text(encoding="utf-8"))
V1 = pd.read_csv(MET / "resultats_v1.csv", index_col=0)
V2 = pd.read_csv(MET / "resultats_v2.csv", index_col=0)
CI = pd.read_csv(MET / "intervalles_confiance.csv", index_col=0)
SEAS = pd.read_csv(MET / "accuracy_par_saison_test.csv", index_col=0)
SCAL = pd.read_csv(MET / "comparaison_normalisation.csv")
WIN = pd.read_csv(MET / "comparaison_fenetres.csv")
CM = json.loads((MET / "matrices_confusion_v2.json").read_text(encoding="utf-8"))

# ---------- polices (Arial : accents et symboles ≈ → ≤ ±) ----------
FD = Path("C:/Windows/Fonts")
if (FD / "arial.ttf").exists():
    pdfmetrics.registerFont(TTFont("Arial", str(FD / "arial.ttf")))
    pdfmetrics.registerFont(TTFont("Arial-Bold", str(FD / "arialbd.ttf")))
    pdfmetrics.registerFont(TTFont("Arial-Italic", str(FD / "ariali.ttf")))
    pdfmetrics.registerFont(TTFont("Arial-BoldItalic", str(FD / "arialbi.ttf")))
    from reportlab.pdfbase.pdfmetrics import registerFontFamily
    registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic", boldItalic="Arial-BoldItalic")
    BASE, BOLD = "Arial", "Arial-Bold"
else:  # repli (autres OS)
    BASE, BOLD = "Helvetica", "Helvetica-Bold"

NAVY = colors.HexColor("#1F3A5F")
ORANGE = colors.HexColor("#E07A1F")
LIGHT = colors.HexColor("#EEF2F7")

ss = getSampleStyleSheet()
st = {
    "body": ParagraphStyle("body", parent=ss["BodyText"], fontName=BASE, fontSize=10, leading=14.2,
                           alignment=TA_JUSTIFY, spaceAfter=6),
    "h1": ParagraphStyle("h1", fontName=BOLD, fontSize=15, leading=19, textColor=NAVY, spaceBefore=6, spaceAfter=8, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName=BOLD, fontSize=11.5, leading=15, textColor=ORANGE, spaceBefore=8, spaceAfter=4, keepWithNext=1),
    "cap": ParagraphStyle("cap", fontName="Arial-Italic" if BASE == "Arial" else "Helvetica-Oblique", fontSize=8.5,
                          leading=11, alignment=TA_CENTER, textColor=colors.HexColor("#555555"), spaceAfter=10),
    "bul": ParagraphStyle("bul", fontName=BASE, fontSize=10, leading=14, leftIndent=14, bulletIndent=4, spaceAfter=2),
    "cell": ParagraphStyle("cell", fontName=BASE, fontSize=8.5, leading=10.5),
    "cellb": ParagraphStyle("cellb", fontName=BOLD, fontSize=8.5, leading=10.5, textColor=colors.white),
    "title": ParagraphStyle("title", fontName=BOLD, fontSize=24, leading=30, alignment=TA_CENTER, textColor=NAVY),
    "sub": ParagraphStyle("sub", fontName=BASE, fontSize=13, leading=18, alignment=TA_CENTER, textColor=colors.HexColor("#333333")),
    "interp": ParagraphStyle("interp", fontName=BASE, fontSize=9.5, leading=13.5, alignment=TA_JUSTIFY, leftIndent=8,
                             borderPadding=(6, 6, 6, 6), backColor=LIGHT, borderColor=colors.HexColor("#C9D3E0"),
                             borderWidth=0.5, spaceBefore=4, spaceAfter=10),
}


def fmt(text: str) -> str:
    """Markdown léger → balisage ReportLab."""
    text = text.strip().replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)\*", r"<i>\1</i>", text)
    text = re.sub(r"`(.+?)`", r"<font name='Courier' size='9'>\1</font>", text)
    return text


story = []
P = lambda t, s="body": story.append(Paragraph(fmt(t), st[s]))
H1 = lambda t: story.extend([CondPageBreak(9 * cm), Paragraph(t, st["h1"])])
H2 = lambda t: story.extend([CondPageBreak(9 * cm), Paragraph(t, st["h2"])])


def bullets(items):
    for it in items:
        story.append(Paragraph(fmt(it), st["bul"], bulletText="•"))
    story.append(Spacer(1, 4))


def interp(key):
    paras = [p for p in INTERP[key].strip().split("\n") if p.strip()]
    for i, para in enumerate(paras):
        prefix = "<b>Interprétation.</b> " if i == 0 else ""
        story.append(Paragraph(prefix + fmt(para), st["interp"]))


def fig(name, caption, width=16):
    path = FIG / f"{name}.png"
    from PIL import Image as PILImage
    w, h = PILImage.open(path).size
    img = Image(str(path), width=width * cm, height=width * cm * h / w)
    story.append(KeepTogether([img, Paragraph(caption, st["cap"])]))


def table(df: pd.DataFrame, col_widths=None, highlight_row=None):
    data = [[Paragraph(fmt(str(c)), st["cellb"]) for c in df.columns]]
    for _, r in df.iterrows():
        data.append([Paragraph(fmt(str(v)), st["cell"]) for v in r.values])
    t = Table(data, colWidths=col_widths, repeatRows=1)
    style = [("BACKGROUND", (0, 0), (-1, 0), NAVY),
             ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
             ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#B0BCCB")),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if highlight_row is not None:
        style.append(("BACKGROUND", (0, highlight_row + 1), (-1, highlight_row + 1), colors.HexColor("#FCE9D6")))
    t.setStyle(TableStyle(style))
    story.append(t)
    story.append(Spacer(1, 8))


def metrics_table(df):
    d = df[["accuracy", "taux_erreur", "precision", "recall", "f1", "roc_auc"]].copy()
    d = d.map(lambda v: f"{v:.3f}").reset_index()
    d.columns = ["Modèle", "Accuracy", "Taux d'erreur", "Précision", "Recall", "F1-score", "ROC AUC"]
    return d


pct = lambda v: f"{v*100:.1f} %".replace(".", ",")
num = lambda v, d=3: f"{v:.{d}f}".replace(".", ",")
best_model = V2.drop(index="Référence (domicile gagne)")["accuracy"].idxmax()
base_acc = V2.loc["Référence (domicile gagne)", "accuracy"]

# =========================== PAGE DE GARDE ===========================
story += [Spacer(1, 3.5 * cm),
          Paragraph("Projet de Data Mining", st["sub"]), Spacer(1, 0.4 * cm),
          Paragraph("Sport et performance : Basketball", st["title"]), Spacer(1, 0.6 * cm),
          Paragraph("Peut-on prédire la victoire ou la défaite d'une équipe NBA<br/>"
                    "à partir de ses performances lors des matchs précédents ?", st["sub"]),
          Spacer(1, 1.5 * cm)]
kpi = Table([[Paragraph(f"<b>{S['dataset']['matchs']:,}</b>".replace(",", " "), st["sub"]),
              Paragraph(f"<b>{num(V2.loc[best_model, 'accuracy'])}</b>", st["sub"]),
              Paragraph(f"<b>{num(base_acc)}</b>", st["sub"])],
             [Paragraph("matchs NBA analysés (2010-2024)", st["cell"]),
              Paragraph(f"accuracy du meilleur modèle ({best_model}) sur le test", st["cell"]),
              Paragraph("accuracy de la référence « domicile gagne »", st["cell"])]],
            colWidths=[5.3 * cm] * 3)
kpi.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("BOX", (0, 0), (-1, -1), 0.6, NAVY),
                         ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#C9D3E0")),
                         ("BACKGROUND", (0, 0), (-1, 0), LIGHT), ("TOPPADDING", (0, 0), (-1, -1), 6),
                         ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
story += [kpi, Spacer(1, 2.5 * cm),
          Paragraph("Module : Data Mining (cours de A. Lyazidi)", st["sub"]),
          Paragraph(f"Rapport généré le {date.today().strftime('%d/%m/%Y')}", st["sub"]),
          PageBreak()]

# =========================== SOMMAIRE ===========================
H1("Sommaire")
for i, t in enumerate(["Introduction", "Contexte : basketball et Data Mining", "Problématique et objectifs",
                       "Présentation du dataset et de sa source", "Exploration des données", "Prétraitement",
                       "Méthodologie", "Présentation des algorithmes", "Expérimentation (itération 1)",
                       "Évaluation et comparaison", "Amélioration des résultats (itération 2)", "Interprétation",
                       "Limites", "Conclusion et perspectives", "Références"], 1):
    story.append(Paragraph(f"{i}. {t}", st["bul"]))
story.append(PageBreak())

# =========================== 1. INTRODUCTION ===========================
H1("1. Introduction")
P("Le Data Mining est un processus d'extraction de connaissances valides, non connues a priori et potentiellement "
  "utiles à partir de grandes masses de données (KDD). Le sport professionnel est un terrain d'application "
  "privilégié : le cours cite d'ailleurs le basketball comme exemple d'utilisation du Data Mining pour analyser les "
  "performances et établir des pronostics.")
P(f"Ce projet applique la démarche complète du cours à un jeu de données réel de **{S['dataset']['matchs']:,} matchs "
  "de saison régulière NBA** (2010-11 à 2023-24) : définition d'un objectif, observation des données, prétraitements "
  "comparés, application et comparaison de plusieurs algorithmes d'apprentissage supervisé, évaluation et "
  "amélioration par itérations.".replace(",", " "))
P("Tous les résultats présentés dans ce rapport proviennent de l'exécution réelle du notebook "
  "`notebooks/basketball_data_mining.ipynb` (graine aléatoire fixée à 42, résultats reproductibles).")

# =========================== 2. CONTEXTE ===========================
H1("2. Contexte : basketball et Data Mining")
P("Un match NBA oppose deux équipes pendant 48 minutes (plus d'éventuelles prolongations de 5 minutes). Chaque équipe "
  "dispute 82 matchs en saison régulière. Pour chaque match, la ligue enregistre des statistiques collectives : "
  "points, tirs tentés et réussis (à 2 points, à 3 points, lancers francs), rebonds offensifs et défensifs, passes "
  "décisives, interceptions, contres, pertes de balle et fautes.")
P("Les équipes et les médias exploitent ces données pour évaluer la forme des équipes et anticiper les résultats. "
  "Le cours distingue deux familles de modèles, toutes deux utilisées ici :")
bullets(["**Modèle descriptif** : expliquer le comportement des données (quelles statistiques caractérisent une victoire ?).",
         "**Modèle prédictif** : prévoir une valeur future (le résultat d'un match qui n'a pas encore eu lieu). "
         "Notre cible étant qualitative (victoire / défaite), il s'agit d'une **classification**."])
P("Le projet suit les cinq étapes du processus Data Mining du cours : (1) définition du problème, (2) collecte et "
  "prétraitement, (3) choix du modèle d'analyse, (4) évaluation des résultats avec retours itératifs, "
  "(5) formalisation et diffusion (ce rapport et la présentation).")

# =========================== 3. PROBLÉMATIQUE ===========================
H1("3. Problématique et objectifs")
P("**Problématique :** peut-on prédire la victoire ou la défaite d'une équipe NBA à partir de ses performances lors "
  "des matchs précédents ?")
P("**Type de problème :** apprentissage supervisé, classification binaire. **Cible :** `WL` (Win / Loss), recodée "
  "en `HOME_WIN` = 1 si l'équipe qui reçoit gagne.")
P("**Objectifs :**")
bullets(["identifier les facteurs statistiques liés à la victoire ;",
         "analyser l'évolution des performances des équipes entre 2010 et 2024 ;",
         "construire des modèles prédictifs **sans fuite de données** : seules des informations disponibles avant le "
         "coup d'envoi sont utilisées ;",
         "comparer plusieurs algorithmes du cours (arbre de décision, Random Forest, K-NN), avec la régression "
         "logistique comme référence ;",
         "identifier le meilleur modèle et l'améliorer par itérations."])

# =========================== 4. DATASET ===========================
H1("4. Présentation du dataset et de sa source")
table(pd.DataFrame([
    ["Source", "Dépôt GitHub NocturneBear/NBA-Data-2010-2024 (https://github.com/NocturneBear/NBA-Data-2010-2024)"],
    ["Origine des données", "Statistiques officielles NBA.com"],
    ["Licence", "MIT (fichier LICENSE du dépôt, conservé dans data/raw/SOURCE_LICENSE)"],
    ["Fichier utilisé", S["dataset"]["fichier"] + " (9,1 Mo)"],
    ["Granularité", "1 ligne = les statistiques d'une équipe dans un match de saison régulière"],
    ["Dimensions", f"{S['dataset']['lignes_brutes']:,} lignes × {S['dataset']['colonnes_brutes']} colonnes".replace(",", " ")],
    ["Période", "14 saisons : 2010-11 à 2023-24"],
    ["Matchs", f"{S['dataset']['matchs']:,} (chaque match = 2 lignes)".replace(",", " ")],
], columns=["Caractéristique", "Valeur"]), col_widths=[4 * cm, 12.5 * cm])
P("**Variables disponibles.** Identifiants et contexte (`SEASON_YEAR`, `TEAM_ID`, `TEAM_ABBREVIATION`, `GAME_ID`, "
  "`GAME_DATE`, `MATCHUP`) ; cible `WL` ; 22 statistiques de match (`MIN`, `FGM`, `FGA`, `FG_PCT`, `FG3M`, `FG3A`, "
  "`FG3_PCT`, `FTM`, `FTA`, `FT_PCT`, `OREB`, `DREB`, `REB`, `AST`, `TOV`, `STL`, `BLK`, `BLKA`, `PF`, `PFD`, `PTS`, "
  "`PLUS_MINUS`) ; 26 colonnes de classement `*_RANK` et un indicateur technique `AVAILABLE_FLAG`.")
P("Le fichier des playoffs, disponible dans le même dépôt, n'a pas été utilisé : les séries de playoffs (plusieurs "
  "matchs contre le même adversaire) suivent une dynamique différente et leur volume est faible (≈ 1 180 matchs).")

# =========================== 5. EXPLORATION ===========================
H1("5. Exploration des données")
H2("5.1 Types, valeurs manquantes, doublons")
P("Typologie : variables **qualitatives nominales** (équipes, adversaire, `WL`), une variable **temporelle** (date, "
  "saison) et des variables **quantitatives** (comptages et ratios). Les contrôles de qualité donnent :")
interp("missing")
interp("duplicates")
fig("01_matchs_par_saison", "Figure 1 – Nombre de matchs par saison.")
interp("season_counts")
H2("5.2 Distributions et évolution du jeu")
fig("02_distributions", "Figure 2 – Distribution des principales statistiques d'équipe par match.")
interp("distributions")
fig("03_evolution_saisons", "Figure 3 – Évolution des tirs à 3 points tentés et des points marqués par saison.")
interp("evolution")
fig("04_avantage_domicile", "Figure 4 – Taux de victoire de l'équipe à domicile par saison.")
interp("home")
H2("5.3 Valeurs aberrantes")
fig("05_boxplots_aberrants", "Figure 5 – Boîtes à moustaches des variables centrées-réduites.")
interp("outliers")
story.append(CondPageBreak(14 * cm))  # la figure suivante est haute
H2("5.4 Corrélations et facteurs liés à la victoire")
fig("06_correlations", "Figure 6 – Matrice de corrélation des statistiques de match.", width=14)
interp("corr")
fig("07_correlation_victoire", "Figure 7 – Corrélation de chaque statistique du match avec la victoire.", width=12.5)
fig("08_boxplots_victoire", "Figure 8 – Comparaison des statistiques entre victoires (W) et défaites (L).")
interp("factors")

# =========================== 6. PRÉTRAITEMENT ===========================
H1("6. Prétraitement")
table(pd.DataFrame([
    ["Nettoyage", "Suppression des 26 colonnes *_RANK et de AVAILABLE_FLAG", "Redondance ; codage incohérent ; aucune valeur métier"],
    ["Doublons", "Contrôle des lignes et de la clé (GAME_ID, TEAM_ID) : 0 doublon", "Une seule ligne par équipe et par match"],
    ["Valeurs manquantes", "Aucune imputation des statistiques (complètes). Matchs sans historique suffisant (< 5 matchs dans la saison) supprimés",
     "Imputer une forme inexistante créerait du bruit (stratégie de suppression du cours)"],
    ["Valeurs aberrantes", "Conservées", "Matchs réels (prolongations, gros écarts), pas des erreurs"],
    ["Encodage", "WL → 0/1 ; domicile/extérieur extrait de MATCHUP (« vs. » / « @ ») ; équipes identifiées par TEAM_ID",
     "Changements de sigle NJN→BKN et NOH→NOP"],
    ["Sélection de variables", "Retrait des variables mécaniquement redondantes, puis filtre |r| > 0,85", "Concision, colinéarité"],
    ["Feature engineering", "Moyennes mobiles des matchs précédents, bilan, repos, Elo, différences domicile − extérieur",
     "Informations connues avant le match"],
    ["Normalisation", "Comparée : aucune / min-max / z-score", "Indispensable à tester pour K-NN"],
], columns=["Étape", "Décision", "Justification"]), col_widths=[3.2 * cm, 7.3 * cm, 6 * cm])
H2("6.1 Feature engineering sans fuite de données")
P("Le principal risque de ce problème est la **fuite de données** (*data leakage*) : utiliser les statistiques du "
  "match pour prédire son résultat. Pour l'éviter, chaque variable d'un match *n* est calculée uniquement à partir "
  "des matchs *1 … n−1* de la même équipe dans la même saison : décalage `shift(1)`, puis moyenne mobile. Variables créées :")
bullets(["`R_X` : moyenne de la statistique X sur les matchs précédents (points marqués et encaissés, écart, "
         "pourcentages de réussite, volumes de tirs, rebonds, passes, interceptions, contres, pertes de balle, fautes, "
         "taux de victoire) ;",
         "`SEASON_WIN_PCT` : bilan depuis le début de la saison ; `GAMES_PLAYED` : nombre de matchs déjà joués ;",
         "`REST_DAYS` (plafonné à 7) et `BACK_TO_BACK` : repos depuis le match précédent (calendrier connu à l'avance) ;",
         "`ELO` : classement Elo (K = 20, bonus domicile de 100 points, retour de 25 % vers 1500 à chaque nouvelle "
         "saison). Il est calculé séquentiellement : la valeur enregistrée pour un match est celle d'**avant** le match ;",
         "`DIFF_*` : différence équipe à domicile − équipe à l'extérieur pour chaque variable."])
P("Une vérification automatique dans le notebook recalcule la moyenne mobile à la main pour une équipe (Boston "
  "2023-24) et confirme que le match courant n'est jamais inclus. Les matchs dont l'une des équipes compte moins de "
  f"5 matchs d'historique dans la saison sont retirés : il reste **{S['dataset']['matchs_modelises_v2']:,} matchs** "
  "modélisables, une ligne par match vue depuis l'équipe à domicile.".replace(",", " "))
H2("6.2 Comparaison des méthodes de normalisation")
fig("09_normalisation", "Figure 9 – Accuracy en validation glissante selon la normalisation (variables V1).", width=11)
interp("scaling")
H2("6.3 Comparaison des fenêtres de moyenne mobile")
fig("10_fenetres", "Figure 10 – Accuracy en validation glissante selon la taille de la fenêtre.", width=11)
interp("windows")
H2("6.4 Sélection de variables")
fig("11_correlation_features", "Figure 11 – Corrélations entre variables de différence (fenêtre : saison entière).", width=13)
interp("selection")

# =========================== 7. MÉTHODOLOGIE ===========================
H1("7. Méthodologie")
H2("7.1 Découpage temporel")
sp = S["split"]
table(pd.DataFrame([
    ["Entraînement", f"{sp['train'][0]} → {sp['train'][-1]}", f"{sp['n_train']:,}".replace(",", " "), "Apprentissage"],
    ["Validation", sp["validation"][0], f"{sp['n_val']:,}".replace(",", " "), "Dernier pli de la validation glissante"],
    ["Test", " / ".join(sp["test"]), f"{sp['n_test']:,}".replace(",", " "), "Évaluation finale unique, jamais utilisée pour les choix"],
], columns=["Ensemble", "Saisons", "Matchs", "Rôle"]), col_widths=[3 * cm, 4.5 * cm, 2.2 * cm, 6.8 * cm])
P("Les matchs ne sont **jamais mélangés aléatoirement**. Un découpage aléatoire mettrait des matchs de 2023 dans "
  "l'entraînement et des matchs de 2015 dans le test : le modèle apprendrait alors le futur pour prédire le passé.")
H2("7.2 Validation temporelle glissante")
P("Les prétraitements (normalisation, fenêtre, jeu de variables) et les hyperparamètres sont choisis par "
  "**validation glissante** (*rolling origin*). Pour chaque saison s ∈ {2018-19, 2019-20, 2020-21, 2021-22}, on "
  "entraîne sur toutes les saisons antérieures à s et on évalue sur s. Le score retenu est la moyenne des 4 plis. "
  "Ce choix est plus robuste qu'une seule saison de validation : une première version du notebook, réglée sur la "
  "seule saison 2021-22, sélectionnait un arbre de profondeur 1, nettement moins bon sur le test.")
H2("7.3 Protocole et métriques")
P("Le protocole suit le schéma du cours : (1) séparer apprentissage et test, (2) construire le modèle sur "
  "l'apprentissage, (3) l'évaluer sur le test. Les métriques (classe positive = victoire à domicile) sont :")
bullets(["**Accuracy** = proportion de matchs bien prédits ; **taux d'erreur** = 1 − accuracy (cours : qualité « précision ») ;",
         "**Précision** = VP / (VP + FP) : parmi les victoires à domicile prédites, part de vraies victoires ;",
         "**Recall** = VP / (VP + FN) : part des victoires à domicile effectivement détectées ;",
         "**F1-score** = moyenne harmonique de la précision et du recall ;",
         "**Matrice de confusion** ; en complément, **ROC AUC** et intervalles de confiance à 95 % par bootstrap (1 000 tirages)."])
P("**Deux références** servent de point de comparaison : prédire systématiquement « l'équipe à domicile gagne » "
  "(classe majoritaire), et la **règle Elo** (l'équipe dont l'Elo est le plus élevé gagne, sans aucun apprentissage).")

# =========================== 8. ALGORITHMES ===========================
H1("8. Présentation des algorithmes")
table(pd.DataFrame([
    ["Arbre de décision", "Partitionne récursivement les données par des tests sur les variables (critère de Gini). Modèle « boîte blanche », très lisible.",
     "max_depth, min_samples_leaf"],
    ["Random Forest", "Combine de nombreux arbres entraînés sur des échantillons bootstrap et des sous-ensembles de variables ; vote majoritaire. Plus robuste, moins lisible.",
     "n_estimators = 300, max_depth, min_samples_leaf"],
    ["K-NN", "Classe un match selon la majorité de ses k plus proches voisins (distance euclidienne). Sensible à l'échelle des variables.",
     "k, pondération, normalisation"],
    ["Régression logistique (référence)", "Modèle linéaire qui estime la probabilité de victoire par une fonction sigmoïde. Rapide et interprétable.",
     "C (régularisation)"],
], columns=["Algorithme", "Principe", "Paramètres réglés"]), col_widths=[3.4 * cm, 9.6 * cm, 3.5 * cm])
P("Les trois premiers algorithmes sont ceux présentés dans le chapitre « Classification » du cours. La régression "
  "logistique sert de référence linéaire. Tous proviennent de scikit-learn ; la normalisation est intégrée dans un "
  "`Pipeline` pour être ajustée uniquement sur les données d'entraînement.")

# =========================== 9. EXPÉRIMENTATION ===========================
H1("9. Expérimentation : itération 1 (modèles de base)")
P(f"La version V1 est volontairement simple : formes domicile et extérieur séparées sur une fenêtre de 10 matchs "
  f"({S['v1']['variables']} variables), sans Elo ni variables de repos, avec les hyperparamètres par défaut de "
  "scikit-learn (normalisation z-score pour K-NN et régression logistique). Entraînement de 2010-11 à 2021-22, test "
  "sur 2022-23 et 2023-24.")
table(metrics_table(V1), col_widths=[4.4 * cm] + [2.0 * cm] * 6)
interp("v1")

# =========================== 10. ÉVALUATION ===========================
H1("10. Évaluation et comparaison (modèles finaux V2)")
P(f"Résultats des modèles V2 sur le test ({sp['n_test']:,} matchs des saisons 2022-23 et 2023-24, jamais vus pendant "
  "les choix) :".replace(",", " "))
mt = metrics_table(V2)
table(mt, col_widths=[4.4 * cm] + [2.0 * cm] * 6, highlight_row=list(mt["Modèle"]).index(best_model))
fig("15_metriques_v2", "Figure 12 – Métriques des modèles V2 sur le test.")
interp("v2")
fig("16_matrices_confusion", "Figure 13 – Matrices de confusion des modèles V2 (test).")
interp("confusion")
H2("10.1 Significativité des écarts")
c = CI.copy().reset_index()
c = pd.DataFrame({"Modèle": c["modele"], "Accuracy": c["accuracy"].map(num),
                  "IC 95 % bas": c["IC95_bas"].map(num), "IC 95 % haut": c["IC95_haut"].map(num)})
table(c, col_widths=[6 * cm, 3 * cm, 3 * cm, 3 * cm])
fig("19_intervalles_confiance", "Figure 14 – Intervalles de confiance à 95 % (bootstrap) de l'accuracy sur le test.", width=13)
interp("ci")
H2("10.2 Robustesse par saison")
sd = SEAS.map(lambda v: num(v)).reset_index().rename(columns={"modele": "Modèle"})
table(sd, col_widths=[6 * cm, 3.5 * cm, 3.5 * cm])
interp("robust")

# =========================== 11. AMÉLIORATION ===========================
H1("11. Amélioration des résultats (itération 2)")
P("Les constats de l'itération 1 (sur-apprentissage de l'arbre, instabilité du K-NN à k = 5, fenêtre de 10 matchs "
  "bruitée) ont conduit aux améliorations suivantes, toutes choisies **par validation glissante, sans jamais "
  "consulter le test** :")
v2 = S["v2"]
rf = v2["best_rf"]
bullets([f"fenêtre de moyenne mobile : **{v2['fenetre']}** (section 6.3) ;",
         "variables de **différence** domicile − extérieur, ajout de l'**Elo**, du repos et des matchs consécutifs ;",
         f"sélection de variables : **{len(v2['variables'])} variables** après filtre de redondance ;",
         f"arbre de décision : max_depth = **{v2['best_depth']}**, min_samples_leaf = 20 ;",
         f"K-NN : k = **{v2['best_k']}**, pondération « {v2['best_weights']} », normalisation : {v2['best_knn_scaler'].lower()} ;",
         f"Random Forest : 300 arbres, max_depth = {rf['max_depth'] if rf['max_depth'] else 'illimitée'}, "
         f"min_samples_leaf = {rf['min_samples_leaf']} ; régression logistique : C = {v2['best_C']}."])
fig("12_arbre_profondeur", "Figure 15 – Arbre de décision : accuracy en entraînement et en validation selon la profondeur.", width=11.5)
interp("dt_curve")
fig("13_knn_k", "Figure 16 – K-NN : accuracy en validation selon k, la pondération et la normalisation.", width=12.5)
interp("knn_curve")
cmp = pd.DataFrame({"Modèle": V1.index, "Accuracy V1": V1["accuracy"].map(num), "Accuracy V2": V2["accuracy"].map(num),
                    "F1 V1": V1["f1"].map(num), "F1 V2": V2["f1"].map(num),
                    "Gain (points)": ((V2["accuracy"] - V1["accuracy"]) * 100).map(lambda v: f"{v:+.1f}".replace(".", ","))})
table(cmp, col_widths=[4.6 * cm, 2.3 * cm, 2.3 * cm, 2.1 * cm, 2.1 * cm, 2.4 * cm])
fig("14_v1_vs_v2", "Figure 17 – Accuracy sur le test avant (V1) et après (V2) amélioration.")
interp("v1v2")

# =========================== 12. INTERPRÉTATION ===========================
H1("12. Interprétation")
fig("17_importance_variables", "Figure 18 – Importance des variables dans la Random Forest.", width=12.5)
fig("18_arbre_decision", "Figure 19 – Arbre de décision simplifié (profondeur 3) : règles lisibles.")
interp("importance")
H2("12.1 Pourquoi la fuite de données est interdite")
interp("leak")
H2("12.2 Synthèse des facteurs de victoire")
bullets(["**Niveau global de l'équipe** (Elo, écart de points moyen) : principal prédicteur ;",
         "**Adresse au tir** (FG%, 3 pts) et **points encaissés** (qualité défensive) ;",
         "**Rebonds défensifs** et **passes décisives** (jeu collectif) ;",
         "**Avantage du terrain** : environ 56-58 % de victoires à domicile, plus faible lors des matchs à huis clos ;",
         "effet faible du **repos** et des matchs consécutifs."])

# =========================== 13. LIMITES ===========================
H1("13. Limites")
bullets(["**Informations absentes** : blessures, joueurs au repos, transferts et effectifs, cotes des bookmakers. "
         "Ce sont précisément les causes des « surprises » qui constituent la majorité des erreurs ;",
         "**Plafond de prévisibilité** : le basketball comporte une part d'aléa importante ; même les meilleurs systèmes "
         "publics de prédiction restent loin de 100 % ;",
         "**Début de saison** : les matchs sans 5 matchs d'historique sont exclus. Le modèle ne couvre donc pas les deux "
         "premières semaines de chaque saison (l'Elo pourrait les couvrir) ;",
         "**Non-stationnarité** : le jeu a beaucoup évolué (révolution du tir à 3 points, saisons COVID). Les variables "
         "de différence et la validation glissante atténuent ce problème sans le supprimer ;",
         "**Écarts non significatifs** entre les modèles finaux : sur 2 300 matchs de test, la précision de "
         "l'estimation est d'environ ±1,8 point ;",
         "**Paramètres Elo** fixés a priori (valeurs usuelles) et non optimisés."])

# =========================== 14. CONCLUSION ===========================
H1("14. Conclusion et perspectives")
for para in [p for p in INTERP["conclusion"].strip().split("\n\n") if p.strip()]:
    lines = [l for l in para.split("\n") if l.strip()]
    if all(l.startswith("- ") for l in lines[1:]) and len(lines) > 1:
        P(lines[0]); bullets([l[2:] for l in lines[1:]])
    else:
        P(" ".join(lines))
P("**Perspectives détaillées :** intégrer les données individuelles des joueurs (box scores par joueur, disponibles "
  "dans le même dépôt) pour mesurer l'impact des absences ; étendre l'historique aux saisons antérieures ; tester le "
  "gradient boosting et la calibration des probabilités ; prédire l'écart de points par régression linéaire ; "
  "appliquer une segmentation (k-means) aux profils de jeu des équipes.")

# =========================== 15. RÉFÉRENCES ===========================
H1("15. Références")
for r in ["A. Lyazidi, <i>Data Mining : introduction aux techniques, types de données et prétraitement, processus Data Mining</i>, support de cours (DataMining.pdf).",
          "V. Korolyk (NocturneBear), <i>NBA-Data-2010-2024</i>, dépôt GitHub, licence MIT : https://github.com/NocturneBear/NBA-Data-2010-2024",
          "NBA.com, statistiques officielles (source des données du dépôt) : https://www.nba.com/stats",
          "F. Pedregosa et al., « Scikit-learn: Machine Learning in Python », <i>Journal of Machine Learning Research</i>, 12, 2825-2830, 2011.",
          "A. Elo, <i>The Rating of Chessplayers, Past and Present</i>, Arco, 1978 (système de classement Elo).",
          "FiveThirtyEight, « How We Calculate NBA Elo Ratings » (paramètres K = 20 et avantage du terrain de 100 points) : https://fivethirtyeight.com/features/how-we-calculate-nba-elo-ratings/",
          "L. Breiman, « Random Forests », <i>Machine Learning</i>, 45(1), 5-32, 2001.",
          "W. McKinney, « Data Structures for Statistical Computing in Python », <i>Proc. 9th Python in Science Conf.</i>, 2010 (pandas)."]:
    story.append(Paragraph(r, st["bul"], bulletText="•"))


def on_page(canvas, doc):
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setFont(BASE, 8)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(2 * cm, 1.2 * cm, "Projet Data Mining – Prédiction des matchs NBA")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.setStrokeColor(ORANGE)
    canvas.line(2 * cm, A4[1] - 1.4 * cm, A4[0] - 2 * cm, A4[1] - 1.4 * cm)
    canvas.restoreState()


OUT.parent.mkdir(parents=True, exist_ok=True)
doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                        bottomMargin=2 * cm, title="Rapport – Data Mining Basketball",
                        author="Projet universitaire Data Mining", subject="Prédiction des matchs NBA")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("Rapport écrit :", OUT)
