# Analyse du projet HouseIQ — SOA

**L’architecture SOAP Java → REST Python → Random Forest est cohérente, mais le projet livré n’est pas prêt pour une démonstration complète sans corrections.** La compilation Java et la publication du contrat fonctionnent. Les tests SOAP de prédiction échouent réellement, et les artefacts Python ont une dépendance absente de la liste fournie.

Analyse du 19 novembre 2026. Le code applicatif, les données et les modèles existants n’ont pas été modifiés. Les fichiers ajoutés dans `analysis/` et `scripts/` servent à documenter et reproduire les observations ; `.tools-venv/` est un environnement distinct de l’ancien `.venv/`.

## Problèmes confirmés

### 1. Priorité haute — Le test SOAP utilise un contrat différent de celui du serveur

**Emplacements :** `test-client/test_soa.py:129`, `soap-service/src/main/webapp/WEB-INF/HousePriceService.wsdl:80`, `soap-service/src/main/java/com/houseiq/ws/HousePriceServer.java:35`.

Le serveur appelle `Endpoint.publish(...)` : JAX-WS génère le contrat depuis les annotations Java. Le WSDL statique présent dans `WEB-INF` n’est pas utilisé par cette publication. Il décrit directement l’élément `tns:houseFeatures`, tandis que le contrat réellement publié attend l’opération **`tns:predictPrice` contenant un paramètre local `houseFeatures`**.

La requête construite par le test existant renvoie **HTTP 500**, avec la faute :

```text
Méthode de répartition introuvable pour {http://ws.houseiq.com/}houseFeatures
```

Avec le bon élément d’opération, la répartition fonctionne : le serveur entre dans l’implémentation Java et tente l’appel REST. Lors de ce test isolé, aucun serveur REST réseau n’était démarré ; l’échec suivant est donc « Connection refused », ce qui ne constitue pas une prédiction réussie.

**Correction conseillée :** prendre le WSDL réellement publié comme référence, aligner ou régénérer le fichier statique, puis générer les requêtes à partir du contrat. Les valeurs `soapAction` du WSDL statique diffèrent aussi de celles du contrat généré ; dans l’essai effectué, le statut SOAP reste toutefois accepté, donc le défaut bloquant démontré est l’élément du corps de la prédiction.

Structure abrégée attendue :

```xml
<soap:Body xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"
           xmlns:tns="http://ws.houseiq.com/">
  <tns:predictPrice>
    <houseFeatures>
      <!-- propriétés dans l’ordre défini par le XSD généré -->
    </houseFeatures>
  </tns:predictPrice>
</soap:Body>
```

**Preuves :** [WSDL généré](evidence/generated.wsdl), [XSD généré](evidence/generated.xsd), [faute du test existant](evidence/original_predict.xml), [requête corrigée jusqu’à l’appel REST](evidence/contract_predict.xml).

### 2. Priorité haute — Une dépendance manquante bloque les prédictions REST

**Emplacements :** `rest-service/main.py:97`, `rest-service/main.py:108`, `rest-service/requirements.txt`.

Le fichier `training_data.pkl` fourni nécessite **`pyarrow`**, absent de `requirements.txt`. Dans l’environnement de vérification, le pipeline et les colonnes se chargent, puis la lecture des données échoue avec `No module named 'pyarrow'`. Le bloc `except` remet alors aussi `pipeline = None`, bien que ce pipeline ait déjà été chargé.

Conséquences mesurées : `POST /predict` renvoie **503**, et `GET /stats` renvoie **503**. Une panne des données nécessaires aux statistiques désactive donc aussi l’inférence.

**Correction conseillée :** rendre les dépendances de sérialisation explicites ou reconstituer les données statistiques depuis le CSV ; séparer le chargement du modèle des données auxiliaires. Figer les versions utilisées pour entraîner et servir les artefacts, puis réentraîner si nécessaire dans l’environnement retenu.

Le modèle contient des objets scikit-learn **1.9.0**. L’environnement Python 3.10 utilisé pour l’analyse a installé scikit-learn **1.7.2** et émet des avertissements de compatibilité. Le chargement du pipeline seul a réussi ; cela **ne prouve pas** la validité de ses prédictions avec cette autre version. Les attributs lus confirment 510 arbres et une profondeur maximale de 30.

**Preuves :** [journal REST et réponses](evidence/runtime.json), [métadonnées du modèle](evidence/model-metadata.json).

### 3. Priorité moyenne — Les tests affichent un succès même après une faute SOAP

**Emplacements :** `test-client/test_soa.py:190`, `test-client/test_soa.py:215`, `test-client/test_soa.py:330`.

Les fonctions SOAP appellent `ok(...)` après la réception HTTP, sans vérifier le code d’erreur ni la présence de `SOAP Fault`. Le test original de prédiction a ainsi affiché **`[✓] HTTP 500 — Réponse SOAP reçue`**. Les exceptions sont capturées et seulement affichées ; le programme n’agrège pas les échecs et termine par un message positif.

