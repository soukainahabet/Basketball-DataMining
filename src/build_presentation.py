"""Génère presentation/presentation_basketball.pptx (12 diapositives) à partir des
résultats réels (results/metrics, results/figures). Exécuter le notebook avant.
Usage : python src/build_presentation.py
"""
import json
from pathlib import Path

import pandas as pd
from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt, Emu

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"
MET = ROOT / "results" / "metrics"
OUT = ROOT / "presentation" / "presentation_basketball.pptx"

S = json.loads((MET / "summary.json").read_text(encoding="utf-8"))
V1 = pd.read_csv(MET / "resultats_v1.csv", index_col=0)
V2 = pd.read_csv(MET / "resultats_v2.csv", index_col=0)
CI = pd.read_csv(MET / "intervalles_confiance.csv", index_col=0)

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
ORANGE = RGBColor(0xE0, 0x7A, 0x1F)
GREY = RGBColor(0x55, 0x55, 0x55)
LIGHT = RGBColor(0xEE, 0xF2, 0xF7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
W, H = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]
num = lambda v, d=3: f"{v:.{d}f}".replace(".", ",")
base = V2.loc["Référence (domicile gagne)", "accuracy"]
best = V2.drop(index="Référence (domicile gagne)")["accuracy"].idxmax()
slide_no = [0]


def text(slide, x, y, w, h, content, size=18, bold=False, color=GREY, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = content if isinstance(content, list) else [content]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        runs = line if isinstance(line, list) else [(line, bold)]
        for txt, b in runs:
            r = p.add_run()
            r.text = txt
            r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(size), b, color, FONT
        p.space_after = Pt(6)
    return tb


def bullets(slide, x, y, w, h, items, size=17):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        runs = it if isinstance(it, list) else [(it, False)]
        r0 = p.add_run(); r0.text = "▪  "; r0.font.color.rgb = ORANGE; r0.font.size = Pt(size); r0.font.name = FONT
        for txt, b in runs:
            r = p.add_run(); r.text = txt
            r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(size), b, GREY, FONT
        p.space_after = Pt(9)
    return tb


def new_slide(title, subtitle=None):
    s = prs.slides.add_slide(BLANK)
    slide_no[0] += 1
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, Inches(1.05))
    bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
    acc = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(1.05), W, Inches(0.06))
    acc.fill.solid(); acc.fill.fore_color.rgb = ORANGE; acc.line.fill.background()
    text(s, Inches(0.5), Inches(0.13), Inches(11.5), Inches(0.8), title, 30, True, WHITE, anchor=MSO_ANCHOR.MIDDLE)
    text(s, Inches(12.2), Inches(0.13), Inches(0.9), Inches(0.8), str(slide_no[0]), 14, False, WHITE,
         PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)
    if subtitle:
        text(s, Inches(0.5), Inches(1.2), Inches(12.3), Inches(0.5), subtitle, 16, False, ORANGE)
    foot = "Data Mining – Sport et performance : prédiction des matchs NBA"
    text(s, Inches(0.5), Inches(7.05), Inches(10), Inches(0.35), foot, 10, False, RGBColor(0x99, 0x99, 0x99))
    return s


def picture(slide, name, x, y, w=None, h=None):
    path = FIG / f"{name}.png"
    iw, ih = PILImage.open(path).size
    if w is not None and h is not None:  # tenir dans la boîte en gardant le ratio
        if iw / ih > w / h:
            h = int(w * ih / iw)
        else:
            nw = int(h * iw / ih); x = x + (w - nw) // 2; w = nw
    return slide.shapes.add_picture(str(path), x, y, width=w, height=h)


def card(slide, x, y, w, h, big, small, color=NAVY):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    box.fill.solid(); box.fill.fore_color.rgb = LIGHT; box.line.color.rgb = RGBColor(0xC9, 0xD3, 0xE0)
    box.adjustments[0] = 0.08
    text(slide, x, y + Inches(0.12), w, Inches(0.8), big, 32, True, color, PP_ALIGN.CENTER)
    text(slide, x + Inches(0.15), y + Inches(0.95), w - Inches(0.3), h - Inches(1.0), small, 13, False, GREY, PP_ALIGN.CENTER)


