# Sources de la présentation

Les numéros ci-dessous sont les pages du fichier PDF, en comptant la couverture. Les textes extraits sont conservés dans `analysis/pdf_text/` pour retrouver les passages. Certains PDF ont des ligatures mal encodées ; les notions ont été recoupées avec le code et le contrat généré.

| Élément présenté | Support fourni | Pages PDF | Application au projet |
| --- | --- | --- | --- |
| Interopérabilité et rôle des services | `CHapSOAP.pdf` | 4–8 | Java expose une capacité de prédiction exécutée en Python. |
| SOAP, WSDL et UDDI | `CHapSOAP.pdf` | 9–11 | Messages XML, description des opérations, annuaire optionnel. |
| Publication → découverte → invocation | `CHapSOAP.pdf` | 12–13 | Animation qui commence par le serveur ; proxy côté client et runtime côté serveur. |
| Génération du WSDL depuis Java | `Chap2Jakarta XML Web Services.pdf` | 3–5, 7, 10 | Annotations puis `Endpoint.publish(...)`, WSDL accessible avec `?wsdl`. |
| WSDL : types, messages, portType, binding, service | `Chap2Jakarta XML Web Services.pdf` | 11–13 | Vérifié avec `analysis/evidence/generated.wsdl` et `generated.xsd`. |
| REST : style architectural et HTTP | `RestPart1.pdf` | 4–7 | API Python avec `POST /predict`, `GET /stats`, etc. |
| SOAP et REST ; représentations JSON/XML | `RestPart1.pdf` | 8–10 | Le pont Java utilise JSON ; SOAP échange des enveloppes XML. |
| JAX-RS dans le cours | `RestPart1.pdf` | 11–14 | Le cours utilise Java pour REST ; **ce projet utilise FastAPI en Python**. |
| Namespaces et types XML | `XSD.pdf` | 2–5 | Distinction entre `tns:predictPrice` et le paramètre local `houseFeatures`. |
| Rôle de XSD | `TechXML.pdf` | 11–12 | Structure et types des messages ; pas d’affirmation de validation métier automatique. |

## Ce que les autres PDF ne permettent pas d’affirmer

`XML.pdf`, `Xpath_XQuery.pdf`, `XSL.pdf` et `TechXML.pdf` présentent aussi la manipulation, l’interrogation et la transformation de XML. Le code applicatif examiné ne contient pas de parcours métier XPath, XQuery ou XSLT ; la présentation ne leur attribue donc pas de rôle fictif.

`TP1-SOA-SW - 2025 (1).pdf` (pages 1–2) demande un document XML métier, un schéma XSD, une validation avec `SchemaFactory`/`Validator` et des requêtes avec `XPathFactory`. Ce sont des livrables distincts de la chaîne SOAP/REST présente. Si ce TP est le cahier des charges de l’évaluation, ces éléments restent à réaliser : le WSDL généré ne les remplace pas.

## Sources dans le code

- `soap-service/src/main/java/com/houseiq/ws/HousePriceServer.java` : publication du service et inscription locale.
- `HousePriceService.java` et `HousePriceServiceImpl.java`, dans le même dossier : interface SOAP, adaptation JSON et appel REST.
- `HousePriceClient.java` : adresse préconfigurée, lecture du WSDL et création du proxy dynamique.
- `UDDIRegistry.java` : annuaire en mémoire, singleton propre à chaque JVM.
- `rest-service/main.py` : chargement des artefacts, validation Pydantic, préparation des entrées et inférence.
- `train_and_save_model.py` : Random Forest configuré avec 510 arbres, profondeur maximale 30 ; entraînement séparé de l’inférence.
- `data/train.csv` : 1 460 lignes ; `api/columns.pkl` : 83 colonnes attendues après création des variables dérivées.
- `web/index.html`, lignes 537 et 625 : le navigateur appelle directement REST.

La présentation n’attribue pas les scores du README au modèle servi : les scripts de comparaison et le script de sérialisation n’utilisent pas tous les mêmes réglages ni le même découpage des données. Elle ne présente aucun prix inventé comme résultat d’une démonstration exécutée.
