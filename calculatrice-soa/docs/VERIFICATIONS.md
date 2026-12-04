# Vérifications du projet Calcéo

Vérifications réalisées le 19 novembre 2026 sur Windows, avec JDK 17 et Python 3.10.

## Services réels

- Les **7 sources Java** compilent et sont assemblées dans un JAR exécutable autonome.
- Le service Java publie un WSDL et un XSD accessibles par HTTP.
- L’inscription dans l’annuaire HTTP et la découverte depuis un autre processus fonctionnent.
- **5 tests d’intégration avec plusieurs sous-cas** valident les résultats sur SOAP et REST, l’addition décimale, les grandes valeurs, la division, les erreurs de saisie, la division par zéro et les en-têtes CORS du navigateur.
- Le client Java crée un **véritable proxy JAX-WS** à partir du WSDL et vérifie `8 × 7 = 56`.
- Les scripts Windows d’arrêt et de démarrage ont été exécutés ; le démarrage attend la disponibilité des services.
- Une reconstruction avec les bibliothèques de ce nouveau projet fonctionne, sans réutiliser les classes applicatives de HouseIQ.

Les résultats exacts sont enregistrés dans [tests-http.txt](tests-http.txt) et [test-proxy-java.txt](test-proxy-java.txt). Les tests ont été exécutés contre les services réseau, sans faux résultat de calcul ni serveur simulé.

## Interface HTML et voix

- Un clic sur Calculer en mode SOAP envoie une vraie requête au serveur Java et affiche 56.
- Le mode REST accepte les nombres français `0,1` et `0,2`, ainsi que la soumission au clavier ; il affiche `0,3`.
- Une erreur retire l’ancien résultat et désactive sa lecture vocale.
- Les mises en page de la calculatrice et de la présentation ont été contrôlées à 390 pixels de largeur, sans débordement horizontal.
- Les pages de présentation atteignent leur conclusion et leurs remerciements ; le schéma se construit à partir du serveur.
- Lecture, pause, reprise, arrêt, changement de vitesse et passage à l’étape suivante après la fin de la narration ont été testés avec une API de parole simulée, pour rendre ces vérifications reproductibles.
- **La voix française native du navigateur a également été sollicitée** pour lire un résultat : les événements de début et de fin sont reçus, sans erreur. Microsoft Hortense, Julie et Paul sont détectés sur cette machine.
- L’absence de voix française est gérée explicitement : pas d’avancement automatique, texte lisible et indication pour installer une voix.
- Aucune erreur JavaScript de page n’a été relevée.

Voir [verification-navigateur.json](verification-navigateur.json) pour les observations détaillées. Les événements vocaux ont été vérifiés ; la qualité acoustique n’a pas fait l’objet d’une écoute humaine. La liste des voix et leur disponibilité hors ligne dépendent du système et du navigateur.

## Limites de la vérification

Le fonctionnement a été contrôlé dans Chromium sur cette machine. Le build Maven, les autres navigateurs et un déploiement public n’ont pas été testés. Le projet est conçu comme une démonstration locale. L’annuaire est pédagogique et en mémoire, pas un serveur UDDI standard.

Pour relancer les vérifications HTTP et le client Java après démarrage :

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/verify.py
```