def table(slide, df, x, y, w, row_h=Inches(0.42), size=13, highlight=None, first_col=Inches(2.6)):
    rows, cols = df.shape[0] + 1, df.shape[1]
    shp = slide.shapes.add_table(rows, cols, x, y, w, row_h * rows)
    t = shp.table
    t.columns[0].width = first_col
    for j in range(1, cols):
        t.columns[j].width = int((w - first_col) / (cols - 1))
    for i in range(rows):
        t.rows[i].height = row_h
    for j, c in enumerate(df.columns):
        cell = t.cell(0, j); cell.text = str(c)
        cell.fill.solid(); cell.fill.fore_color.rgb = NAVY
    for i, (_, r) in enumerate(df.iterrows(), start=1):
        for j, v in enumerate(r.values):
            cell = t.cell(i, j); cell.text = str(v)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(0xFC, 0xE9, 0xD6) if highlight == i - 1 else (WHITE if i % 2 else LIGHT)
    for i in range(rows):
        for j in range(cols):
            for p in t.cell(i, j).text_frame.paragraphs:
                p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.size = Pt(size); r.font.name = FONT
                    r.font.bold = i == 0 or highlight == i - 1
                    r.font.color.rgb = WHITE if i == 0 else GREY
    return t


# 1 ---------------------------------------------------------------- Titre
s = prs.slides.add_slide(BLANK); slide_no[0] += 1
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H); bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(4.55), W, Inches(0.08)); band.fill.solid(); band.fill.fore_color.rgb = ORANGE; band.line.fill.background()
text(s, Inches(0.8), Inches(1.0), Inches(11.7), Inches(0.6), "PROJET DE DATA MINING", 18, True, ORANGE)
text(s, Inches(0.8), Inches(1.6), Inches(11.7), Inches(1.2), "Sport et performance : Basketball", 46, True, WHITE)
text(s, Inches(0.8), Inches(2.9), Inches(11.7), Inches(1.4),
     "Peut-on prédire la victoire ou la défaite d'une équipe NBA à partir de ses performances lors des matchs précédents ?",
     24, False, WHITE)
text(s, Inches(0.8), Inches(4.9), Inches(11.7), Inches(1.2),
     [f"{S['dataset']['matchs']:,} matchs NBA · saisons 2010-11 à 2023-24".replace(",", " "),
      "Arbre de décision · Random Forest · K-NN · Régression logistique"], 18, False, RGBColor(0xC9, 0xD3, 0xE0))
text(s, Inches(0.8), Inches(6.5), Inches(11.7), Inches(0.5), "Module Data Mining – cours de A. Lyazidi", 14, False,
     RGBColor(0xC9, 0xD3, 0xE0))

# 2 ---------------------------------------------------------------- Contexte et problématique
s = new_slide("Contexte et problématique")
bullets(s, Inches(0.5), Inches(1.45), Inches(6.6), Inches(5.3), [
    [("Data Mining : ", True), ("extraire des connaissances valides et utiles à partir de grandes masses de données (KDD).", False)],
    [("Le sport, terrain d'application : ", True), ("le cours cite le basketball (analyse des performances, pronostics).", False)],
    [("Problématique : ", True), ("prédire le vainqueur d'un match uniquement à partir des matchs précédents.", False)],
    [("Type : ", True), ("apprentissage supervisé, classification binaire (cible WL : victoire / défaite).", False)],
    [("Contrainte clé : ", True), ("aucune fuite de données, rien de ce qui se passe pendant le match.", False)],
])
box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.5), Inches(1.6), Inches(5.3), Inches(5.0))
box.fill.solid(); box.fill.fore_color.rgb = LIGHT; box.line.color.rgb = RGBColor(0xC9, 0xD3, 0xE0); box.adjustments[0] = 0.05
text(s, Inches(7.8), Inches(1.75), Inches(4.8), Inches(0.5), "Objectifs", 20, True, NAVY)
bullets(s, Inches(7.8), Inches(2.35), Inches(4.8), Inches(4.2), [
    "Identifier les facteurs liés à la victoire", "Analyser les performances des équipes",
    "Construire des modèles prédictifs", "Comparer plusieurs algorithmes", "Identifier et améliorer le meilleur modèle"], 16)

