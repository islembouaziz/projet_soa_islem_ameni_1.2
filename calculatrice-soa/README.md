# Calcéo — calculatrice SOA avec narration française

Un projet distinct de HouseIQ : une vraie calculatrice web, un service **SOAP Java / Jakarta XML Web Services**, une API **REST Python / FastAPI**, un annuaire HTTP pédagogique et une présentation HTML animée avec la voix du navigateur.

## Utiliser le projet sur cette machine

Double-cliquer sur **`demarrer.cmd`**, puis ouvrir :

- **Calculatrice : http://127.0.0.1:8100/**
- **Présentation narrée : http://127.0.0.1:8100/presentation.html**
- Contrat SOAP : http://127.0.0.1:7100/CalculatorService?wsdl
- Documentation REST : http://127.0.0.1:8100/docs

Cliquer sur **Écouter** dans la présentation, ou **Lire le résultat** dans la calculatrice. Une voix française installée sur le système est nécessaire. Choisir la voix et la vitesse dans les paramètres de lecture. La voix commence uniquement après un clic.

La présentation comporte **14 étapes**, avec une construction progressive du schéma à partir du serveur, puis une conclusion et « Merci pour votre attention ». Les étapes s’enchaînent **à la fin de la narration**. Les commandes permettent de mettre en pause, reprendre, arrêter ou avancer manuellement. Sans voix française disponible, le texte et les commandes de navigation restent utilisables.

Double-cliquer sur **`arreter.cmd`** pour arrêter les processus enregistrés de ce projet. Le script vérifie qu’ils appartiennent encore à Calcéo avant de les arrêter.

`web/presentation.html` peut aussi être ouvert directement, sans démarrer les services. Il contient ses styles, ses scripts et ses schémas ; aucune connexion à un CDN n’est requise. La disponibilité et le fonctionnement hors ligne de la voix dépendent de la voix choisie dans le navigateur.

## Fonctionnalités

- Addition, soustraction, multiplication et division.
- Virgule ou point acceptés dans les deux champs numériques.
- Choix entre **SOAP via Java** et **REST direct** ; aucun résultat n’est calculé en JavaScript.
- Calculs avec `Decimal` : `0,1 + 0,2` donne `0,3`.
- Division arrondie à 12 décimales avec arrondi au pair, signalée lorsqu’un arrondi a eu lieu.
- Division par zéro et entrées invalides rejetées dans les deux parcours.
- Lecture du résultat et explication vocale du parcours choisi.
- Historique des quatre derniers résultats pendant la visite.
- Affichage des véritables messages XML ou JSON de la requête et de la réponse.
- Mise en page adaptée aux écrans d’ordinateur et de téléphone.

Les entrées ont une valeur absolue maximale de 10¹² et au plus 12 décimales. Les valeurs décimales sont transportées sous forme de chaînes JSON pour préserver leur précision.

## Architecture

![Conception de Calcéo](docs/conception.png)

```text
Publication : serveur Java → WSDL/XSD → référence inscrite dans l’annuaire HTTP

Parcours SOAP : navigateur → SOAP/XML → Java → HTTP/JSON → FastAPI → Decimal
                            ← réponse XML  ← réponse JSON ← résultat

Parcours REST : navigateur ─────────── HTTP/JSON ─────────→ FastAPI → Decimal

Client Java fourni : annuaire → WSDL → proxy JAX-WS → service SOAP
```

L’annuaire est hébergé dans le processus FastAPI et accessible aux autres processus par HTTP. Il illustre le principe de publication et de découverte, **sans être une implémentation UDDI**. Ses inscriptions sont conservées en mémoire ; après un redémarrage de REST, redémarrer SOAP pour le réinscrire.

Le navigateur construit les messages XML selon le contrat. Le client Java fourni utilise réellement `Service.create(...)` et `getPort(...)` pour créer son proxy depuis le WSDL et l’interface Java. Le WSDL est généré par le runtime depuis les annotations ; il ne s’agit pas d’un fichier écrit séparément qui pourrait diverger.

Pour l’explication, on commence par la publication du serveur SOAP. Pour le **démarrage réel**, le lanceur attend d’abord que REST soit disponible, puis lance SOAP et vérifie la publication et l’inscription dans l’annuaire.

## Structure

```text
calculatrice-soa/
├── web/
│   ├── index.html                 Interface de calcul
│   ├── presentation.html          Présentation narrée autonome
│   └── assets/                    Styles, JavaScript, voix et schéma SVG
├── rest-service/main.py           FastAPI, calcul, annuaire, pages web
├── soap-service/
│   ├── pom.xml                    Build Maven Java 17
│   ├── src/main/java/fr/calceo/ws/ Contrat, serveur, adaptateur et client
│   ├── lib/                       Dépendances pour compilation sans Maven
│   └── target/calculatrice-soap.jar
├── scripts/
│   ├── build_java.py              Compilation et assemblage hors ligne
│   └── build_presentations.py     Génération HTML depuis les sources
├── tests/                        Vérifications HTTP et navigateur
├── docs/                         Conception, sources et vérifications
├── requirements.txt
├── start.ps1 / stop.ps1
└── demarrer.cmd / arreter.cmd
```

## Installer sur une autre machine

Prérequis : **JDK 17 ou plus**, Python **3.10 ou plus**, navigateur avec synthèse vocale française. Dans le dossier `calculatrice-soa` :

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\start.ps1
```

Le lanceur préfère l’environnement `.venv` de ce nouveau projet. Sur la machine de création, il peut réutiliser l’environnement d’outils existant dans le dossier parent. Le JAR et les bibliothèques fournis permettent de démarrer et de recompiler indépendamment du projet HouseIQ.

Pour recompiler avec les bibliothèques locales :

```powershell
.\.venv\Scripts\python.exe scripts/build_java.py
```

Ou avec Maven, depuis `soap-service/` :

```powershell
mvn package
```

L’assemblage fourni a été compilé avec `javac` 17. Maven n’est pas installé sur la machine de création ; le build Maven décrit par le POM n’y a pas été exécuté.

Les ports locaux utilisés sont **8100** pour REST et **7100** pour SOAP. Le lanceur s’arrête avec un message explicite si un port est déjà occupé. Les services démarrent en arrière-plan ; leurs journaux sont dans `.run/`.

## Exécuter les vérifications

Après démarrage des services :

```powershell
.\.venv\Scripts\python.exe -X utf8 tests/test_integration.py
java -cp soap-service/target/calculatrice-soap.jar fr.calceo.ws.CalculatorClient
```

La suite HTTP utilise `unittest` et renvoie un code non nul si un test échoue. Les tests couvrent les deux protocoles, les décimales, les erreurs, le WSDL, l’annuaire et les en-têtes CORS nécessaires au navigateur. Le client Java vérifie également que `8 × 7 = 56` via un proxy JAX-WS.

Le script `tests/browser.py` utilise Playwright. Son chemin vers Chromium peut être adapté à la machine. Les dépendances navigateur sont des outils de développement et ne sont pas nécessaires pour utiliser l’application.

## Version HTML de HouseIQ

Le travail comprend également `../presentation/HouseIQ_narre.html` : **17 étapes narrées** reprenant la présentation HouseIQ, avec ses limites d’architecture documentées. Ce fichier est autonome et peut être ouvert par double-clic.
