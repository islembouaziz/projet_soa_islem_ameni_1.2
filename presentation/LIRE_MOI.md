# HouseIQ — Présentation SOA en français

Ouvrir **HouseIQ_SOA_5min_FR.pptx** dans Microsoft PowerPoint et lancer le diaporama avec **F5**. Le fichier fonctionne hors ligne et ne contient aucune macro.

- 9 diapositives, format 16:9, durée orale cible : 5 minutes.
- Transitions en fondu entre les diapositives.
- Diapositive 4 : **huit clics** révèlent progressivement le WSDL, l’annuaire simulé, le client, la requête SOAP, REST, le modèle, la réponse, puis le navigateur.
- Au début de cette animation, seul le serveur est présent dans le schéma.
- Diapositive 5 : conception complète, également disponible en image PNG et SVG.
- Notes du présentateur intégrées au PowerPoint ; texte également disponible dans `NOTES_ORALES_FR.md`.

| Fichier | Usage |
| --- | --- |
| `HouseIQ_SOA_5min_FR.pptx` | Support principal avec animations natives et formes modifiables. |
| `HouseIQ_SOA_5min_FR.pdf` | Copie statique pour lecture ou impression. |
| `conception-houseiq.png` | Image de conception en 3 200 × 1 800 pixels. |
| `conception-houseiq.svg` | Même conception en format vectoriel. |
| `apercu-diaporama.png` | Vue d’ensemble des neuf diapositives. |
| `NOTES_ORALES_FR.md` | Texte oral et indications de clics. |
| `SOURCES.md` | Correspondance avec les PDF du cours et le code. |
| `../analysis/ANALYSE_CODE_FR.md` | Problèmes repérés, preuves et corrections conseillées. |

## Rythme conseillé

| Diapositive | Sujet | Durée |
| --- | --- | --- |
| 1 | Introduction | 15 s |
| 2 | Contexte | 30 s |
| 3 | Fondements SOA | 30 s |
| 4 | Construction animée | 90 s |
| 5 | Conception complète | 35 s |
| 6 | Messages SOAP et JSON | 40 s |
| 7 | Vérification et limites | 30 s |
| 8 | Conclusion | 25 s |
| 9 | Merci pour votre attention | 5 s |

Le serveur SOAP constitue le point de départ de **l’explication**. Pour une démonstration réelle de prédiction, démarrer REST et charger le modèle avant les appels SOAP : Java en dépend. La publication du WSDL peut fonctionner sans REST.

Les animations sont inscrites dans le format PowerPoint, pas simulées par une succession d’images. L’aperçu PDF est statique. Les visualiseurs autres que PowerPoint peuvent interpréter les animations différemment. PowerPoint n’étant pas installé dans l’environnement de création, la lecture du diaporama dans PowerPoint n’a pas pu être contrôlée ; la structure OOXML, les cibles d’animation et les aperçus vectoriels ont été vérifiés.

## Regénérer les livrables

Depuis la racine du projet, avec les dépendances Python de génération installées :

```powershell
.\.tools-venv\Scripts\python.exe -X utf8 scripts/build_presentation.py
.\.tools-venv\Scripts\python.exe -X utf8 scripts/render_presentation.py
```

Le second script utilise Chromium déjà présent sur cette machine. Son chemin peut être ajusté dans `scripts/render_presentation.py`. Le code de l’application et les modèles préexistants n’ont pas été modifiés.