# 3 ---------------------------------------------------------------- Dataset
s = new_slide("Le jeu de données", "NocturneBear/NBA-Data-2010-2024 (GitHub, licence MIT, source NBA.com)")
card(s, Inches(0.5), Inches(1.9), Inches(2.9), Inches(1.9), f"{S['dataset']['lignes_brutes']:,}".replace(",", " "), "lignes (1 ligne = 1 équipe dans 1 match)")
card(s, Inches(3.6), Inches(1.9), Inches(2.9), Inches(1.9), f"{S['dataset']['matchs']:,}".replace(",", " "), "matchs de saison régulière")
card(s, Inches(6.7), Inches(1.9), Inches(2.9), Inches(1.9), str(S["dataset"]["colonnes_brutes"]), "colonnes : 22 statistiques, 26 classements, identifiants")
card(s, Inches(9.8), Inches(1.9), Inches(3.0), Inches(1.9), "14", "saisons : 2010-11 → 2023-24", ORANGE)
bullets(s, Inches(0.5), Inches(4.15), Inches(12.3), Inches(2.8), [
    [("Statistiques par match : ", True), ("points, tirs (2 pts, 3 pts, lancers francs), rebonds, passes, interceptions, contres, pertes de balle, fautes, écart (+/-).", False)],
    [("Qualité : ", True), ("0 doublon, 2 lignes par match, une seule colonne incomplète (AVAILABLE_FLAG, 13 %, indicateur technique supprimé).", False)],
    [("Particularités réelles : ", True), ("saisons raccourcies (lock-out 2011-12, COVID 2019-21), changements de sigle (NJN→BKN, NOH→NOP).", False)],
], 16)

# 4 ---------------------------------------------------------------- Exploration
s = new_slide("Exploration : ce qui caractérise une victoire")
picture(s, "07_correlation_victoire", Inches(0.4), Inches(1.35), Inches(6.2), Inches(4.1))
picture(s, "04_avantage_domicile", Inches(6.8), Inches(1.35), Inches(6.2), Inches(4.1))
bullets(s, Inches(0.5), Inches(5.6), Inches(12.3), Inches(1.4), [
    [("Adresse au tir (r = 0,45), rebonds défensifs, passes : ", True), ("principaux facteurs de victoire, mais connus seulement après le match.", False)],
    [("Avantage du terrain : ", True), ("57,6 % de victoires à domicile, moins à huis clos (2020-21). Référence à battre ≈ 56 %.", False)],
], 15)

# 5 ---------------------------------------------------------------- Prétraitement
s = new_slide("Prétraitement et feature engineering sans fuite")
bullets(s, Inches(0.5), Inches(1.4), Inches(6.4), Inches(5.5), [
    [("Nettoyage : ", True), ("suppression des 26 colonnes *_RANK et de AVAILABLE_FLAG.", False)],
    [("Valeurs aberrantes conservées : ", True), ("prolongations, gros écarts, ce sont des matchs réels.", False)],
    [("Encodage : ", True), ("WL → 0/1 ; domicile / extérieur extrait de MATCHUP ; équipes repérées par TEAM_ID.", False)],
    [("Moyennes mobiles des matchs précédents : ", True), ("shift(1) puis moyenne, le match courant est exclu (vérifié automatiquement).", False)],
    [("Nouvelles variables : ", True), ("Elo avant le match, bilan de la saison, jours de repos, matchs consécutifs.", False)],
    [("Différences domicile − extérieur : ", True), ("neutralisent l'évolution du jeu (révolution du tir à 3 points).", False)],
], 15)
box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.2), Inches(1.5), Inches(5.6), Inches(2.4))
box.fill.solid(); box.fill.fore_color.rgb = RGBColor(0xFC, 0xE9, 0xD6); box.line.color.rgb = ORANGE; box.adjustments[0] = 0.06
text(s, Inches(7.45), Inches(1.6), Inches(5.1), Inches(2.2), [
    [("Pourquoi éviter la fuite de données ?", True)],
    [(f"Avec les statistiques du match lui-même, un arbre atteint {num(S['accuracy_avec_fuite'])} d'accuracy, mais ce score est inutilisable : ces données n'existent pas avant le match.", False)]],
    15, False, GREY)
