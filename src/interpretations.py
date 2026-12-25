# Interprétations rédigées à partir des résultats RÉELS de l'exécution du notebook
# (seed 42, données NocturneBear téléchargées le 25/12/2026). Elles sont insérées
# sous les cellules correspondantes par make_notebook.py.

INTERP = {
"describe": """
Une équipe marque en moyenne **106 points** par match (écart-type 13,6), avec **46 %** de réussite au tir et **35,6 %** à 3 points.
`PLUS_MINUS` est centré exactement sur 0 : chaque match produit un +x pour le gagnant et un −x pour le perdant.
`MIN` vaut 48 dans la grande majorité des cas ; les valeurs 53, 58, 63 et 68 correspondent à 1, 2, 3 ou 4 prolongations de 5 minutes.
Les échelles sont très différentes (pourcentages ≈ 0,4 contre des points ≈ 100) : il faudra en tenir compte pour les méthodes à base de distance (K-NN).
""",

"missing": """
Une seule colonne contient des valeurs manquantes : `AVAILABLE_FLAG` (4 454 valeurs, 13,4 %). C'est un indicateur technique de la source, sans signification sportive, et codé de façon incohérente (0, 1, 2).
**Décision :** suppression de la colonne, plutôt qu'une imputation. Toutes les statistiques sportives sont complètes, donc **aucune imputation n'est nécessaire** sur les données brutes.
""",

"duplicates": """
Il n'y a **aucun doublon**. Chaque match apparaît exactement deux fois (une ligne par équipe), avec toujours un vainqueur et un perdant, et des `PLUS_MINUS` opposés.
La cohérence interne du fichier est donc excellente. Le seul piège est le changement de sigle de deux franchises (New Jersey → Brooklyn, New Orleans Hornets → Pelicans). On identifie donc les équipes par `TEAM_ID`, qui reste stable, et non par leur sigle.
""",

"season_counts": """
Les saisons complètes comptent 1 230 matchs. Trois saisons sont raccourcies pour des raisons réelles : le **lock-out de 2011-12** (990 matchs), et la **COVID-19** en 2019-20 (1 059) et 2020-21 (1 080). En 2012-13, un match (Boston–Indiana) a été annulé.
Ces matchs manquants ne sont pas des erreurs : ces matchs n'ont jamais été joués. Il n'y a donc rien à imputer.
""",

"distributions": """
Les distributions sont proches de lois normales et peu asymétriques (|asymétrie| < 0,3). Les points et le pourcentage de réussite sont centrés et symétriques.
`FG3A` (tirs à 3 points tentés) est plus étalée, parce que le volume de tirs à 3 points a fortement évolué entre 2010 et 2024 (graphique suivant).
""",

"evolution": """
Le nombre de tirs à 3 points tentés par équipe a presque **doublé** (18,0 en 2010-11 contre 35,1 en 2023-24), et les points marqués sont passés de 99,6 à 114,2.
**Conséquence pour la modélisation :** les valeurs absolues d'une statistique ne sont pas comparables d'une époque à l'autre (non-stationnarité). C'est pourquoi on utilise des **différences entre les deux équipes d'un même match** (`DIFF_*`), qui restent comparables quelle que soit la saison.
""",

"home": """
L'équipe à domicile gagne **57,6 %** des matchs : c'est l'avantage du terrain. La référence naïve à battre est donc d'environ 56-58 %, et non 50 %.
L'avantage baisse nettement en 2019-20 et 2020-21 (54-55 %), quand les matchs se jouaient à huis clos ou dans la « bulle » d'Orlando. C'est un effet réel du public sur la performance.
""",

"outliers": """
La méthode IQR signale peu de valeurs atypiques (< 1,5 % pour la plupart des variables). Les taux plus élevés pour `STL` et `BLK` viennent de distributions discrètes et étroites. Pour `MIN` (5,8 %), ce sont les prolongations.
Ces valeurs sont **des matchs réels et plausibles** (176 points marqués lors d'un match très offensif, gros écarts, prolongations), pas des erreurs de saisie.
**Décision :** on les **conserve**. Les supprimer reviendrait à retirer des matchs réels, et les moyennes mobiles sur plusieurs matchs en atténuent déjà l'effet.
""",

"corr": """
Les fortes corrélations sont **mécaniques** : lancers francs réussis et tentés (r = 0,93), points et paniers réussis (0,86), rebonds défensifs et rebonds totaux (0,81), tirs à 3 points réussis et tentés (0,80).
Ces variables sont redondantes : on garde les pourcentages et les volumes tentés, et on retire `REB`, `FGM`, `FG3M` et `FTM`, qui se déduisent des autres. On limite ainsi la redondance (cours : réduction des données).
""",

"factors": """
Dans le match lui-même, la victoire est surtout liée à **l'adresse au tir** (`FG_PCT`, r = 0,45), aux **rebonds défensifs** (0,35), à l'adresse à 3 points (0,32) et aux **passes décisives** (0,30). Les **pertes de balle** (−0,10) et les **fautes** (−0,10) y sont liées négativement.
Les équipes gagnantes tirent à 48,5 % contre 43,5 % pour les perdantes, captent 3,9 rebonds défensifs de plus et font 3,2 passes décisives de plus.
Ce sont les facteurs **explicatifs** de la victoire. Mais ils ne sont connus qu'après le match : pour **prédire**, on utilisera leur **moyenne sur les matchs précédents**.
""",

"split": """
Chaque saison reste entière dans un seul ensemble, et l'ordre chronologique est respecté : entraînement, puis validation, puis test.
Le taux de victoire à domicile varie selon les périodes (58,2 % en entraînement, 56,0 % en test). Un modèle qui se contenterait de l'avantage du terrain obtiendrait 56,0 % sur le test : c'est la **référence à dépasser**.
""",

"scaling": """
Résultat contre-intuitif mais réel : sur les variables V1, le K-NN obtient sa meilleure accuracy **sans normalisation** (0,610), devant le min-max (0,604) et le z-score (0,603).
Explication : sans normalisation, les variables de grande échelle (points marqués et encaissés, écart moyen) dominent la distance. Or ce sont justement les variables les plus prédictives, ce qui revient à les pondérer implicitement. La normalisation donne au contraire le même poids à des variables peu informatives (fautes, lancers tentés).
Pour la régression logistique, la normalisation change peu l'accuracy mais elle est **nécessaire à la convergence** de l'optimiseur. Sans elle, on obtient un avertissement de non-convergence.
**Conclusion :** la normalisation n'est pas une règle automatique. Elle doit être **testée**, et c'est pourquoi on l'inclut dans la grille de réglage du K-NN (itération 2).
""",

"windows": """
Plus la fenêtre est longue, meilleure est la prédiction : on passe de 5 matchs (≈ 0,61-0,62) à la saison entière (≈ 0,64). Une moyenne sur 5 matchs est trop **bruitée** (adresse variable, adversaires plus ou moins forts), alors que la moyenne depuis le début de la saison reflète mieux le **niveau réel** de l'équipe.
La fenêtre « Saison entière » obtient la meilleure moyenne des deux modèles et elle est retenue pour l'itération 2.
""",

"selection": """
Le filtre de redondance supprime 3 variables très corrélées à l'Elo (|r| > 0,85) : l'écart moyen de points `R_PLUS_MINUS` et les deux taux de victoire. Elles contiennent la même information que l'Elo (le niveau global de l'équipe), qui est la variable la plus liée à la victoire (|r| = 0,35).
On obtient 19 variables, ce qui va dans le sens de la **concision** demandée par le cours, sans perte d'information notable (voir la comparaison des jeux de variables en section 5).
""",

"v1": """
**Itération 1 :** seuls la régression logistique (0,616) et la Random Forest (0,610) battent nettement la référence (0,560).
L'**arbre de décision par défaut** (0,531) est **moins bon que la référence**. Sans limite de profondeur, il atteint 30 niveaux et 2 204 feuilles : il a appris le bruit de l'entraînement par cœur (sur-apprentissage).
Le **K-NN par défaut** (k = 5, 0,567) souffre du même problème : avec seulement 5 voisins, la décision est très instable.
Ces constats orientent l'itération 2 : réglage de la complexité (profondeur, k), de meilleures variables et une fenêtre plus longue.
""",

"featuresets": """
Les variables de **différence** (`DIFF_*`) font aussi bien ou mieux que les variables domicile et extérieur séparées, avec moins de variables (19-22 contre 34). Le modèle n'a plus à apprendre lui-même qu'il faut comparer les deux équipes.
Retirer les 3 variables redondantes ne change pas la régression logistique (0,648 dans les deux cas) et coûte moins de 0,1 point à la Random Forest (0,6452 contre 0,6457), ce qui reste dans la marge de bruit. On garde le jeu réduit, plus **concis** et plus facile à interpréter.
""",

"dt_curve": """
La courbe montre clairement le **sur-apprentissage** : l'accuracy en entraînement augmente continûment avec la profondeur (0,65 à 0,74), alors que l'accuracy en validation plafonne vers 0,64 pour une profondeur de 1 à 4, puis **chute** (≈ 0,59 au-delà de 10).
Avec la profondeur 4 retenue, on obtient un arbre simple, lisible et qui généralise bien.
""",

"knn_curve": """
Le K-NN a besoin d'un **grand nombre de voisins** : l'accuracy passe de 0,57 (k = 1) à environ 0,645 (k ≈ 400-600). L'issue d'un match est très bruitée, et seule une moyenne sur beaucoup de matchs similaires donne une estimation fiable de la probabilité de victoire.
On retrouve le constat de la section 3.7 : **sans normalisation**, le K-NN fait légèrement mieux, car les variables de grande échelle (Elo, points) sont aussi les plus informatives.
Configuration retenue : k = 601, pondération par la distance, sans normalisation.
""",

"v2": """
**Itération 2 :** tous les modèles atteignent 0,637 à 0,648 d'accuracy, soit **+7,7 à +8,8 points** au-dessus de la référence.
La **régression logistique** est la meilleure (accuracy 0,648, F1 0,723, AUC 0,697). Viennent ensuite la Random Forest (0,645), le K-NN (0,638) et l'arbre de décision (0,637).
Le *recall* élevé (≈ 0,78-0,82) contre une précision d'environ 0,65 montre que les modèles prédisent souvent une victoire à domicile : c'est l'avantage du terrain appris par les modèles.
""",

"v1v2": """
Les améliorations de l'itération 2 profitent à tous les modèles. Les gains les plus importants concernent les modèles les plus sensibles au réglage de leur complexité : l'**arbre de décision gagne 10,7 points** (0,531 → 0,637) et le **K-NN 7,1 points** (0,567 → 0,638).
La régression logistique (+3,3) et la Random Forest (+3,5) progressent surtout grâce aux nouvelles variables (Elo, différences, fenêtre sur la saison entière).
""",

"ci": """
Les intervalles de confiance à 95 % des quatre modèles **se chevauchent largement** (environ ±1,8 point) : l'écart entre la régression logistique (0,648) et les autres modèles (0,637-0,645) **n'est pas statistiquement significatif** sur 2 300 matchs.
En revanche, tous les modèles sont **significativement meilleurs que la référence** « domicile gagne » (0,560, intervalle 0,541-0,580).
La **règle Elo**, sans aucun apprentissage, atteint déjà 0,634. L'essentiel du pouvoir prédictif vient donc du **niveau global des équipes**. Les statistiques détaillées n'apportent qu'un gain modeste, de l'ordre de 0,5 à 1,5 point.
""",

"confusion": """
Les quatre matrices ont la même structure : la plupart des victoires à domicile sont bien détectées (≈ 1 000 vrais positifs sur 1 289), mais **plus de la moitié des défaites à domicile sont mal classées** (544 à 574 faux positifs sur 1 011).
Les **surprises**, quand une équipe favorite perd, sont la principale source d'erreur. Elles dépendent d'informations absentes du dataset : blessures, joueurs mis au repos, forme du jour.
""",

"robust": """
Le classement des modèles est **stable sur les deux saisons de test**. Ils sont tous meilleurs en 2023-24 (0,648-0,662) qu'en 2022-23 (0,626-0,634).
La référence, elle, fait l'inverse (0,580 puis 0,541) : l'avantage du terrain a été plus faible en 2023-24, mais les modèles fondés sur la forme des équipes n'en ont pas souffert. C'est un signe de **robustesse**, une des qualités attendues d'un modèle selon le cours.
""",

"importance": """
Dans la Random Forest, l'**Elo** est de loin la variable la plus importante (29,5 %). Suivent les points encaissés (10,0 %), l'adresse au tir (8,9 %) et les points marqués (8,8 %).
Le repos et les matchs consécutifs comptent peu (< 1 %).
L'arbre de profondeur 3 n'utilise **que** la différence d'Elo (notée « ELO », équipe à domicile moins équipe à l'extérieur). Ses règles se lisent directement : quand l'équipe à domicile a plus de 3 points d'Elo d'avance, elle gagne dans 73 % des cas. Quand elle a plus de 224 points d'avance, elle gagne dans 89 % des cas.
Cet arbre très simple obtient 0,637 sur le test, autant que l'arbre de profondeur 4. Il illustre bien le compromis entre précision et **concision** du cours.
""",

"leak": """
Avec les statistiques **du match lui-même**, le même arbre atteint 0,83 d'accuracy, contre 0,64 sans fuite. Ce score est **trompeur** : il décrit le match après coup (l'équipe la plus adroite gagne), mais il ne permet **aucune prédiction**, puisque ces statistiques n'existent pas avant le coup d'envoi.
Cette comparaison justifie toute la démarche : un score réaliste d'environ 64 % vaut mieux qu'un score de 83 % obtenu par fuite de données.
""",

"conclusion": """
**Réponse à la problématique.** Oui, on peut prédire le vainqueur d'un match NBA à partir des seules performances des matchs précédents, avec une **accuracy d'environ 64-65 %** sur deux saisons jamais vues (2022-23 et 2023-24). C'est significativement mieux que la référence « l'équipe à domicile gagne » (56,0 %).

**Ce qui a fonctionné**
- Le **feature engineering sans fuite** : moyennes cumulées depuis le début de la saison, **Elo** et différences entre les deux équipes.
- Le **réglage de la complexité** des modèles par validation temporelle glissante : de +3 à +11 points selon le modèle entre l'itération 1 et l'itération 2.
- La **régression logistique** obtient le meilleur score (accuracy 0,648, F1 0,723, AUC 0,697). Les trois algorithmes du cours (arbre de décision, Random Forest, K-NN) arrivent juste derrière (0,637-0,645), et l'écart n'est pas statistiquement significatif.

**Facteurs de victoire.** Le niveau global de l'équipe (Elo, écart de points moyen) domine. Viennent ensuite l'adresse au tir, les points encaissés (défense), les rebonds défensifs et les passes décisives.

**Limites.** Le dataset ne contient ni les blessures, ni les effectifs, ni les cotes des bookmakers. Une part importante de l'aléa sportif reste donc imprévisible, ce qui explique le plafond d'environ 65 %.

**Perspectives.** Données de joueurs (absences, minutes jouées), plus de saisons, modèles probabilistes calibrés et gradient boosting.
""",
}