**Correction conseillée :** vérifier le statut HTTP, rechercher explicitement une faute SOAP et vérifier le champ de résultat. Terminer avec un code non nul si un cas échoue. Un simple retour HTTP, ou un XML bien formé, ne suffit pas à valider le métier.

**Preuve :** champ `original_test_console` de [runtime.json](evidence/runtime.json).

### 4. Priorité moyenne — Le statut masque l’indisponibilité du modèle

**Emplacements :** `rest-service/main.py:274`, `soap-service/src/main/java/com/houseiq/ws/HousePriceServiceImpl.java:67`.

Après l’échec de chargement confirmé au point 2, `GET /` répond **200** avec « HouseIQ REST Service is running », alors que `/predict` répond **503**. La méthode SOAP `getStatus()` considère REST comme `UP` dès que cette URL répond correctement ; elle ne vérifie pas la disponibilité du modèle.

**Correction conseillée :** distinguer la présence du processus d’un état « prêt pour la prédiction ». Exposer la disponibilité effective des artefacts et faire utiliser ce signal au statut SOAP.

**Preuve :** comparaison de `rest.GET /`, `rest.POST /predict` et `no_model_health` dans [runtime.json](evidence/runtime.json).

### 5. Priorité moyenne — Le JSON Java est construit et analysé manuellement

**Emplacements :** `soap-service/src/main/java/com/houseiq/ws/HousePriceServiceImpl.java:100` et `:183`.

Les chaînes sont concaténées sans échappement. Un quartier contenant `A"B` produit `"Neighborhood":"A"B"`, qui n’est pas un JSON valide. Le parseur numérique est également incomplet : `{"predicted_price":1.85e5}` retourne **1.85** au lieu de **185000**, et un espace avant le deux-points rend la clé introuvable.

Ces défauts ont été reproduits en invoquant les méthodes existantes par réflexion, sans modifier la classe. L’écriture JSON actuelle de FastAPI masque certains de ces cas, mais une évolution du formatage ou une entrée contenant un guillemet suffit à exposer le problème.

**Correction conseillée :** utiliser une bibliothèque JSON, comme Jackson ou JSON-B, avec un objet de requête et un objet de réponse typés.

**Preuves :** [JsonProbe.java](JsonProbe.java), [sortie du test](evidence/json-probe.txt).

### 6. Priorité moyenne — Des caractéristiques incohérentes sont acceptées

**Emplacements :** `rest-service/main.py:128`, `rest-service/main.py:132`, `rest-service/main.py:236`, `web/index.html:597`.

Le modèle Pydantic accepte `FirstFlrSF=-20`, `SecondFlrSF=-10`, `YearBuilt=2020` et `YrSold=2006`. Cela produit un âge de **−14 ans**. L’interface web fixe d’ailleurs `YrSold` à 2010 tout en laissant choisir une année de construction plus récente.

Les surfaces d’étage peuvent aussi contredire `GrLivArea` : les valeurs entrent séparément dans le modèle, tandis que `TotalSF` est calculée avec `TotalBsmtSF + GrLivArea`. Sans règle de cohérence, un seul bien peut donc avoir plusieurs descriptions incompatibles.

**Correction conseillée :** borner les surfaces, vérifier `YrSold >= YearBuilt`, définir la relation entre les étages et la surface totale, et utiliser la même préparation des variables pour l’entraînement et le service. Définir également une règle explicite pour les années hors du domaine des données historiques.

**Preuve :** champ `invalid_features_accepted` de [runtime.json](evidence/runtime.json). L’acceptation est vérifiée au niveau de la validation, sans prétendre avoir exécuté une prédiction sur ces entrées.

### 7. Priorité moyenne — La « confiance du modèle » affichée n’est pas mesurée

**Emplacements :** `web/index.html:464`, `web/index.html:644`.

La barre « Model Confidence » est calculée à partir du prix : `55 + (prix / 500000) × 40`, borné entre 55 et 95. Une maison plus chère obtient donc mécaniquement une confiance supérieure. Le calcul ne mesure ni l’erreur, ni l’incertitude, ni l’écart entre les arbres.

**Correction conseillée :** supprimer ou renommer cet indicateur. N’afficher une confiance ou un intervalle de prédiction qu’après une méthode d’évaluation appropriée sur des données de validation.

**Preuve :** lecture directe de la formule dans le code de l’interface ; aucun score de confiance n’a été inventé pour la présentation.

## Démarrage et reproductibilité sur cette machine