box2 = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.2), Inches(4.15), Inches(5.6), Inches(2.6))
box2.fill.solid(); box2.fill.fore_color.rgb = LIGHT; box2.line.color.rgb = RGBColor(0xC9, 0xD3, 0xE0); box2.adjustments[0] = 0.06
text(s, Inches(7.45), Inches(4.25), Inches(5.1), Inches(2.4), [
    [("Découpage temporel", True)],
    [(f"Entraînement : 2010-11 → 2020-21 ({S['split']['n_train']:,} matchs)".replace(",", " "), False)],
    [(f"Validation : 2021-22 ({S['split']['n_val']:,})".replace(",", " "), False)],
    [(f"Test : 2022-23 et 2023-24 ({S['split']['n_test']:,})".replace(",", " "), False)],
    [("Réglages par validation glissante sur 4 saisons, sans mélange aléatoire.", False)]], 15, False, GREY)

# 6 ---------------------------------------------------------------- Comparaison des prétraitements
s = new_slide("Comparer les prétraitements", "Validation temporelle glissante (2018-19 → 2021-22) : le test n'est jamais utilisé")
picture(s, "09_normalisation", Inches(0.4), Inches(1.8), Inches(6.2), Inches(3.6))
picture(s, "10_fenetres", Inches(6.8), Inches(1.8), Inches(6.2), Inches(3.6))
bullets(s, Inches(0.5), Inches(5.55), Inches(12.3), Inches(1.5), [
    [("Normalisation : ", True), ("le K-NN fait mieux sans normalisation, car les variables de grande échelle sont aussi les plus informatives. La normalisation reste à tester, pas à appliquer par réflexe.", False)],
    [("Fenêtre : ", True), ("une moyenne sur 5 matchs est trop bruitée ; la moyenne sur la saison entière est retenue.", False)],
], 15)

# 7 ---------------------------------------------------------------- Algorithmes
s = new_slide("Algorithmes et protocole d'évaluation")
algos = [("Arbre de décision", "Règles lisibles (boîte blanche). Réglage : profondeur."),
         ("Random Forest", "Vote de 300 arbres. Réglage : profondeur, taille des feuilles."),
         ("K-NN", "Vote des k matchs les plus proches. Réglage : k, pondération, normalisation."),
         ("Régression logistique", "Référence linéaire probabiliste. Réglage : C.")]
for i, (n, d) in enumerate(algos):
    x = Inches(0.5 + i * 3.15)
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(1.5), Inches(2.95), Inches(2.3))
    b.fill.solid(); b.fill.fore_color.rgb = NAVY if i < 3 else GREY; b.line.fill.background(); b.adjustments[0] = 0.08
    text(s, x + Inches(0.15), Inches(1.6), Inches(2.65), Inches(0.6), n, 19, True, WHITE)
    text(s, x + Inches(0.15), Inches(2.25), Inches(2.65), Inches(1.5), d, 14, False, WHITE)
