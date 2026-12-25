# 🏀 Basketball Data Mining – Prédiction des matchs NBA

Projet universitaire de **Data Mining** (thème « Sport et performance ») : prédire la victoire ou la défaite d'une équipe NBA **avant le match**, à partir uniquement de ses performances lors des matchs précédents.

Le projet couvre toute la chaîne : observation des données, prétraitement, comparaison de méthodes, apprentissage supervisé, évaluation et amélioration par itérations. Tous les résultats présentés ici proviennent de l'exécution réelle du notebook.

**Livrables :**

| Livrable | Fichier |
|---|---|
| Notebook exécuté (avec sorties) | [`notebooks/basketball_data_mining.ipynb`](notebooks/basketball_data_mining.ipynb) |
| Rapport académique (PDF, 21 pages) | [`reports/rapport_projet.pdf`](reports/rapport_projet.pdf) |
| Présentation (PowerPoint, 12 diapositives) | [`presentation/presentation_basketball.pptx`](presentation/presentation_basketball.pptx) |
| Graphiques (19 PNG) | [`results/figures/`](results/figures/) |
| Métriques (CSV / JSON) | [`results/metrics/`](results/metrics/) |

---

## 1. Contexte et problématique

En NBA, l'issue d'un match dépend de la forme des équipes, de leur niveau général, de l'avantage du terrain et de la fatigue. Ces facteurs se lisent en partie dans les statistiques des matchs passés.

**Problématique :** peut-on prédire la victoire ou la défaite d'une équipe NBA à partir de ses performances lors des matchs précédents ?

Il s'agit d'un **apprentissage supervisé (classification binaire)**. La cible est `WL`, recodée en `HOME_WIN` : 1 si l'équipe à domicile gagne, 0 sinon.

## 2. Objectifs

1. Observer un jeu de données sportif réel et identifier les prétraitements nécessaires.
2. Construire des variables **sans fuite de données** (seuls les matchs antérieurs sont utilisés).
3. Appliquer et comparer plusieurs méthodes de prétraitement (normalisation, fenêtres temporelles, sélection de variables).
4. Entraîner, tester et comparer plusieurs algorithmes de classification.
5. Améliorer les modèles par itérations et mesurer le gain obtenu.

## 3. Dataset

