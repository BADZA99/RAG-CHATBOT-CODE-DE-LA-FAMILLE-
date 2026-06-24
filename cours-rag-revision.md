# Fiche de révision – Cours RAG

**Professeur :** Mohamed Kaba Keita (UCAD / ESP / IRD)
**Date :** 07 Octobre 2024
**Cours :** Large Language Models – RAG et Fine Tuning

---

## 1. Limites des LLMs seuls

- Les LLMs sont **généralistes** mais pas spécialisés sur un domaine précis
- **Connaissances figées** dans le temps (date de fin d'entraînement)
- Pas accès aux **bases de données internes** de l'entreprise
- **Hallucinations** : peuvent inventer des réponses

**Solution :** Connecter les LLMs à des **bases de données extérieures** → RAG

---

## 2. Qu'est-ce que le RAG ?

**Retrieval-Augmented Generation (Génération Augmentée par Récupération)**

Principe :
1. Le LLM ne répond pas seul
2. On **récupère** d'abord des informations pertinentes dans une base externe
3. On les **injecte** dans le prompt du LLM
4. Le LLM génère une réponse **conditionnée** par ces informations

**Pourquoi RAG plutôt qu'un fine-tuning ?**
| Critère | RAG | Fine-tuning |
|---------|-----|-------------|
| Mise à jour | Simple (remplacer le document) | Ré-entraînement coûteux |
| Hallucinations | Limitée (contexte forcé) | Toujours possible |
| Spécialisation | Par le contexte fourni | Par les poids du modèle |
| Coût | Faible (ingestion) | Élevé (GPU, données labellisées) |

---

## 3. Pipeline RAG complet

```
Document source
     │
     ▼
┌─────────────────────┐
│  1. Découpage       │  Segmentation du document en chunks
│  (chunking)         │
└─────────┬───────────┘
          │ chunks de texte
          ▼
┌─────────────────────┐
│  2. Vectorisation   │  Chunks → vecteurs (embeddings)
│  (embedding)        │  via BERT / sentence-transformers
└─────────┬───────────┘
          │ vecteurs
          ▼
┌─────────────────────┐
│  3. Indexation      │  Stockage dans une base vectorielle
│  (stockage)         │  (ChromaDB / Qdrant / FAISS)
└─────────────────────┘

           ┌─ PIPE D'INGESTION (offline, une fois) ─┐

                    PIPE D'INFÉRENCE (temps réel)

           ┌─────────────────────────────────────────┐

Question utilisateur
     │
     ▼
┌─────────────────────┐
│  4. Vectorisation   │  Question → vecteur (même modèle)
│  de la question     │
└─────────┬───────────┘
          │ vecteur question
          ▼
┌─────────────────────┐
│  5. Recherche       │  Similarité cosinus dans la base
│  (retrieval)        │  → top-K chunks les plus proches
└─────────┬───────────┘
          │ articles pertinents
          ▼
┌─────────────────────┐
│  6. Génération      │  Contexte + Question → prompt → LLM
│  (LLM)              │  → réponse sourcée
└─────────┬───────────┘
          │ réponse + citations
          ▼
    Interface utilisateur
```

---

## 4. Les 3 types de récupérateurs (Retrievers)

### 4.1 Base de Données Vectorielle
- Les textes sont convertis en **vecteurs denses** via BERT, sentence-transformers
- Recherche par **similarité sémantique** (cosinus)
- Avantage : flexible, comprend le sens
- Inconvénient : peut retourner du bruit sémantique

### 4.2 Base de Données Graphique
- Construit une **base de connaissances** avec les relations entre entités
- Recherche par **correspondance exacte** de relations
- Avantage : très précis
- Inconvénient : pas de flexibilité sémantique

### 4.3 Base de Données SQL Classique
- Stockage structuré (tables, colonnes)
- Requêtes SQL exactes
- Avantage : efficace pour données structurées
- Inconvénient : pas de recherche sémantique

### 4.4 Solution Hybride (recommandée)
- Combine vectoriel + graphique + SQL
- Les relations d'entités sont indexées sous forme vectorielle
- Meilleur compromis flexibilité + précision

---

## 5. Processus détaillé du RAG

1. **Création de la base vectorielle**
   - Conversion du jeu de données interne en vecteurs
   - Stockage dans une base vectorielle

2. **Entrée utilisateur**
   - Requête en langage naturel

3. **Récupération de l'information**
   - Encodage de la question en vecteur
   - Scan de la base vectorielle
   - Identification des segments sémantiquement similaires

4. **Combinaison des données**
   - Les segments choisis sont combinés avec la requête
   → Création d'une **invite étendue** (prompt enrichi)

5. **Génération de texte**
   - L'invite élargie est donnée au LLM
   - Le LLM génère la réponse contextuelle finale

---

## 6. Ensembles de systèmes RAG

**Principe :** Utiliser **plusieurs récupérateurs** spécialisés sur différents corpus.

```
Sources de connaissances :
  - Wikipédia
  - Livres
  - Actualités
  - Bases de données internes
         │
         ▼
  Plusieurs récupérateurs interrogent différentes sources
         │
         ▼
  Résultats concaténés en un ensemble de candidats
         │
         ▼
  Classement par pertinence
         │
         ▼
  Sélection des meilleurs candidats
         │
         ▼
  Conditionnement du LLM → génération
```

**Avantage :** Produit un texte riche, contextuellement précis, multi-sources.

---

## 7. Concepts clés à retenir

| Concept | Définition |
|---------|------------|
| **Embedding** | Représentation vectorielle d'un texte (ex: 384 dimensions) |
| **Similarité cosinus** | Mesure de proximité entre deux vecteurs (0 à 1) |
| **Chunk** | Segment de texte de taille fixe (ex: 500 tokens) |
| **Overlap** | Chevauchement entre chunks pour préserver le contexte |
| **Top-K** | Nombre de chunks pertinents récupérés (3 à 5 recommandé) |
| **BM25** | Algorithme de recherche lexicale (mots-clés) |
| **Cross-encoder** | Modèle qui re-classe les paires (question, article) |
| **Temperature** | Contrôle de la créativité du LLM (0 = déterministe) |
| **Hallucination** | Quand le LLM invente une information |
| **Prompt** | Instruction donnée au LLM (system + user) |

---

## 8. Différence RAG vs Fine-tuning

| Aspect | RAG | Fine-tuning |
|--------|-----|-------------|
| **Objectif** | Donner accès à des documents externes | Spécialiser le modèle sur un domaine |
| **Données nécessaires** | Documents bruts (PDF, texte) | Données labellisées (questions-réponses) |
| **Coût d'entraînement** | Aucun (ingestion simple) | Élevé (GPU, temps) |
| **Mise à jour** | Immédiate (nouveau document → réindex) | Longue (ré-entraînement) |
| **Vérifiabilité** | Oui (sources citées) | Non (boîte noire) |
| **Hallucinations** | Faibles (contexte forcé) | Possibles |
| **Cas d'usage** | FAQ juridique, support client | Chatbot spécialisé, classification |

**Quand utiliser quoi ?**
- **RAG** → quand la véracité et la mise à jour sont critiques (juridique, médical)
- **Fine-tuning** → quand on veut un style ou un comportement spécifique (ton, format)
- **Les deux combinés** → souvent la meilleure solution (RAG pour les faits, fine-tuning pour le style)