bullets(s, Inches(0.5), Inches(4.15), Inches(12.3), Inches(2.8), [
    [("Références : ", True), (f"« l'équipe à domicile gagne » ({num(base)}) et règle Elo sans apprentissage.", False)],
    [("Métriques : ", True), ("accuracy, taux d'erreur, précision, recall, F1-score, matrice de confusion, ROC AUC, IC 95 % par bootstrap.", False)],
    [("Itération 1 : ", True), ("paramètres par défaut, formes domicile / extérieur séparées sur 10 matchs.", False)],
    [("Itération 2 : ", True), ("meilleure fenêtre, différences, Elo, sélection de variables, hyperparamètres réglés.", False)],
], 16)

# 8 ---------------------------------------------------------------- Itération 1
s = new_slide("Itération 1 : modèles de base", "Test 2022-23 / 2023-24 : paramètres par défaut")
d = V1[["accuracy", "taux_erreur", "precision", "recall", "f1"]].map(num).reset_index()
d.columns = ["Modèle", "Accuracy", "Taux d'erreur", "Précision", "Recall", "F1"]
d["Modèle"] = d["Modèle"].replace({"Référence (domicile gagne)": "Référence (domicile)"})
table(s, d, Inches(0.5), Inches(1.85), Inches(7.8), size=14, first_col=Inches(2.5))
bullets(s, Inches(8.5), Inches(1.85), Inches(4.4), Inches(5), [
    [("Arbre non contraint : ", True), (f"30 niveaux, 2 204 feuilles, accuracy {num(V1.loc['Arbre de décision','accuracy'])}, sous la référence : sur-apprentissage.", False)],
    [("K-NN (k = 5) : ", True), ("décision instable, trop peu de voisins.", False)],
    [("Rég. logistique et Random Forest : ", True), ("seules à battre nettement la référence.", False)],
], 15)

# 9 ---------------------------------------------------------------- Itération 2
s = new_slide("Itération 2 : réglage de la complexité")
picture(s, "12_arbre_profondeur", Inches(0.4), Inches(1.3), Inches(6.2), Inches(3.9))
picture(s, "13_knn_k", Inches(6.8), Inches(1.3), Inches(6.2), Inches(3.9))
v2 = S["v2"]
bullets(s, Inches(0.5), Inches(5.35), Inches(12.3), Inches(1.6), [
    [("Arbre : ", True), (f"l'accuracy en validation chute au-delà de la profondeur 4 (sur-apprentissage) ; max_depth = {v2['best_depth']} retenu.", False)],
    [("K-NN : ", True), (f"il faut beaucoup de voisins ; k = {v2['best_k']}, pondération par la distance, sans normalisation.", False)],
    [("Variables : ", True), (f"{len(v2['variables'])} différences domicile − extérieur, dont l'Elo, après filtre de redondance (|r| > 0,85).", False)],
], 15)

# 10 ---------------------------------------------------------------- Résultats finaux
s = new_slide("Résultats finaux et comparaison", "Test : 2 300 matchs des saisons 2022-23 et 2023-24, jamais utilisés pour les réglages")
d = V2[["accuracy", "precision", "recall", "f1", "roc_auc"]].copy()
d.insert(1, "gain_v1", (V2["accuracy"] - V1["accuracy"]) * 100)
d = d.reset_index()
d.columns = ["Modèle", "Accuracy", "Gain vs V1", "Précision", "Recall", "F1", "AUC"]
for c in ["Accuracy", "Précision", "Recall", "F1", "AUC"]:
    d[c] = d[c].map(num)
