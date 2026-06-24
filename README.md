# Chatbot RAG – Code de la Famille du Sénégal

**Projet ISI 2025-2026 – Encadré par M. Assane BA**

Système RAG (Retrieval-Augmented Generation) : un chatbot juridique qui répond aux questions sur le Code de la Famille sénégalais en citant les articles source.

---

## Diagrammes

![Architecture globale](graphiques/architecture_globale.png)
*Architecture du systeme : 2 pipelines (ingestion + inference)*

![Pipeline ingestion](graphiques/pipeline_ingestion.png)
*Pipeline d'ingestion : 4 services du PDF aux vecteurs indexes*

![Pipeline inference](graphiques/pipeline_inference.png)
*Pipeline d'inference : de la question a la reponse citee*

![Concept RAG](graphiques/rag_concept.png)
*RAG vs LLM seul : pourquoi le RAG evite les hallucinations*

![Prompt LLM](graphiques/prompt_structure.png)
*Structure du prompt envoye au LLM (system + user + articles + question)*

![Recherche vectorielle](graphiques/vector_search.png)
*Recherche par similarite cosinus dans l'espace vectoriel*

![Hybrid Search](graphiques/hybrid_search.png)
*Hybrid Search : combinaison vectoriel + BM25*

![Services](graphiques/services_overview.png)
*Vue d'ensemble des 6 services*

---

## 1. Qu'est-ce que le RAG ?

Le **RAG (Retrieval-Augmented Generation)** est une architecture qui combine deux étapes :

1. **Retrieval (Récupération)** – On cherche les articles du Code qui répondent à la question de l'utilisateur dans une base vectorielle.
2. **Generation (Génération)** – On donne ces articles à un LLM qui rédige une réponse en citant ses sources.

```
Question utilisateur
        │
        ▼
┌───────────────────┐
│  RECHERCHE        │  Étape 1 : retrouver les articles pertinents
│  (vector search)  │  dans la base vectorielle
└────────┬──────────┘
         │ Top-K articles (ex: les 4 meilleurs)
         ▼
┌───────────────────┐
│  GÉNÉRATION (LLM) │  Étape 2 : synthétiser une réponse sourcée
│  (Mistral / GPT)  │  à partir des articles
└────────┬──────────┘
         │ Réponse + citations des articles
         ▼
     Utilisateur
```

### Pourquoi pas un LLM seul ?

Un LLM seul (sans RAG) peut :
- **Halluciner** – inventer des articles qui n'existent pas
- **Donner des réponses génériques** – sans connaître le Code sénégalais précis
- **Ne pas citer ses sources** – impossible de vérifier

Le RAG résout ça en forçant le LLM à ne répondre qu'à partir des articles qu'on lui fournit.

### À quoi sert le TOP_K ?

`TOP_K` contrôle le **nombre d'articles récupérés** (ex: 3, 4, 5).

- **TOP_K trop grand** (ex: 8) → on envoie des articles peu pertinents au LLM → bruit → risque d'hallucination
- **TOP_K trop petit** (ex: 1) → on rate des articles importants → réponse incomplète
- **Valeur recommandée : 3 à 5**

---

## 2. Architecture globale

Le projet a **2 pipelines** et **6 services** :

```
                    PIPELINE D'INGESTION (Offline – une seule fois)
   ┌──────────┐    ┌──────────┐    ┌──────────────┐    ┌──────────┐
   │ Service 1│    │ Service 2│    │  Service 3   │    │ Service 4│
   │Extraction│───▶│Segmentation│──▶│Vectorisation │───▶│Indexation│
   │  PDF→JSON│    │JSON→Chunks│   │ Chunks→Vects │   │ Stockage  │
   └──────────┘    └──────────┘    └──────────────┘    └──────────┘
                                                              │
                                                     Base vectorielle
                                                     (ChromaDB / Qdrant)

                   PIPELINE D'INFÉRENCE (Temps réel – à chaque question)
   Question utilisateur
        │
        ▼
   ┌──────────┐    ┌──────────────┐    ┌──────────┐
   │ Service 5│    │  Contexte +   │    │ Service 6│
   │ Recherche│───▶│  Question     │───▶│ Réponse  │───▶ Réponse citée
   │ Vect→TopK│    │  → Prompt     │    │ LLM      │
   └──────────┘    └──────────────┘    └──────────┘
        │                                          │
        │ Articles trouvés                        Sources (articles, pages)
        ▼                                          ▼
   Base vectorielle                          Interface utilisateur
```

---

## 3. Les 6 services en détail

