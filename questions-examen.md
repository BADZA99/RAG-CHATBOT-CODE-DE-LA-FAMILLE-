# Questions types – Examen Projet RAG

## Q0 – Concepts clés du Service 5 (Recherche)

### TOP_K

**Question :** Qu'est-ce que TOP_K et quel est son impact ?

TOP_K est le **nombre d'articles** qu'on remonte après la recherche dans ChromaDB et qu'on envoie au LLM.

```
Question → ChromaDB retourne 20 articles similaires
                │
          On garde les TOP_K = 4 meilleurs
                │
          On envoie ces 4 articles au LLM
```

- **TOP_K trop petit** (ex: 1) → réponse incomplète, on rate des articles importants
- **TOP_K trop grand** (ex: 8) → bruit, articles non pertinents qui distraient le LLM → hallucinations
- **Valeur recommandée : 3 à 5**. Dans le projet : 4 par défaut (modifiable dans `.env`)

---

### Hybrid Search BM25

**Question :** Qu'est-ce que l'Hybrid Search BM25 et pourquoi l'utiliser ?

Par défaut, la recherche utilise uniquement la **similarité vectorielle (sémantique)**. Le BM25 (dont le nom vient de *Best Matching 25*) ajoute une recherche par **mots-clés** (comme un moteur de recherche classique).

Les deux scores sont fusionnés :

```
score_final = 0.7 × score_vectoriel + 0.3 × score_bm25
```

**Pourquoi les deux ?**
- **Vectoriel** : comprend le sens. "Âge pour se marier" trouve "condition de fond du mariage" même sans les mêmes mots.
- **BM25** : capture l'exactitude textuelle. "Article 142" ne sera pas trouvé par le vectoriel (un nombre n'a pas de sens), mais BM25 le détecte parfaitement.

**Qu'est-ce que BM25 exactement ?**
BM25 est un algorithme de ranking qui évalue la pertinence d'un document par rapport à une requête en fonction de la fréquence des termes. Plus un mot-clé apparaît dans le document, plus le score est élevé, mais avec un plafond pour éviter qu'un mot trop fréquent domine. C'est l'évolution du célèbre TF-IDF.

---

### Cross-encoder Reranking

**Question :** Qu'est-ce que le cross-encoder reranking ?

Le cross-encoder est un **second modèle** (plus lent mais plus précis) qui recalcule la pertinence de chaque paire `(question, article)`.

```
Sans reranking :
ChromaDB → similarité cosinus → TOP_K = 4 directement

Avec reranking :
ChromaDB → similarité cosinus → top 20 → cross-encoder recalcule le score → TOP_K = 4
```

**Pourquoi faire ça ?**
- Le cross-encoder analyse la **relation** entre la question et l'article (pas juste une distance entre vecteurs).
- Il comprend mieux la nuance : "le mariage" dans un article pénal n'est pas la même chose que "le mariage" dans le Code de la Famille.
- Inconvénient : plus lent, donc on l'applique seulement sur les 20 premiers résultats (pas sur tout le corpus).