- **Source :** dépôt GitHub [NocturneBear/NBA-Data-2010-2024](https://github.com/NocturneBear/NBA-Data-2010-2024) (V. Korolyk), données issues de [NBA.com](https://www.nba.com/stats).
- **Licence :** MIT. Le texte de la licence et le README d'origine sont conservés dans [`data/raw/`](data/raw/).
- **Fichier utilisé :** `regular_season_totals_2010_2024.csv` : 33 316 lignes × 57 colonnes, soit une ligne par équipe et par match, pour **16 658 matchs** de saison régulière de 2010-11 à 2023-24.
- Le fichier des playoffs (`play_off_totals_2010_2024.csv`) est fourni mais non utilisé : les matchs de playoffs suivent une dynamique différente (séries, adversaire unique). La justification figure dans le rapport.

## 4. Méthodologie

### Découpage chronologique (aucun mélange aléatoire)

| Ensemble | Saisons | Matchs |
|---|---|---|
| Entraînement | 2010-11 → 2020-21 | 12 097 |
| Validation | 2021-22 | 1 152 |
| Test (utilisé une seule fois) | 2022-23 et 2023-24 | 2 300 |

Les choix de prétraitement et d'hyperparamètres sont faits par **validation temporelle glissante** sur 2018-19 → 2021-22 : pour chaque saison, on entraîne sur toutes les saisons antérieures.

### Prétraitement

- **Observation :** types, valeurs manquantes, doublons, valeurs aberrantes (boîtes à moustaches), distributions et corrélations.
- **Nettoyage :** reconstruction d'une ligne par match (domicile / extérieur), contrôle de cohérence des scores.
- **Variables sans fuite :** moyennes glissantes des matchs *précédents* (`shift(1)`), vérifiées automatiquement dans le notebook ; écarts domicile − extérieur ; classement **Elo** calculé séquentiellement (valeur d'avant le match, K = 20, avantage du terrain = 100) ; jours de repos et matchs consécutifs (*back-to-back*).
- **Méthodes comparées :**
  - normalisation : aucune / min-max / z-score ;
  - fenêtre glissante : 5 / 10 / 20 matchs / saison entière ;
  - jeux de variables : sélection selon l'importance (19 variables retenues en itération 2).
- Les matchs de début de saison avec moins de 5 matchs d'historique sont exclus (15 549 matchs modélisés en itération 2).

### Algorithmes utilisés

- Arbre de décision
- Random Forest
- K plus proches voisins (K-NN)
- Régression logistique

Deux **références** sans apprentissage servent de point de comparaison : « l'équipe à domicile gagne toujours » et une règle Elo (« l'équipe la mieux classée gagne »).

### Itérations

- **Itération 1 :** fenêtre de 10 matchs, 34 variables, paramètres par défaut.
- **Itération 2 :** fenêtre « saison entière » + Elo, 19 variables sélectionnées, hyperparamètres réglés par validation glissante (arbre : profondeur 4 ; K-NN : k = 601, pondération par distance ; Random Forest : `min_samples_leaf = 10` ; régression logistique : C = 0,001).

## 5. Résultats

Évaluation finale sur l'ensemble de test (saisons 2022-23 et 2023-24, 2 300 matchs). Source : [`results/metrics/resultats_v2.csv`](results/metrics/resultats_v2.csv).

| Modèle (itération 2) | Accuracy | Taux d'erreur | Précision | Recall | F1 | ROC AUC |
|---|---|---|---|---|---|---|
| Référence (domicile gagne) | 0,560 | 0,440 | 0,560 | 1,000 | 0,718 | 0,500 |
| **Régression logistique** | **0,648** | **0,352** | 0,647 | 0,818 | **0,723** | **0,697** |
| Random Forest | 0,640 | 0,360 | **0,649** | 0,780 | 0,709 | 0,686 |
| K-NN | 0,638 | 0,362 | 0,645 | 0,789 | 0,710 | 0,687 |
| Arbre de décision | 0,637 | 0,363 | 0,644 | 0,791 | 0,710 | 0,683 |

### Gain de l'itération 1 à l'itération 2 (accuracy sur le test)

| Modèle | Itération 1 | Itération 2 | Gain |
|---|---|---|---|
| Régression logistique | 0,616 | 0,648 | +3,3 pts |
| Random Forest | 0,610 | 0,640 | +3,1 pts |
| K-NN | 0,567 | 0,638 | +7,1 pts |
| Arbre de décision | 0,531 | 0,637 | +10,7 pts |

### Intervalles de confiance à 95 % (bootstrap)

| Modèle | Accuracy | IC 95 % |
|---|---|---|
| Référence (domicile gagne) | 0,560 | [0,541 ; 0,580] |
| Règle Elo (sans apprentissage) | 0,634 | [0,616 ; 0,653] |
| Arbre de décision | 0,637 | [0,619 ; 0,656] |
| K-NN | 0,638 | [0,620 ; 0,658] |
| Random Forest | 0,640 | [0,622 ; 0,660] |
| Régression logistique | 0,648 | [0,630 ; 0,667] |

### Interprétation

- Tous les modèles battent nettement la référence « domicile gagne » (+7,7 à +8,8 points d'accuracy).
- Les écarts entre les quatre modèles finaux **ne sont pas significatifs** : leurs intervalles de confiance se chevauchent (marge d'environ ±1,8 point). Ils restent aussi proches de la règle Elo seule, qui résume déjà l'essentiel de l'information.
- À titre de contre-exemple, un arbre entraîné sur les statistiques du match lui-même (fuite de données) atteint 0,832. Ce score est inutilisable en pratique, car ces statistiques ne sont connues qu'après le match.

## 6. Installation

Prérequis : Python 3.12 (testé avec 3.12.0).

```bash
git clone https://github.com/soukainahabet/Basketball-DataMining.git
cd Basketball-DataMining
python -m venv .venv
```

Windows (PowerShell) :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Linux / macOS :

```bash
.venv/bin/python -m pip install -r requirements.txt
```

## 7. Exécution

Les données sont déjà présentes dans `data/`. Les commandes ci-dessous sont données pour Windows ; sous Linux ou macOS, remplacez `.\.venv\Scripts\` par `.venv/bin/` et `\` par `/` dans les chemins.

```powershell
# 1. Générer puis exécuter le notebook (environ 3 minutes) : produit les figures et les métriques
.\.venv\Scripts\python.exe src\make_notebook.py
.\.venv\Scripts\jupyter.exe nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=3000 notebooks\basketball_data_mining.ipynb

# 2. Générer le rapport PDF et la présentation à partir des résultats
.\.venv\Scripts\python.exe src\build_report.py
.\.venv\Scripts\python.exe src\build_presentation.py
```

- Pour ouvrir le notebook de manière interactive : `pip install jupyterlab`, puis `jupyter lab`.
- (Optionnel) Re-télécharger les données brutes : `https://raw.githubusercontent.com/NocturneBear/NBA-Data-2010-2024/main/regular_season_totals_2010_2024.csv`.
- La graine aléatoire est fixée (`SEED = 42`) : deux exécutions successives du notebook donnent des sorties identiques.
- Le rapport utilise la police Arial si elle est présente, et Helvetica sinon.

## 8. Exécution sur Kaggle

Le notebook détecte automatiquement Kaggle (présence de `/kaggle/input`). Il lit alors le CSV et `features.py` dans le Dataset ajouté en entrée, et écrit ses résultats dans `/kaggle/working/results/`. Aucun accès Internet ni GPU n'est nécessaire, et aucune installation de paquet n'est requise : numpy, pandas, scikit-learn, matplotlib et seaborn sont préinstallés sur Kaggle.

**Dataset Kaggle requis :** il doit contenir trois fichiers, tous présents dans ce dépôt :
- `regular_season_totals_2010_2024.csv`, pris dans [`data/raw/`](data/raw/) (données brutes) ;
- `features.py`, pris dans [`src/`](src/) ;
- `SOURCE_LICENSE`, pris dans [`data/raw/`](data/raw/) (licence MIT des données).

Ces trois fichiers sont préparés localement, dans un dossier non versionné, puis déposés manuellement sur Kaggle (**Create → New Dataset**). Ce Dataset doit être public pour que d'autres utilisateurs puissent l'ajouter en entrée.

**Procédure :**
1. Sur [kaggle.com](https://www.kaggle.com), cliquez sur **Create → New Notebook**.
2. Menu **File → Import Notebook** : importez `notebooks/basketball_data_mining.ipynb`, soit en déposant le fichier, soit avec son lien GitHub.
3. Dans le panneau de droite, cliquez sur **Add Input**, puis recherchez et ajoutez le Dataset contenant les trois fichiers ci-dessus.
4. Dans **Settings**, choisissez **Accelerator : None**. Internet peut rester désactivé.
5. Cliquez sur **Run All** (environ 5 à 10 minutes).
6. Vérifications :
   - la cellule 2 affiche `Environnement : Kaggle` ;
   - la dernière cellule de code indique 19 figures ;
   - les fichiers produits sont visibles dans l'onglet **Output**.

Si le Dataset n'a pas été ajouté, la cellule 2 s'arrête avec un message explicite (« Ajoutez en entrée (Add Input) le Dataset… »).

Les versions des bibliothèques installées sur Kaggle peuvent différer de celles de `requirements.txt`. Certains scores peuvent alors varier de quelques millièmes par rapport aux résultats publiés.

## 9. Structure du projet

```
Basketball-DataMining/
├── data/
│   ├── raw/                     # CSV d'origine + licence MIT et README de la source
│   └── processed/               # données nettoyées et tables de variables
├── notebooks/
│   └── basketball_data_mining.ipynb   # notebook principal (exécuté, avec sorties)
├── src/
│   ├── features.py              # nettoyage, moyennes glissantes sans fuite, Elo, découpage
│   ├── make_notebook.py         # génère le notebook
│   ├── interpretations.py       # interprétations rédigées à partir des résultats réels
│   ├── build_report.py          # génère le rapport PDF
│   └── build_presentation.py    # génère la présentation PowerPoint
├── results/
│   ├── figures/                 # 19 graphiques (PNG)
│   └── metrics/                 # métriques (CSV / JSON), dont summary.json
├── reports/rapport_projet.pdf   # rapport académique
├── presentation/presentation_basketball.pptx
├── requirements.txt
└── README.md
```

### Correspondance avec les consignes

| Consigne | Section du notebook |
|---|---|
| 1. Jeu de données sportif réel et objectifs | §1 |
| 2. Observer les données, interpréter les prétraitements possibles | §2 |
| 3. Appliquer les prétraitements et comparer plusieurs méthodes | §3 |
| 4. Initialiser et appliquer des algorithmes de ML | §4 |
| 5. Tester et comparer plusieurs algorithmes | §4 à §6 |
| 6. Évaluer et itérer pour améliorer | §5 et §6.1 |

## 10. Limites de l'étude

- Le dataset ne contient ni les blessures, ni la composition des effectifs, ni les cotes des bookmakers : une part importante de l'incertitude d'un match reste inaccessible.
- Les matchs de début de saison (moins de 5 matchs d'historique) sont exclus.
- Les paramètres Elo sont fixés a priori (K = 20, avantage du terrain = 100), d'après FiveThirtyEight, sans réglage.
- Le test porte sur deux saisons seulement ; les modèles finaux ne se distinguent pas de manière statistiquement significative.
- Seule la saison régulière est modélisée ; les playoffs ne sont pas traités.

## 11. Licence et références

- **Données :** © 2024 Vitalii Korolyk, [NocturneBear/NBA-Data-2010-2024](https://github.com/NocturneBear/NBA-Data-2010-2024), licence MIT (voir [`data/raw/SOURCE_LICENSE`](data/raw/SOURCE_LICENSE)). Statistiques d'origine : [NBA.com](https://www.nba.com/stats).
- **Méthode Elo :** FiveThirtyEight, [*How We Calculate NBA Elo Ratings*](https://fivethirtyeight.com/features/how-we-calculate-nba-elo-ratings/).
- **Bibliothèques :** pandas, NumPy, scikit-learn, matplotlib, seaborn, Jupyter, python-pptx, ReportLab.
- Projet réalisé dans le cadre du cours de Data Mining (classification, prétraitement, évaluation). Le support de cours n'est pas redistribué dans ce dépôt.