### Service 1 – Extraction (`app/services/extraction.py`)

**But** : Lire le PDF du Code de la Famille et en extraire les articles de loi structurés.

**Comment ça marche** :
1. `PyMuPDF (fitz)` lit le PDF page par page
2. Des **expressions régulières (regex)** détectent les motifs comme `Art. 142`, `Article 142`, `Art. 1er`
3. Chaque article est nettoyé (suppression des en-têtes répétitifs, des numéros de page parasites)
4. Les métadonnées sont extraites : numéro d'article, titre, livre, chapitre, page

**Exemple de sortie JSON** :
```json
{
  "id_article": "142",
  "titre": "De la célébration du mariage",
  "texte": "Le mariage est célébré par l'officier de l'état civil...",
  "page": 32,
  "livre": "Livre II – Du Mariage",
  "chapitre": "Chapitre II"
}
```

### Service 2 – Segmentation (`app/services/segmentation.py`)

**But** : Découper les articles en **chunks** (segments) de taille adaptée pour la vectorisation.

**Pourquoi segmenter ?** Les articles longs (>500 tokens) dépassent la capacité du modèle d'embedding. On les coupe en petits morceaux avec **recouvrement (overlap)** pour ne pas perdre le contexte.

**Paramètres** :
- **Taille max** : 500 tokens
- **Overlap** : 75 tokens (les chunks se chevauchent pour la continuité)
- **Tokenizer** : celui du modèle d'embedding (pas de comptage approximatif)

**Exemple de chunk** :
```json
{
  "chunk_id": "art_142_chunk_0",
  "id_article": "142",
  "titre": "De la célébration du mariage",
  "texte": "Le mariage est célébré par l'officier de l'état civil...",
  "page": 32,
  "livre": "Livre II – Du Mariage",
  "chapitre": "Chapitre II",
  "tokens": 312
}
```

### Service 3 – Vectorisation (`app/services/vectorisation.py`)

**But** : Transformer chaque chunk texte en **vecteur numérique** (embedding).

**Comment ça marche** : Un modèle `sentence-transformers` convertit le texte en un tableau de 384 nombres (le vecteur). Deux textes proches sémantiquement auront des vecteurs proches (similarité cosinus élevée).

**Modèle utilisé** : `paraphrase-multilingual-MiniLM-L12-v2` (384 dimensions, multilingue, léger)

```
"Quel est l'âge légal du mariage ?"
        │
        ▼
┌────────────────────────────────────────────────┐
│        Modèle d'embedding (sentence-transformers)│
│  paraphrase-multilingual-MiniLM-L12-v2          │
└────────────────────────────────────────────────┘
        │
        ▼
[0.023, -0.145, 0.567, ..., 0.012]  ← vecteur de 384 nombres
```

### Service 4 – Indexation (`app/services/indexation.py`)

**But** : Stocker les vecteurs dans une **base vectorielle** pour pouvoir les rechercher plus tard.

**Base utilisée** : **ChromaDB** (alternative à Qdrant, plus simple – pas besoin de serveur Docker).

**Mode persistant** : les données sont sauvegardées sur disque dans `chroma_data/` et survivent au redémarrage.

**Mode mémoire** : si `CHROMADB_PATH` est vide, tout est perdu à l'arrêt.

Ce service crée aussi un **index BM25** pour la recherche lexicale (mots-clés) qui s'ajoute à la recherche vectorielle.

### Service 5 – Recherche (`app/services/recherche.py`)

**But** : Trouver les articles les plus pertinents pour la question de l'utilisateur.

**Algorithme** :

