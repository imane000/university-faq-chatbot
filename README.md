# University FAQ Chatbot

Chatbot universitaire en français : une interface React envoie les questions à
une API FastAPI, qui recherche des extraits dans une FAQ et des PDF avec ChromaDB
avant de demander une réponse à Groq.

## Fonctionnement

1. Indexation de `backend/data/faq.json` et des PDF de `backend/data/`.
2. Découpage des PDF en extraits de 500 caractères, avec un chevauchement de 50.
3. Embeddings locaux ChromaDB (`all-MiniLM-L6-v2`), conservés dans `backend/chroma_db/`.
4. Recherche dans les collections FAQ et PDF, puis sélection des quatre extraits les plus proches.
5. Envoi du contexte et de la question à Groq ; réponse en français avec les noms des sources.

Les conversations de l’interface sont enregistrées dans le stockage local du navigateur.
Chaque question est traitée indépendamment : les échanges précédents ne sont pas envoyés au modèle.

## Prérequis

- Python **3.12** (64 bits) et Node.js **24**.
- Une clé personnelle [Groq](https://console.groq.com/keys) pour générer les réponses.
- Une connexion Internet : téléchargement initial du modèle d’embeddings (~80 Mo),
  installation des dépendances et appels à Groq.

Le dépôt contient le code à lancer localement, pas une application déjà hébergée.

## Démarrage sous Windows (PowerShell)

Cloner le dépôt, puis ouvrir PowerShell dans son dossier :

```powershell
git clone https://github.com/imane000/university-faq-chatbot.git
cd university-faq-chatbot
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
notepad backend\.env
```

Dans `backend/.env`, renseigner la clé, puis enregistrer le fichier :

```dotenv
GROQ_API_KEY=votre_cle_personnelle
GROQ_MODEL=llama-3.1-8b-instant
```

Ce fichier est ignoré par Git. Ne pas mettre la clé dans React ou dans un commit.
Le modèle est configurable si Groq modifie les modèles disponibles.

Indexer les documents et lancer le backend :

```powershell
cd backend
..\.venv\Scripts\python.exe -m app.rag.ingest_faq
..\.venv\Scripts\python.exe -m app.rag.ingest_pdf
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Dans un **second terminal**, depuis la racine du dépôt :

```powershell
cd frontend
npm ci
npm run dev
```

- Interface : <http://localhost:5173>
- API et état de la configuration : <http://127.0.0.1:8000>
- Documentation interactive : <http://127.0.0.1:8000/docs>

## Démarrage sous Linux / macOS

Depuis la racine du dépôt :

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
# Renseigner GROQ_API_KEY dans backend/.env avant de continuer.
cd backend
../.venv/bin/python -m app.rag.ingest_faq
../.venv/bin/python -m app.rag.ingest_pdf
../.venv/bin/python -m uvicorn app.main:app --reload
```

Dans un second terminal, depuis `frontend` : `npm ci`, puis `npm run dev`.

## Vérifier une vraie réponse

Dans l’interface, poser : **« Comment consulter les notes ? »**.
La FAQ incluse indique de consulter l’espace étudiant avec son identifiant et
son mot de passe. Vérifier que la réponse s’appuie sur cette information.

On peut aussi ouvrir `/docs`, développer **POST /chat**, cliquer **Try it out**,
puis envoyer :

```json
{"question": "Comment consulter les notes ?"}
```

Une réponse générée réellement par Groq nécessite une clé valide et un accès réseau.
Les tests automatisés simulent uniquement Groq ; ils exécutent la recherche ChromaDB réelle.

## Tests et contrôles

Sous Windows, depuis la racine :

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
cd backend
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ..\frontend
npm test
npm run lint
npm run build
```

Sous Linux / macOS, installer `backend/requirements-dev.txt`, puis lancer
`../.venv/bin/python -m unittest discover -s tests -v` depuis `backend`.
Les commandes frontend sont identiques.

Les tests couvrent notamment la recherche FAQ/PDF, la réindexation, l’absence
de clé ou d’index, les erreurs Groq et le rendu React avec des conversations supprimées
ou un stockage local invalide.

## Structure

```text
backend/
  app/
    config.py              # Chemins et variables d’environnement
    main.py                # Routes FastAPI et validation
    rag/                   # Indexation, stockage et recherche ChromaDB
    services/llm_service.py # Prompt et appel Groq
  data/                    # FAQ et PDF de démonstration
  tests/
frontend/
  src/
    components/
    services/api.js
    conversations.js       # Chargement et validation de l’historique local
    App.jsx
  tests/
```

## Dépannage

| Symptôme | Action |
|---|---|
| API accessible, mais clé absente | Remplir `backend/.env`, puis redémarrer le backend. |
| Clé refusée | Vérifier la clé dans la console Groq et redémarrer le backend. |
| Aucun document indexé | Relancer les deux commandes d’indexation. |
| Premier lancement de l’indexation lent | Attendre le téléchargement initial du modèle d’embeddings. |
| Limite Groq atteinte | Attendre avant de renvoyer une question. |
| Modèle refusé par Groq | Mettre un modèle disponible dans `GROQ_MODEL`, puis redémarrer. |
| Connexion au serveur impossible | Vérifier le backend sur le port 8000. |
| Port 5173 occupé | Fermer l’autre serveur Vite, puis relancer. |

Le backend démarre sans clé pour permettre de consulter `/docs`, mais refuse
les questions avec une erreur explicite tant que la clé n’est pas configurée.
Après modification des documents, relancer l’indexation : les extraits existants
sont mis à jour et les anciens extraits supprimés. Les données ChromaDB générées
ne sont pas versionnées. L’adresse API du frontend peut être modifiée dans
`frontend/.env` à partir de `frontend/.env.example`.

## Limites

- Démonstration locale, sans authentification ni isolation multiutilisateur.
  Les routes API `/history` sont communes au processus ; l’interface utilise son propre historique local.
- Le corpus regroupe des documents universitaires de démonstration, parfois anciens :
  les réponses ne remplacent pas les informations officielles à jour.
- Les PDF scannés nécessitent un OCR, qui n’est pas inclus.
- La recherche sélectionne les extraits les plus proches sans seuil de pertinence
  calibré ; les réponses et les sources doivent être vérifiées.
- Le modèle d’embeddings est compact et sa qualité en français reste à évaluer.
- Les questions et extraits sélectionnés sont transmis à Groq.