**Différence avec le bi-encoder (embedding) :**
- **Bi-encoder** (notre modèle d'embedding) : chaque texte est encodé indépendamment en vecteur. Rapide, on peut pré-calculer et indexer tous les articles.
- **Cross-encoder** : question et article sont analysés ensemble dans un même passage. Plus précis mais impossible à pré-calculer (O(n²)). Utilisé en second passage pour le re-ranking.

---



## Q1 – RAG vs LLM fine-tuné

**Question :** Quel est l'intérêt du RAG par rapport à un simple LLM fine-tuné ? Expliquez précisément pourquoi on ne peut pas se contenter d'envoyer la question directement à Mistral ou GPT.

**Réponse :**

Un LLM fine-tuné (ex: fine-tuner Mistral sur le Code de la Famille) aurait deux problèmes majeurs :

- **Hallucination** : même fine-tuné, le LLM peut inventer des articles ou donner des réponses hors sujet. Il n'y a aucun moyen de vérifier la source.
- **Obsolescence** : si le Code change, il faut re-fine-tuner le modèle, ce qui est coûteux et long.

Le **RAG** résout ces deux points :
- On ne donne **jamais la question seule** au LLM. On cherche d'abord les articles pertinents dans une base vectorielle, et on les fournit au LLM comme contexte. Il ne peut répondre qu'à partir de ces articles.
- Pour mettre à jour le système, il suffit de **remplacer le PDF** et réindexer. Pas de réentraînement.

En résumé : le fine-tuning apprend au modèle "quoi répondre", le RAG lui apprend "où chercher la réponse". Dans un contexte juridique où la **vérifiabilité** est cruciale, le RAG est la seule approche acceptable.

---

## Q2 – Chemin complet d'une question

**Question :** Décrivez le chemin complet d'une question depuis l'interface jusqu'à l'affichage de la réponse. Quels services sont appelés, dans quel ordre, et que fait chacun ?

**Réponse :**

```
1. FRONTEND (React)
   L'utilisateur tape "Quel est l'âge légal du mariage ?"
   → App.jsx appelle api.js → POST /api/chat

2. API (FastAPI – main.py)
   → Route /api/chat reçoit { question: "..." }
   → Appelle reponse.generate(question)

3. SERVICE 5 – RECHERCHE (recherche.py)
   a. Vectorisation de la question → vecteur 384 dimensions
   b. Similarité cosinus dans ChromaDB → top 20 résultats
   c. (Optionnel) Hybrid BM25 → fusion vectoriel + lexical
   d. (Optionnel) Cross-encoder reranking → re-tri
   e. Retour des TOP_K = 4 meilleurs articles
   
4. SERVICE 6 – RÉPONSE (reponse.py)
   a. Construction du contexte : "Article 111 – Conditions (Page 23)\nLe mariage..."
   b. Prompt système : rôle expert + interdiction d'halluciner
   c. Prompt utilisateur : les articles + la question
   d. Envoi à l'API Mistral (ou OpenAI ou fallback local)
   e. Récupération de la réponse textuelle

5. RETOUR API
   → { answer: "Selon le Code de la Famille...",
       sources: [{ id_article: "111", titre: "...", page: 23, score: 0.94 }] }

6. FRONTEND (React)
   → ChatMessages affiche la réponse
   → Les sources sont des liens cliquables
   → Un clic → PdfViewer ouvre le PDF à la page exacte (via #page=23)
```

---

## Q3 – Embedding et similarité cosinus

**Question :** Qu'est-ce qu'un embedding ? Pourquoi 384 dimensions ? Comment le système détermine-t-il que deux textes parlent du même sujet ?

**Réponse :**

Un **embedding** est une représentation numérique d'un texte sous forme de vecteur (tableau de nombres). Le modèle `paraphrase-multilingual-MiniLM-L12-v2` transforme n'importe quel texte en un vecteur de **384 dimensions**.

**Pourquoi 384 ?** C'est la taille de sortie de ce modèle spécifique. Un compromis entre :
- **Trop petit** (ex: 128) → perte d'information sémantique
- **Trop grand** (ex: 1536 avec Ada-002) → plus précis mais plus lent et plus coûteux en stockage

**Comment on détermine la similarité ?** Avec la **similarité cosinus** :

```
similarité = cos(θ) = (A · B) / (||A|| × ||B||)
```

- Le produit scalaire `A · B` mesure la correspondance dimension par dimension
- On divise par les normes pour ignorer la longueur des vecteurs
- Résultat : **1** = textes identiques, **0** = textes sans rapport, **-1** = textes opposés

Exemple concret :
- Question : *"Âge minimum pour se marier"* → vecteur Q
- Article 111 : *"L'homme doit être âgé d'au moins 18 ans..."* → vecteur A
- Article 200 : *"Les successions sont dévolues..."* → vecteur B
- cos(Q, A) ≈ 0.94 (très pertinent)
- cos(Q, B) ≈ 0.12 (pas pertinent)

---

## Q4 – Causes et solutions des hallucinations

**Question :** Le LLM hallucine parfois. Citez au moins 3 causes possibles et les solutions mises en place dans ce projet pour les éviter.

**Réponse :**

| Cause | Explication | Solution dans le projet |
|-------|-------------|------------------------|
| **TOP_K trop grand** | On envoie des articles non pertinents qui "distraient" le LLM. Il peut piocher des infos hors sujet. | TOP_K = 4 (configurable). Plage recommandée : 3-5. |
| **Température trop élevée** | Plus le modèle est "créatif", plus il risque d'inventer. | Temperature = 0.1 (très faible, quasi déterministe). |
| **Prompt mal conçu** | Le modèle ne comprend pas clairement qu'il doit ignorer ses connaissances. | Prompt avec "RÈGLE ABSOLUE" en majuscules + message utilisateur qui répète "Voici les SEULS articles autorisés". |
| **Modèle trop petit** | Mistral-small a moins de capacité à suivre des instructions complexes que Mistral-large. | On peut passer à `mistral-large-latest` dans le `.env`. |
| **Pas de fallback si contexte vide** | Le LLM préfère inventer plutôt que de dire "je ne sais pas". | Le prompt impose explicitement de dire "Les articles fournis ne permettent pas de répondre." |

---

## Q5 – Passage à un autre code juridique

**Question :** Si on remplaçait le Code de la Famille par le Code pénal sénégalais, quelles parties du code faudrait-il modifier et lesquelles resteraient inchangées ? Justifiez.

**Réponse :**

**Ce qui change :**
- **Service 1 – Extraction** : les regex à adapter. Le Code pénal n'a peut-être pas la même structure "Art. X – Titre". Il faudrait analyser le nouveau PDF et ajuster les patterns.
- **`data/CODE-DE-LA-FAMILLE.pdf`** → remplacer par le Code pénal PDF
- **Données dans ChromaDB** : à réindexer (supprimer l'ancienne collection et lancer `/api/ingest`)
- **Le prompt système** : remplacer "expert juridique spécialisé dans le Code de la Famille" par "expert en droit pénal sénégalais"

**Ce qui reste inchangé :**
- **Services 2 à 5** : Segmentation, Vectorisation, Indexation, Recherche. Ce sont des services **génériques** qui fonctionnent avec n'importe quel texte.
- **Service 6** : Le mécanisme de prompt (contexte + question) reste identique.
- **Frontend** : L'interface React (chat, sources, PDF viewer) n'a pas besoin d'être modifiée.
- **Architecture globale** : Les 2 pipelines, les endpoints API, ChromaDB, tout reste valide.

C'est d'ailleurs **la force du RAG** : le cœur technique (embeddings, recherche vectorielle, LLM) est **indépendant du domaine**. Seule l'extraction et le prompt système sont spécifiques au document source.
