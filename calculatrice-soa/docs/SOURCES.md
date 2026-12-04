# Sources et choix d’architecture

Les numéros correspondent aux pages des fichiers PDF fournis dans le dossier du projet SOA initial.

| Notion | Support | Pages PDF | Application dans Calcéo |
| --- | --- | --- | --- |
| SOAP et WSDL | `CHapSOAP.pdf` | 9–11 | Messages XML et contrat des opérations. |
| Publication, découverte, invocation | `CHapSOAP.pdf` | 12–13 | Serveur → contrat → annuaire → client → appel. |
| Exposition d’un service Java | `Chap2Jakarta XML Web Services.pdf` | 3–5, 7, 10 | Interface annotée, implémentation, `Endpoint.publish`. |
| Structure WSDL et XSD | `Chap2Jakarta XML Web Services.pdf` | 11–13 | Types, messages, opérations et adresse générés. |
| REST et HTTP | `RestPart1.pdf` | 4–10 | API de calcul Python avec JSON et statuts d’erreur. |
| Types et contraintes XML | `TechXML.pdf` | 11–12 | Paramètres décimaux et structure des messages. |

L’annuaire de Calcéo est un service HTTP pédagogique partagé entre les processus. Il applique l’idée de publication/découverte, sans implémenter les API et schémas UDDI. L’API REST est écrite avec FastAPI, tandis que les exemples REST du cours utilisent JAX-RS.

La calculatrice remplace le modèle d’apprentissage de HouseIQ par une logique décimale. Elle conserve le principe d’un contrat SOAP Java et d’un service métier Python. Elle ne contient pas de traitement XPath, XQuery ou XSLT : ces technologies ne sont pas nécessaires au parcours de calcul présenté.

## Bibliothèques Java livrées

- **Jakarta XML Web Services / Metro 4.0.2**, avec ses dépendances : `soap-service/lib/jaxws-runtime-bundle.jar`. Cet ensemble a été extrait du JAR déjà présent dans l’espace de travail ; les classes `com.houseiq` et le manifeste applicatif ont été retirés. Les fichiers de licence et métadonnées présents dans l’archive sont conservés. Le POM permet d’obtenir les dépendances depuis leurs coordonnées Maven.
- **Gson 2.13.2** : `soap-service/lib/gson-2.13.2.jar`, téléchargé depuis [Maven Central](https://repo.maven.apache.org/maven2/com/google/code/gson/gson/2.13.2/gson-2.13.2.jar). Gson sert à sérialiser et analyser le JSON ; voir la [licence Apache 2.0 du projet Gson](https://github.com/google/gson/blob/main/LICENSE).

La narration utilise l’API Web Speech du navigateur. Aucun service de génération vocale externe ni clé d’API n’est intégré au projet. Certaines voix proposées par les navigateurs peuvent dépendre d’une connexion ; les voix installées localement sont proposées en priorité.
