# Rapport de TP6 : conteneuriser l’application et la déployer avec Docker Compose

**Travail réalisé en monôme — 5 décembre 2026**

## 1. Mesures et contrôles

| Mesure | Résultat | Contrôle |
|---|---|---|
| Contexte sans `.dockerignore` | 2,10 MB dans un contexte temporaire de démonstration, avec un faux `.env` et un fichier de test de 2 MB | T3 |
| Contexte avec `.dockerignore` | 494 B dans le même contexte temporaire; le build réel final a transféré 1,40 kB | T3/T7 |
| `.env` présent dans l’image sans exclusions | Oui, vérifié avec un faux `.env`; le vrai `.env` n’a pas été ajouté à une image | T3 |
| Taille de l’image v1 | Non mesurée : le build naïf du dépôt aurait inclus la configuration locale | T4 |
| Temps de build v1, initial et après changement de code | Non mesurés | T4 |
| Taille de l’image v2 | 590 MB (`sentiment-api:v2`) | T5 |
| Temps de build v2, initial, après changement de code et de dépendances | Non chronométrés | T5 |
| Taille de l’image finale v3, multi-étapes | 607 MB (`sentiment-api:v3`, publiée localement sous `sentiment-api:tp6`) | T7 |
| Services Compose | API et Streamlit tous deux `healthy` | T8/T9 |
| Test de réception | 9/9 vérifications réussies | T12 |

La démonstration T3 utilise volontairement un petit contexte factice pour observer l’inclusion ou l’exclusion de `.env` et `.venv`, sans exposer les clés locales. Ces tailles ne sont pas une comparaison directe des builds complets du dépôt. Le guide fourni ne contient pas les libellés des cinq questions; les réponses ci-dessous résument les observations des contrôles.

## 2. Sortie du test de réception

```text
== Test de réception TP6 ==
1) Démarrage : docker compose up -d --wait --wait-timeout 180 --build
  [OK    ] docker compose up --wait (services healthy)
2) API
  [OK    ] GET /health répond 200 (code 200)
  [OK    ] l'API annonce son modèle ({"status":"OK","model":"tfidf-logreg (TP2)"})
  [OK    ] POST /predict avis positif (pas NEGATIVE)
  [OK    ] POST /predict avis négatif (pas POSITIVE)
  [OK    ] POST /predict texte vide refusé (422) (code 422)
3) Interface
  [OK    ] Streamlit répond (/_stcore/health) (code 200)
4) Hygiène de l'image
  [OK    ] l'API ne tourne pas en root (uid 10001)
  [OK    ] aucun .env dans l'image

Pile laissée démarrée (--keep). Arrêt : docker compose down

Résultat : 9/9 vérifications réussies
```

La liaison réelle interface→API a également été vérifiée avec la clé client : `health 200`, prédiction `200 POSITIVE`.

Suite complète du dépôt : `144 passed, 1 skipped, 4 xfailed, 1 warning`. Le test paquet est ignoré par la suite normale car il se lance dans l’environnement isolé du vérificateur TP4; les quatre xfails sont les cas limites connus du jeu d’or.

## 3. Réponses aux questions

1. `.dockerignore` réduit le contexte envoyé au moteur Docker et exclut les secrets, environnements virtuels, jeux de données, modèles et fichiers de test qui ne doivent pas être copiés dans l’image.
2. Copier les dépendances avant le code permet à Docker de réutiliser leur couche en cache lorsqu’on ne modifie que le code.
3. Sur cette machine, l’image v3 mesurée (607 MB) est légèrement plus grande que v2 (590 MB). L’environnement virtuel copié et sa disposition ajoutent du poids; le multi-étapes sert surtout à ne garder que l’environnement d’exécution, et ne garantit pas une image plus petite.
4. L’API tourne sous l’UID 10001 et son healthcheck attend `/health`. Compose ne démarre l’interface qu’après que l’API est déclarée saine.
5. Les clés sont injectées à l’exécution depuis `.env`; elles ne sont pas inscrites dans le Dockerfile ni copiées dans l’image. `.env` est ignoré par Git et par Docker.

## 4. Difficultés rencontrées

| Symptôme | Cause | Correction |
|---|---|---|
| `PackageNotFoundError: No package metadata was found for sentiment-app` au démarrage du conteneur | Le paquet TP4 était copié comme code source mais pas installé dans l’image | Installation du paquet dans l’étape de construction Docker; seule la distribution installée est copiée dans l’image finale |
| `FileNotFoundError: models/sentiment.joblib absent` lors de `/predict` dans l’image | L’API avait chargé le modèle monté, mais l’ancienne route rappelait le prédicteur global du paquet | Le classifieur API utilise maintenant le pipeline chargé depuis `MODEL_PATH` |
| Les tests de conformité comptaient 19 échecs avant les fichiers Docker | Les contrôles T3 à T8 n’étaient pas encore réalisés | Dockerfile, exclusions et Compose ajoutés; les 20 tests de conformité passent |

## 5. Extension

Un service MLflow facultatif est défini dans le profil Compose `tracking`, avec un volume nommé persistant. Il n’a pas été démarré; le déploiement de l’application ne dépend pas de ce service.

Le niveau `UVICORN_LOG_LEVEL=warning` a été testé temporairement : les journaux d’accès HTTP ont disparu, puis la configuration initiale a été restaurée.

## 6. Répartition du travail

Travail effectué seul (monôme) : configuration Docker, API, interface, tests, déploiement local et rapport.
