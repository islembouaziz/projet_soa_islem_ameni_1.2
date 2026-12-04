# HouseIQ — Notes de présentation (5 minutes)

F5 : commencer le diaporama. La diapositive 4 comporte huit clics d’animation. Les autres diapositives avancent au clic.

## Diapositive 1 — 15 secondes

Bonjour. Nous présentons HouseIQ, un projet d’estimation de prix immobiliers. Pour cette matière SOA, l’enjeu est de rendre un modèle Python accessible sous forme de services, avec un contrat et des échanges structurés.

Source : code du projet, HousePriceService.java et rest-service/main.py.

## Diapositive 2 — 30 secondes

HouseIQ part d’un besoin simple : saisir les caractéristiques d’une maison pour obtenir une estimation. Le modèle est entraîné sur 1 460 maisons du jeu de données Ames, utilisé par Kaggle. Les prix sont en dollars et les surfaces en pieds carrés. Notre objectif SOA est de rendre cette logique réutilisable par différents clients, sans leur demander de connaître scikit-learn. Il s’agit d’un prototype pédagogique sur des données historiques.

Sources : data/train.csv ; train_and_save_model.py ; README.md. Le nombre de lignes est vérifié dans le fichier CSV.

## Diapositive 3 — 30 secondes

Trois notions structurent le projet. Le WSDL décrit le contrat du service et s’appuie sur XSD pour les types. SOAP définit l’enveloppe XML échangée entre le client Java et le service. REST est un style d’architecture ; ici, l’API FastAPI utilise HTTP et JSON. Le service Java joue le rôle d’adaptateur vers Python. On applique ainsi les notions du cours à deux langages différents.

Sources : CHapSOAP.pdf, Chap2Jakarta XML Web Services.pdf, RestPart1.pdf, XSD.pdf. Voir SOURCES.md pour les pages précises.

## Diapositive 4 — 90 secondes

Au départ, seul le fournisseur apparaît : le serveur SOAP Java.

CLIC 1 — JAX-WS publie ce service avec Endpoint.publish. À partir du code annoté, il expose le WSDL et son schéma XSD : c’est une approche code-first.
CLIC 2 — Le projet illustre aussi un annuaire UDDI. Il s’agit d’une simulation en mémoire ; le client enregistre lui-même une URL connue. Ce n’est donc pas une découverte distante.
CLIC 3 — Le client obtient cette URL, lit le WSDL et crée un proxy dynamique avec Service.create et getPort, en utilisant l’interface Java existante.
CLIC 4 — Il appelle predictPrice. Le proxy transforme l’appel en message SOAP ; le runtime JAX-WS le transmet à l’implémentation.
CLIC 5 — Le service Java construit une requête JSON et appelle POST /predict sur FastAPI.
CLIC 6 — FastAPI prépare les données et appelle localement le pipeline Random Forest.
CLIC 7 — Le prix revient vers Java en JSON, puis vers le client en XML.
CLIC 8 — Enfin, l’interface web existante emprunte un second chemin : elle appelle REST directement. Le schéma complet reflète ces deux parcours.

Sources : HousePriceServer.java, HousePriceClient.java, UDDIRegistry.java, HousePriceServiceImpl.java, rest-service/main.py, web/index.html. Les PDF décrivent publication, découverte et invocation ; la simulation locale est identifiée explicitement.

## Diapositive 5 — 35 secondes

Voici la conception complète. À gauche, le client Java utilise SOAP ; en bas, le navigateur utilise REST directement. Au centre, Java expose le contrat et adapte les échanges vers Python. À droite, FastAPI prépare les entrées et utilise le modèle chargé en mémoire. Le WSDL sert à préparer le client ; il n’est pas renvoyé à chaque prédiction. Le modèle n’est pas un troisième serveur réseau. L’annuaire reste une simulation pédagogique, propre à chaque processus Java.

Le schéma est fourni séparément dans conception-houseiq.svg et conception-houseiq.png. Sources : mêmes fichiers que la diapositive précédente.

## Diapositive 6 — 40 secondes

Voici les formats échangés. À gauche, le corps SOAP contient l’opération predictPrice, puis le paramètre houseFeatures. C’est la structure du WSDL réellement généré. À droite, Java traduit ces caractéristiques en JSON pour FastAPI. Python renvoie predicted_price ; Java extrait ce nombre et le retourne dans la réponse SOAP sous le nom predictedPrice. Les extraits sont volontairement abrégés : l’enveloppe complète comprend aussi les namespaces et les autres caractéristiques.

Sources : analysis/evidence/generated.wsdl et generated.xsd, HousePriceServiceImpl.java. Aucun prix d’exemple n’est présenté comme une mesure exécutée.

## Diapositive 7 — 30 secondes

L’analyse confirme que le service Java compile et publie bien son WSDL et son XSD. Elle met aussi en évidence des points à fiabiliser. Le fichier WSDL statique et les requêtes de test ne correspondent pas au contrat généré. L’environnement Python a été copié depuis une autre machine et doit être recréé avec des versions cohérentes. Enfin, les tests SOAP actuels affichent un succès même en cas de faute SOAP. Ces limites sont détaillées dans le rapport ; nous ne présentons pas une chaîne de prédiction entièrement validée.

Source : analysis/ANALYSE_CODE_FR.md et analysis/evidence/. Les corrections ne sont pas appliquées au code de l’application.

## Diapositive 8 — 25 secondes

Pour conclure, HouseIQ illustre trois principes : décrire le service par un contrat, interconnecter des composants de langages différents et réutiliser la logique de prédiction. Le choix de SOAP et REST permet de montrer deux façons d’exposer cette capacité. La suite consiste à fiabiliser les tests et le déploiement, puis à évaluer rigoureusement les prédictions du modèle servi.

Sources : synthèse de l’architecture et du rapport d’analyse.

## Diapositive 9 — 5 secondes

Merci pour votre attention. Nous sommes à votre écoute pour les questions.