- `.venv/pyvenv.cfg` référence l’ancien chemin `C:\Users\Islem\miniconda3\envs\soa`. Son exécutable échoue ici. Il faut recréer cet environnement, pas déplacer un environnement virtuel d’une machine à l’autre.
- Le `java` par défaut pointe vers Java 8 alors que le POM exige Java 17. JDK 17 est installé ; il a été sélectionné explicitement pour les vérifications.
- Maven n’est pas disponible dans le `PATH`. Les six sources Java ont été compilées avec `javac` 17, en réutilisant les dépendances du JAR déjà présent. **Un build Maven complet n’a pas été exécuté.**
- Le README lance `api/app.py`, qui n’existe pas. Les services sont définis dans `api/main.py` et `rest-service/main.py`. Pour le parcours SOA, documenter une seule commande de référence qui lance `rest-service.main:app`.
- `start-all.bat` appelle `uvicorn` et `java` depuis le `PATH`, attend un délai fixe puis annonce les services ; il ne garantit ni le bon environnement ni la disponibilité effective. Les chemins contenant des espaces ne sont pas protégés partout.
- Les résultats du README correspondent à plusieurs réglages d’entraînement. Ne pas les attribuer directement au modèle de 510 arbres sérialisé sur toutes les données, sans une évaluation adaptée.

## Architecture exacte à présenter

1. **Publication :** `HousePriceServer` publie `HousePriceServiceImpl`. Le runtime Jakarta XML Web Services expose le WSDL et le XSD depuis les annotations Java.
2. **Préparation du client :** `HousePriceClient` inscrit une URL préconfigurée dans son propre annuaire local, la relit, puis appelle `Service.create` et `getPort`. Il utilise l’interface Java existante ; aucun appel à `wsimport` n’est présent.
3. **Invocation :** client Java → SOAP/XML → service Java → HTTP/JSON → FastAPI → pipeline local → retour JSON → retour SOAP.
4. **Second parcours :** `web/index.html` appelle directement FastAPI. Le navigateur n’utilise ni UDDI ni SOAP dans le code livré. L’ancienne animation `index.html:1522` lui attribue un parcours qui n’est pas implémenté.

`UDDIRegistry` est une `HashMap` dans un singleton Java, **propre à chaque JVM**. L’inscription du serveur ne remplit pas l’annuaire du client lancé dans un autre processus. C’est une illustration pédagogique du concept UDDI, pas un annuaire distribué conforme au standard.

Il est correct de **commencer l’explication par le serveur et la publication du WSDL**. Pour une démonstration réseau réelle, REST et le modèle doivent être disponibles avant le premier appel de prédiction SOAP. La seule publication du contrat ne dépend pas de REST.

## Relation avec les PDF du cours

Le cycle présenté dans `CHapSOAP.pdf`, pages 12–13, et la génération du contrat décrite dans `Chap2Jakarta XML Web Services.pdf`, pages 3–5 et 10–13, correspondent au mécanisme Java constaté.

`TP1-SOA-SW - 2025 (1).pdf` demande cependant des livrables supplémentaires : XML métier, XSD, validation Java et interrogations XPath. **Si ce TP est le cahier des charges de l’évaluation, le projet actuel ne couvre pas ces exigences.** Aucun traitement métier XPath, XQuery ou XSLT n’a été trouvé. La présentation se limite aux éléments effectivement présents et signale le statut simulé d’UDDI. Voir [les sources détaillées](../presentation/SOURCES.md).

## Vérifications réalisées et limites

| Vérification | Résultat |
| --- | --- |
| Analyse syntaxique des 7 fichiers Python applicatifs | Réussie |
| Compilation des 6 sources Java avec JDK 17 | Réussie |
| Démarrage du serveur depuis les classes fraîchement compilées | Réussi |
| Lecture de `?wsdl` et `?xsd=1` | HTTP 200, copies enregistrées |
| Requête SOAP de prédiction existante | HTTP 500, faute de contrat confirmée |
| Requête SOAP avec la bonne opération | Atteint Java, puis échoue car REST réseau n’est pas démarré |
| Chargement de REST dans `TestClient` | Échec des données auxiliaires : `pyarrow` absent |
| `GET /` / `POST /predict` / `GET /stats` | 200 / 503 / 503 |
| Construction et lecture JSON Java | Défauts reproduits |
| Validation Pydantic des entrées incohérentes | Entrées acceptées à tort |
| Prédiction complète SOAP → REST → ML | **Non validée** |
| Build Maven complet, précision et charge | **Non vérifiés** |

Les preuves sont dans [evidence/](evidence/). Pour reproduire la partie Python, utiliser `scripts/audit_runtime.py` après avoir lancé le serveur SOAP sur le port 7000. Ce script **collecte des diagnostics** ; son code de sortie n’est pas celui d’une suite de tests de non-régression.

Ordre conseillé pour les corrections : stabiliser l’environnement et les artefacts Python ; aligner le contrat SOAP ; rendre les tests réellement discriminants ; corriger le statut et le JSON ; renforcer les règles de validation ; retirer l’indicateur de confiance artificiel.