1. **Vectorisation de la question** → on la transforme en vecteur (même modèle d'embedding)
2. **Recherche vectorielle** → similarité cosinus entre le vecteur question et tous les vecteurs stockés
3. **(Optionnel) Hybrid Search BM25** → on combine le score vectoriel avec un score lexical (mots-clés)
   - `score_final = 0.7 × score_vectoriel + 0.3 × score_bm25`
4. **(Optionnel) Reranking cross-encoder** → un second modèle (plus lent mais plus précis) re-trie les Top-K résultats
5. Retour des **Top-K articles** avec leurs scores

**Métrique de similarité** : **similarité cosinus**

```
similarité = (A · B) / (||A|| × ||B||)

A · B = somme(Ai × Bi)   ← produit scalaire
||A|| = racine(somme(Ai²))  ← norme du vecteur

Résultat : entre -1 (opposé) et 1 (identique)
```

### Service 6 – Réponse / LLM (`app/services/reponse.py`)

**But** : Générer une réponse juridique en langage naturel à partir des articles retrouvés.

**Comment ça marche** :

1. On construit un **contexte** avec les articles (id, titre, texte, page)
2. On envoie au LLM un **prompt** qui contient :
   - **System prompt** : rôle d'expert juridique + interdiction d'halluciner
   - **User message** : les articles autorisés + la question
3. Le LLM génère une réponse structurée avec **citations des articles**
4. On retourne : `{ answer: "...", sources: [...] }`

**Schéma du prompt** :

```
┌─────────────────────────────────────────────────────────────┐
│  SYSTEM : Vous êtes un expert juridique...                  │
│  RÈGLE ABSOLUE : Ne répondez qu'à partir des articles      │
│  fournis. N'utilisez JAMAIS vos connaissances personnelles. │
│  ...                                                         │
├─────────────────────────────────────────────────────────────┤
│  USER : Voici les SEULS articles que vous êtes autorisé     │
│  à utiliser :                                                │
│                                                              │
│  Article 111 – Conditions de fond (Page 23)                  │
│  Le mariage ne peut être contracté...                       │
│                                                              │
│  Article 112 – Âge légal (Page 23)                          │
│  L'homme doit être âgé d'au moins 18 ans...                │
│                                                              │
│  Question : Quelles sont les conditions d'âge pour se       │
│  marier au Sénégal ?                                        │
│                                                              │
│  Rappel : N'utilisez que les articles ci-dessus.            │
├─────────────────────────────────────────────────────────────┤
│  ASSISTANT : [réponse générée]                              │
└─────────────────────────────────────────────────────────────┘
```

**Pourquoi le LLM hallucine parfois ?**

- **TOP_K trop grand** → des articles non pertinents distraient le modèle
- **Prompt mal conçu** → le modèle ne comprend pas qu'il doit ignorer ses connaissances
- **Température trop élevée** → plus de créativité = plus d'inventions
- **Modèle faible** → Mistral-small hallucine plus que Mistral-large

**Solutions mises en place dans ce projet :**
- Prompt avec "RÈGLE ABSOLUE" en majuscules
- Message utilisateur qui répète la contrainte
- Temperature à 0.1 (très faible)
- Filtrage des articles par TOP_K (configurable)

**Si pas de clé API LLM (fallback)** : le système synthétise lui-même les extraits des articles sans LLM.

---

## 4. Stack technique

| Composant | Technologie | Rôle |
|-----------|------------|------|
| Backend | Python 3.12+, FastAPI, Uvicorn | Serveur API REST |
| Extraction PDF | PyMuPDF (fitz) | Lire et parser le PDF |
| Embeddings | sentence-transformers (paraphrase-multilingual-MiniLM-L12-v2) | Vectoriser le texte (384 dim) |
| Base vectorielle | ChromaDB | Stocker et rechercher les vecteurs |
| BM25 | rank-bm25 | Recherche lexicale (hybrid search) |
| Reranking | cross-encoder (ms-marco-MiniLM-L-6-v2) | Re-tri des résultats |
| LLM | Mistral (API) / OpenAI (API) / Fallback local | Génération des réponses |
| Frontend | React + Vite | Interface utilisateur |
| PDF viewer | PDF.js (intégré React) | Navigation dans le document |
| Conteneurisation | Docker + Docker Compose | Déploiement |

---

## 5. Flot complet d'une question

```
1. Utilisateur saisit : "Quel est l'âge légal du mariage ?"
        │
        ▼
2. L'API reçoit POST /api/chat avec { "question": "..." }
        │
        ▼
3. Service 5 – Recherche :
   a. Vectorisation de la question → vecteur de 384 dimensions
   b. Similarité cosinus dans ChromaDB → top 20 résultats bruts
   c. (Optionnel) Hybrid BM25 → fusion des scores
   d. (Optionnel) Cross-encoder reranking → re-tri plus précis
   e. Garde les TOP_K meilleurs (ex: 4)
        │
        ▼
4. Résultat : 4 articles avec id, titre, texte, page, score
        │
        ▼
5. Service 6 – Réponse :
   a. Construit le contexte à partir des articles
   b. Construit le prompt (system + user avec articles + question)
   c. Envoie au LLM (Mistral / OpenAI)
   d. Reçoit la réponse textuelle
        │
        ▼
6. Retour JSON :
   {
     "answer": "Selon le Code de la Famille...",
     "sources": [
       { "id_article": "111", "titre": "...", "page": 23, "score": 0.94 },
       ...
     ]
   }
        │
        ▼
7. Frontend React affiche :
   - La réponse formatée
   - Les sources cliquables (chaque source → PDF à la page exacte)
   - La visionneuse PDF intégrée
```

---

## 6. Structure du projet

```
rag_code_famille/
├── app/
│   ├── main.py                  # FastAPI – routes, démarrage
│   ├── config.py                # Variables d'environnement, logging
│   ├── models.py                # Schémas Pydantic (QuestionRequest, etc.)
│   └── services/
│       ├── extraction.py        # Service 1 – PDF → articles JSON
│       ├── segmentation.py      # Service 2 – articles → chunks
│       ├── vectorisation.py     # Service 3 – chunks → vecteurs
│       ├── indexation.py        # Service 4 – vecteurs → ChromaDB + BM25
│       ├── recherche.py         # Service 5 – question → top-K articles
│       └── reponse.py           # Service 6 – articles + question → réponse
├── frontend/                    # Code source React
│   ├── src/
│   │   ├── App.jsx              # Composant principal (chat + sidebar + pdf)
│   │   ├── App.css              # Styles
│   │   ├── api.js               # Appels API (chat, search, pdf, ingest)
│   │   └── components/
│   │       ├── Sidebar.jsx      # Historique + boutons
│   │       ├── WelcomeScreen.jsx # Écran d'accueil
│   │       ├── ChatMessages.jsx  # Liste des messages
│   │       ├── MessageBubble.jsx # Bulle de message
│   │       ├── ChatInput.jsx    # Zone de saisie
│   │       └── PdfViewer.jsx    # Visionneuse PDF
│   ├── package.json
│   └── vite.config.js
├── static/                      # Build React (servi par FastAPI)
│   └── index.html + assets/
├── data/
│   ├── CODE-DE-LA-FAMILLE.pdf   # Document source
│   └── sample_articles.json     # Échantillon pour tests
├── tests/
│   ├── test_extraction.py       # Tests Service 1
│   ├── test_segmentation.py     # Tests Service 2
│   ├── test_vectorisation.py    # Tests Service 3
│   ├── test_indexation.py       # Tests Service 4
│   ├── test_recherche.py        # Tests Service 5
│   ├── test_reponse.py          # Tests Service 6
│   └── test_api.py              # Tests API REST
├── chroma_data/                 # Persistance ChromaDB
├── .env                         # Configuration (clé API, etc.)
├── .env.example                 # Template de configuration
├── requirements.txt             # Dépendances Python
├── docker-compose.yml           # Déploiement Docker
├── Dockerfile                   # Image Docker
└── README.md                    # Ce fichier
```

---

## 7. Installation et démarrage

### Prérequis

- Python 3.11+
- Node.js 18+ (pour le frontend)
- (Optionnel) Docker

### Étapes

```bash
# 1. Cloner le projet
cd rag_code_famille

# 2. Copier le PDF dans data/
# Le fichier CODE-DE-LA-FAMILLE.pdf doit être dans data/

# 3. Installer les dépendances Python
pip install -r requirements.txt

# 4. Configurer la clé API LLM
cp .env.example .env
# Éditer .env avec votre clé Mistral ou OpenAI

# 5. (Optionnel) Builder le frontend React
cd frontend
npm install
npm run build
cd ..

# 6. Lancer le serveur
uvicorn app.main:app --reload
```

Accès : http://localhost:8000
Documentation API : http://localhost:8000/docs

### Première utilisation

1. Ouvrir http://localhost:8000
2. Cliquer sur **"Ingérer le PDF"** (ou `POST /api/ingest`) pour indexer le Code de la Famille
3. Poser une question en français

---

## 8. Questions types d'examen

### Sur l'architecture RAG

**Q : Qu'est-ce que le RAG ? Pourquoi l'utiliser plutôt qu'un LLM seul ?**

Le RAG combine recherche (Retrieval) et génération (Generation). On retrouve des documents pertinents dans une base, puis on les donne à un LLM pour générer une réponse. Avantage : le LLM ne peut pas inventer d'information puisqu'il est forcé de répondre à partir des documents fournis.

**Q : Décrivez les 2 pipelines du système.**

Pipeline d'ingestion (offline, exécuté une fois) : Extraction PDF → Segmentation → Vectorisation → Indexation.
Pipeline d'inférence (temps réel, à chaque question) : Recherche vectorielle → Génération LLM → Réponse.

### Sur les services

**Q : Quel est le rôle du Service 1 (Extraction) ?**

Transformer le PDF en données structurées. Utilise PyMuPDF (fitz) pour lire le texte par page et des regex pour identifier les articles (`Art. X`, `Article X`). Nettoie les artéfacts (en-têtes, pieds de page).

**Q : Pourquoi segmenter les articles (Service 2) ?**

Les articles longs dépassent la limite de tokens du modèle d'embedding. La segmentation découpe en chunks de 500 tokens avec overlap de 75 pour préserver le contexte.

**Q : Comment fonctionne la vectorisation (Service 3) ?**

Un modèle sentence-transformers convertit chaque chunk texte en un vecteur de 384 nombres. Deux textes similaires auront des vecteurs proches (distance cosinus faible).

**Q : Quelle base vectorielle utilisez-vous et pourquoi ?**

ChromaDB. Alternative à Qdrant : pas besoin de serveur Docker, s'intègre directement en Python, mode persistant ou mémoire.

**Q : Comment la recherche (Service 5) trouve-t-elle les articles pertinents ?**

1. Vectorisation de la question avec le même modèle d'embedding
2. Similarité cosinus dans la base vectorielle
3. (Optionnel) Hybrid Search BM25 combine score vectoriel + lexical
4. (Optionnel) Cross-encoder reranking pour re-trier les résultats
5. Retour des TOP_K meilleurs articles

**Q : Comment le Service 6 génère-t-il la réponse ?**

Il construit un prompt contenant les articles retrouvés et la question, avec des instructions strictes pour éviter les hallucinations, puis l'envoie au LLM (Mistral ou OpenAI). Sans clé API, un fallback local synthétise les extraits.

### Sur le LLM et les hallucinations

**Q : Pourquoi le LLM hallucine-t-il parfois ?**

- TOP_K trop grand → bruit dans le contexte
- Prompt mal formulé → le modèle ne comprend pas la contrainte
- Température trop élevée → trop de créativité
- Modèle trop petit → moins capable de suivre les instructions

**Q : Comment limiter les hallucinations ?**

- Prompt avec règles explicites ("N'utilisez JAMAIS vos connaissances personnelles")
- Temperature basse (0.1)
- TOP_K adapté (3-5)
- Message utilisateur qui répète la contrainte

### Sur le frontend

**Q : Quelles sont les fonctionnalités de l'interface ?**

- Zone de saisie de question
- Affichage de la réponse avec les sources citées
- Historique de conversation
- Visionneuse PDF intégrée (navigation à la page exacte de l'article cité)
- Bouton de réinitialisation
- Indicateur de chargement

### Sur l'infrastructure

**Q : Quelle est l'architecture de déploiement ?**

Docker Compose : 2 conteneurs (API + ChromaDB). L'API FastAPI sert le frontend React buildé et expose les endpoints REST. ChromaDB persiste les vecteurs sur disque.

**Q : Comment gérer la persistance des données ?**

Via `CHROMADB_PATH` dans le `.env`. Si défini, ChromaDB sauvegarde sur disque dans `chroma_data/`. Si vide, mode mémoire (perte au redémarrage).

---

## 9. API REST – Tous les endpoints

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/` | Page d'accueil (frontend React) |
| GET | `/api/health` | Vérifier que le serveur tourne |
| GET | `/api/pdf` | Télécharger le PDF |
| POST | `/api/extract` | Uploader un PDF → extraire les articles |
| POST | `/api/segment` | Articles JSON → découper en chunks |
| POST | `/api/vectorize` | Chunks → ajouter les embeddings |
| POST | `/api/index` | Chunks vectorisés → indexer dans ChromaDB |
| POST | `/api/ingest` | Pipeline complet d'ingestion en un appel |
| POST | `/api/search` | Question → top-K articles |
| POST | `/api/chat` | Question → réponse LLM + sources |
| GET | `/docs` | Documentation interactive Swagger |

---

## 10. Tests

```bash
# Lancer tous les tests
pytest tests/ -v

# Lancer un fichier spécifique
pytest tests/test_recherche.py -v

# Lancer un test spécifique
pytest tests/test_recherche.py::TestRecherche::test_search_returns_results -v
```

40 tests couvrant tous les services et l'API.

---

## 11. Configuration (.env)

```
# Base vectorielle (vide = mémoire, chemin = persistant)
CHROMADB_PATH=

# LLM (Mistral, OpenAI, ou autre API compatible)
LLM_API_KEY=votre_cle
LLM_BASE_URL=https://api.mistral.ai/v1
LLM_MODEL=mistral-small-latest

# Recherche
HYBRID_SEARCH=true       # Active BM25 + vectoriel
RERANKING=true           # Active cross-encoder reranking
TOP_K=4                  # Nombre d'articles à retourner
```