d["Gain vs V1"] = d["Gain vs V1"].map(lambda v: f"{v:+.1f} pts".replace(".", ","))
hl = list(d["Modèle"]).index(best)
d["Modèle"] = d["Modèle"].replace({"Référence (domicile gagne)": "Référence (domicile)"})
table(s, d, Inches(0.4), Inches(1.8), Inches(7.6), row_h=Inches(0.4), size=13, highlight=hl, first_col=Inches(2.3))
picture(s, "19_intervalles_confiance", Inches(8.1), Inches(1.75), Inches(5.0), Inches(3.3))
elo = CI.loc["Règle Elo (sans apprentissage)", "accuracy"]
bullets(s, Inches(0.5), Inches(4.85), Inches(12.3), Inches(2.0), [
    [(f"Meilleur modèle : {best} ", True), (f"(accuracy {num(V2.loc[best,'accuracy'])}, F1 {num(V2.loc[best,'f1'])}) : +{(V2.loc[best,'accuracy']-base)*100:.1f} points au-dessus de la référence".replace(".", ",") + ".", False)],
    [("Écarts entre modèles non significatifs : ", True), ("les intervalles de confiance à 95 % se chevauchent (environ ±1,8 point).", False)],
    [("La règle Elo seule atteint ", True), (f"{num(elo)} : le niveau global des équipes porte l'essentiel du signal.", False)],
], 15)

# 11 ---------------------------------------------------------------- Interprétation
s = new_slide("Interprétation : facteurs de victoire")
picture(s, "17_importance_variables", Inches(0.4), Inches(1.35), Inches(5.7), Inches(5.55))
picture(s, "18_arbre_decision", Inches(6.2), Inches(1.4), Inches(6.8), Inches(3.0))
bullets(s, Inches(6.3), Inches(4.5), Inches(6.6), Inches(2.4), [
    [("Elo (niveau global) : ", True), ("variable la plus importante (19 %).", False)],
    [("Ensuite : ", True), ("points encaissés, adresse au tir, points marqués, rebonds défensifs, passes.", False)],
    [("Règle lisible : ", True), ("si l'équipe à domicile a plus de 224 points d'Elo d'avance, elle gagne dans 89 % des cas.", False)],
    [("Erreurs : ", True), ("surtout les surprises (le favori perd).", False)],
], 14)

# 12 ---------------------------------------------------------------- Conclusion
s = new_slide("Conclusion, limites et perspectives")
card(s, Inches(0.5), Inches(1.45), Inches(3.9), Inches(1.9), f"≈ {V2.loc[best,'accuracy']*100:.0f} %", "de matchs bien prédits avant le coup d'envoi")
card(s, Inches(4.7), Inches(1.45), Inches(3.9), Inches(1.9), f"+{(V2.loc[best,'accuracy']-base)*100:.1f} pts".replace(".", ","), "au-dessus de « l'équipe à domicile gagne »", ORANGE)
gains = ((V2["accuracy"] - V1["accuracy"]) * 100).drop(index="Référence (domicile gagne)")
card(s, Inches(8.9), Inches(1.45), Inches(3.9), Inches(1.9), f"+{gains.min():.0f} à +{gains.max():.0f} pts", "gagnés entre l'itération 1 et l'itération 2")
text(s, Inches(0.5), Inches(3.6), Inches(6), Inches(0.5), "Conclusions", 19, True, NAVY)
bullets(s, Inches(0.5), Inches(4.1), Inches(6.1), Inches(2.9), [
    "Oui, on peut prédire le vainqueur à partir des seuls matchs précédents.",
    "Le feature engineering sans fuite (Elo, saison entière, différences) est décisif.",
    "La validation temporelle évite les choix trompeurs.",
    "Les 4 algorithmes se valent (≈ 64 %) une fois réglés."], 15)
text(s, Inches(6.9), Inches(3.6), Inches(6), Inches(0.5), "Limites et perspectives", 19, True, NAVY)
bullets(s, Inches(6.9), Inches(4.1), Inches(6.0), Inches(2.9), [
    "Blessures, effectifs et cotes des bookmakers absents du dataset.",
    "Aléa sportif : plafond de prévisibilité autour de 65 %.",
    "Ajouter les box scores des joueurs (absences, minutes).",
    "Gradient boosting, probabilités calibrées, régression de l'écart."], 15)

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(OUT)
print("Présentation écrite :", OUT, "|", len(prs.slides), "diapositives")
