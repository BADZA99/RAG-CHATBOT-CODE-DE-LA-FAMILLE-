import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import os

COLORS = {
    'blue': '#2563EB',
    'purple': '#7C3AED',
    'green': '#16A34A',
    'red': '#9B1C1C',
    'orange': '#EA580C',
    'teal': '#0D9488',
    'gray': '#475569',
    'lgray': '#94A3B8',
    'bg': '#F8FAFC',
    'white': '#FFFFFF',
    'dark': '#1E293B',
}
OUT = "C:\\Users\\pndia\\OneDrive\\Desktop\\COUR SECOND SEMESTRE M2\\COUR IA\\Pratique\\rag_code_famille\\graphiques"
os.makedirs(OUT, exist_ok=True)

def box(ax, x, y, w, h, text, color='#2563EB', text_color='white', fontsize=10, bold=True, alpha=0.9):
    r = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.1",
                                  facecolor=color, edgecolor='none', alpha=alpha)
    ax.add_patch(r)
    ax.text(x+w/2, y+h/2, text, ha='center', va='center', fontsize=fontsize,
            color=text_color, fontweight='bold' if bold else 'normal')

def arrow(ax, x1, y1, x2, y2, color='#94A3B8'):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=color, lw=2))

# ---- 1. Architecture globale ----
fig, ax = plt.subplots(figsize=(14, 7))
ax.set_xlim(0, 14)
ax.set_ylim(0, 7)
ax.axis('off')
fig.patch.set_facecolor(COLORS['bg'])

ax.text(7, 6.6, 'Architecture globale - RAG Code de la Famille', ha='center', fontsize=18,
        fontweight='bold', color=COLORS['purple'])
ax.text(7, 6.2, '2 pipelines : ingestion (offline) et inference (temps reel)', ha='center',
        fontsize=12, color=COLORS['gray'])

# Pipeline ingestion
ax.text(0.5, 5.5, 'Pipeline d\'ingestion (offline - une seule fois)', fontsize=13,
        fontweight='bold', color=COLORS['blue'])
ing_steps = ['PDF\nCode Famille', 'Extraction\n(fitz + regex)', 'Segmentation\n(chunks 500 tok)',
             'Vectorisation\n(384 dims)', 'Indexation\nChromaDB + BM25', 'Base\nVectorielle']
ing_x = [1, 3.2, 5.2, 7.2, 9.2, 11.2]
for i, (step, x) in enumerate(zip(ing_steps, ing_x)):
    c = [COLORS['gray'], COLORS['blue'], COLORS['teal'], COLORS['purple'], COLORS['orange'], COLORS['green']]
    box(ax, x, 4.2, 1.6, 1.0, step, c[i], 'white', 9)
for i in range(len(ing_x)-1):
    arrow(ax, ing_x[i]+1.6, 4.7, ing_x[i+1], 4.7)

# Pipeline inference
ax.text(0.5, 2.8, 'Pipeline d\'inference (temps reel - a chaque question)', fontsize=13,
        fontweight='bold', color=COLORS['purple'])
inf_steps = ['Question\nutilisateur', 'Recherche\n(vector search)', 'Contexte\n+ Prompt', 'LLM\n(Mistral/OpenAI)', 'Reponse\ncitee + sources']
inf_x = [1, 3.5, 6, 8.5, 11]
for i, (step, x) in enumerate(zip(inf_steps, inf_x)):
    c = [COLORS['dark'], COLORS['purple'], COLORS['orange'], COLORS['red'] if i == 3 else COLORS['blue'], COLORS['green']]
    box(ax, x, 1.5, 1.8, 1.0, step, c[i], 'white', 9)
for i in range(len(inf_x)-1):
    arrow(ax, inf_x[i]+1.8, 2.0, inf_x[i+1], 2.0)

# Lien entre les pipelines
arrow(ax, 12.0, 4.2, 12.0, 2.5, COLORS['lgray'])
ax.text(12.3, 3.3, 'persistance', fontsize=9, color=COLORS['lgray'], rotation=90)

# Legend
legends = [mpatches.Patch(color=c, label=l) for c, l in
           [(COLORS['blue'], 'Ingestion'), (COLORS['purple'], 'Inference'),
            (COLORS['green'], 'Stockage'), (COLORS['orange'], 'Generation')]]
ax.legend(handles=legends, loc='lower center', bbox_to_anchor=(0.5, 0.02), ncol=4, fontsize=10)
plt.subplots_adjust(bottom=0.08)
plt.savefig(os.path.join(OUT, 'architecture_globale.png'), dpi=150, bbox_inches='tight')
plt.close()

# ---- 2. Pipeline ingestion detaille ----
fig, ax = plt.subplots(figsize=(14, 6))
ax.set_xlim(0, 14)
ax.set_ylim(0, 6)
ax.axis('off')
fig.patch.set_facecolor(COLORS['bg'])

ax.text(7, 5.6, 'Pipeline d\'ingestion - 4 services', ha='center', fontsize=16,
        fontweight='bold', color=COLORS['dark'])
ax.text(7, 5.2, 'Du PDF brut aux vecteurs indexes dans ChromaDB', ha='center', fontsize=11, color=COLORS['gray'])

services = [
    ('Service 1\nExtraction', 'PyMuPDF (fitz)\nRegex: Art. X, Article X\nNettoyage', COLORS['blue']),
    ('Service 2\nSegmentation', 'Chunks 500 tokens\nOverlap 75 tokens\nPreserve metadata', COLORS['teal']),
    ('Service 3\nVectorisation', 'paraphrase-multilingual\nMiniLM-L12-v2\n384 dimensions', COLORS['purple']),
    ('Service 4\nIndexation', 'ChromaDB (persistant)\n+ BM25 index\nStockage disque', COLORS['orange']),
]

for i, (title, desc, color) in enumerate(services):
    x = 0.5 + i * 3.5
    r = mpatches.FancyBboxPatch((x, 1.5), 3.0, 3.0, boxstyle="round,pad=0.2",
                                  facecolor=color, edgecolor='none', alpha=0.12)
    ax.add_patch(r)
    ax.text(x+1.5, 3.8, title, ha='center', va='center', fontsize=13, fontweight='bold', color=color)
    ax.text(x+1.5, 2.6, desc, ha='center', va='center', fontsize=9, color=COLORS['gray'])
    # Step number
    circle = plt.Circle((x+0.3, 4.0), 0.2, color=color, ec='white', lw=2)
    ax.add_patch(circle)
    ax.text(x+0.3, 4.0, str(i+1), ha='center', va='center', fontsize=10, fontweight='bold', color='white')

for i in range(3):
    arrow(ax, 3.5*(i+1), 3.0, 3.5*(i+1)+0.5, 3.0)

# Input/Output labels
ax.text(0.3, 1.0, 'Entree: CODE-DE-LA-FAMILLE.pdf', fontsize=10, fontweight='bold', color=COLORS['gray'])
ax.text(9.5, 1.0, 'Sortie:', fontsize=10, fontweight='bold', color=COLORS['gray'])
ax.text(10.3, 1.0, 'chroma_data/ (vecteurs persists)', fontsize=10, color=COLORS['green'])

plt.savefig(os.path.join(OUT, 'pipeline_ingestion.png'), dpi=150, bbox_inches='tight')
plt.close()

# ---- 3. Pipeline inference ----
fig, ax = plt.subplots(figsize=(14, 6))
ax.set_xlim(0, 14)
ax.set_ylim(0, 6)
ax.axis('off')
fig.patch.set_facecolor(COLORS['bg'])

ax.text(7, 5.6, 'Pipeline d\'inference - a chaque question utilisateur', ha='center', fontsize=16,
        fontweight='bold', color=COLORS['dark'])

steps = [
    ('Question', 'Utilisateur\nsaisit une\nquestion', COLORS['dark']),
    ('Service 5\nRecherche', 'Vectorisation question\nCosine similarity\n(opt.) BM25 hybride\n(opt.) Reranking\nTop-K articles', COLORS['purple']),
    ('Service 6\nReponse', 'Contexte construit\nPrompt system + user\nLLM generation\nReponse avec sources', COLORS['blue']),
    ('Reponse', 'Texte juridique\nArticles cites\nPages source', COLORS['green']),
]

for i, (title, desc, color) in enumerate(steps):
    x = 0.5 + i * 3.5
    r = mpatches.FancyBboxPatch((x, 1.5), 3.0, 3.5, boxstyle="round,pad=0.2",
                                  facecolor=color, edgecolor='none', alpha=0.12)
    ax.add_patch(r)
    ax.text(x+1.5, 4.2, title, ha='center', va='center', fontsize=13, fontweight='bold', color=color)
    ax.text(x+1.5, 2.8, desc, ha='center', va='center', fontsize=9, color=COLORS['gray'])

for i in range(3):
    arrow(ax, 3.5*(i+1), 3.2, 3.5*(i+1)+0.5, 3.2)

# Database reference
box(ax, 4.5, 0.5, 2.5, 0.6, 'Base vectorielle ChromaDB + BM25', COLORS['gray'], 'white', 9)
ax.plot([7, 7], [1.1, 1.5], color=COLORS['lgray'], lw=1.5, linestyle='--')
ax.plot([4.5, 4.5], [1.1, 1.5], color=COLORS['lgray'], lw=1.5, linestyle='--')

plt.savefig(os.path.join(OUT, 'pipeline_inference.png'), dpi=150, bbox_inches='tight')
plt.close()

# ---- 4. Fonctionnement du RAG (schema concept) ----
fig, ax = plt.subplots(figsize=(12, 6))
ax.set_xlim(0, 12)
ax.set_ylim(0, 6)
ax.axis('off')
fig.patch.set_facecolor(COLORS['bg'])

ax.text(6, 5.6, 'Fonctionnement du RAG', ha='center', fontsize=18, fontweight='bold', color=COLORS['purple'])
ax.text(6, 5.2, 'Retrieval (recherche) + Augmented (contexte) + Generation (LLM)', ha='center', fontsize=11, color=COLORS['gray'])

# Left side: Without RAG
r1 = mpatches.FancyBboxPatch((0.5, 1.5), 4.5, 3.0, boxstyle="round,pad=0.2",
                              facecolor=COLORS['red'], edgecolor='none', alpha=0.08)
ax.add_patch(r1)
ax.text(2.75, 4.0, 'SANS RAG (LLM seul)', ha='center', fontsize=13, fontweight='bold', color=COLORS['red'])
ax.text(2.75, 3.2, 'Question: "Quel est l\'age legal du mariage?"', ha='center', fontsize=9, color=COLORS['gray'])
ax.text(2.75, 2.6, '▶ LLM repond de memoire', ha='center', fontsize=10, color=COLORS['dark'])
ax.text(2.75, 2.2, '▶ Risque d\'hallucination eleve', ha='center', fontsize=10, color=COLORS['red'])
ax.text(2.75, 1.8, '▶ Aucune source verifiable', ha='center', fontsize=10, color=COLORS['red'])

# Right side: With RAG
r2 = mpatches.FancyBboxPatch((7, 1.5), 4.5, 3.0, boxstyle="round,pad=0.2",
                              facecolor=COLORS['green'], edgecolor='none', alpha=0.08)
ax.add_patch(r2)
ax.text(9.25, 4.0, 'AVEC RAG', ha='center', fontsize=13, fontweight='bold', color=COLORS['green'])
ax.text(9.25, 3.2, 'Question: "Quel est l\'age legal du mariage?"', ha='center', fontsize=9, color=COLORS['gray'])
ax.text(9.25, 2.6, '▶ ChromaDB retrouve Art. 111, 112', ha='center', fontsize=10, color=COLORS['dark'])
ax.text(9.25, 2.2, '▶ LLM repond avec contexte + sources', ha='center', fontsize=10, color=COLORS['green'])
ax.text(9.25, 1.8, '▶ Citations: Article 111 (page 23)', ha='center', fontsize=10, color=COLORS['green'])

# Arrow in middle
ax.annotate('', xy=(6.8, 3.0), xytext=(5.2, 3.0),
            arrowprops=dict(arrowstyle='->', color=COLORS['lgray'], lw=2))
ax.text(6, 3.3, 'RAG', ha='center', fontsize=12, fontweight='bold', color=COLORS['purple'])

plt.savefig(os.path.join(OUT, 'rag_concept.png'), dpi=150, bbox_inches='tight')
plt.close()

# ---- 5. Prompt structure ----
fig, ax = plt.subplots(figsize=(10, 7))
ax.set_xlim(0, 10)
ax.set_ylim(0, 7)
ax.axis('off')
fig.patch.set_facecolor(COLORS['bg'])

ax.text(5, 6.7, 'Structure du prompt LLM', ha='center', fontsize=16, fontweight='bold', color=COLORS['dark'])

# System prompt
r1 = mpatches.FancyBboxPatch((0.5, 4.5), 9.0, 2.0, boxstyle="round,pad=0.15",
                              facecolor=COLORS['blue'], alpha=0.1)
ax.add_patch(r1)
ax.text(5, 6.0, 'SYSTEM', ha='center', fontsize=11, fontweight='bold', color=COLORS['blue'])
ax.text(0.8, 5.5, 'Vous etes un expert juridique specialise dans le Code de la Famille du Senegal.', fontsize=9, color=COLORS['dark'])
ax.text(0.8, 5.1, 'REGLE ABSOLUE : Ne repondez qu\'a partir des articles fournis ci-dessous.', fontsize=9, color=COLORS['red'], fontweight='bold')
ax.text(0.8, 4.7, 'N\'utilisez JAMAIS vos connaissances personnelles.', fontsize=9, color=COLORS['red'])

# User prompt
r2 = mpatches.FancyBboxPatch((0.5, 1.5), 9.0, 2.5, boxstyle="round,pad=0.15",
                              facecolor=COLORS['purple'], alpha=0.1)
ax.add_patch(r2)
ax.text(5, 3.6, 'USER', ha='center', fontsize=11, fontweight='bold', color=COLORS['purple'])
ax.text(0.8, 3.2, 'Voici les SEULS articles que vous etes autorise a utiliser :', fontsize=9, color=COLORS['dark'])
ax.text(0.8, 2.8, 'Article 111 - Conditions de fond (Page 23)', fontsize=9, color=COLORS['green'], fontweight='bold')
ax.text(0.8, 2.5, '   "Le mariage ne peut etre contracte sans le consentement..."', fontsize=8, color=COLORS['gray'])
ax.text(0.8, 2.1, 'Article 112 - Age legal (Page 23)', fontsize=9, color=COLORS['green'], fontweight='bold')
ax.text(0.8, 1.8, '   "L\'homme doit etre age d\'au moins 18 ans..."', fontsize=8, color=COLORS['gray'])

# Question
r3 = mpatches.FancyBboxPatch((0.5, 0.5), 9.0, 0.8, boxstyle="round,pad=0.15",
                              facecolor=COLORS['orange'], alpha=0.1)
ax.add_patch(r3)
ax.text(0.8, 0.85, 'Question : Quelles sont les conditions d\'age pour se marier au Senegal ?', fontsize=9, color=COLORS['dark'])
ax.text(0.8, 0.55, 'Rappel : N\'utilisez que les articles ci-dessus.', fontsize=8, color=COLORS['red'])

# Labels on the left
ax.text(-0.1, 1.5, 'Entree', fontsize=15, fontweight='bold', color=COLORS['gray'],
        rotation=90, va='center')

plt.savefig(os.path.join(OUT, 'prompt_structure.png'), dpi=150, bbox_inches='tight')
plt.close()

# ---- 6. Vector search visualization ----
fig, ax = plt.subplots(figsize=(10, 6))
ax.set_xlim(-10, 10)
ax.set_ylim(-10, 10)
ax.set_aspect('equal')
fig.patch.set_facecolor(COLORS['bg'])

ax.text(0, 9.2, 'Recherche vectorielle - Similarite cosinus', ha='center', fontsize=16,
        fontweight='bold', color=COLORS['purple'])

# Generate random points
np.random.seed(42)
n = 80
points = np.random.randn(n, 2)
for i in range(n):
    dist = np.linalg.norm(points[i])
    if dist > 4:
        points[i] *= 3.5 / dist * np.random.uniform(0.6, 1.0)

# Query point
query = np.array([2.0, 1.5])

# Classification of points
dists = np.linalg.norm(points - query, axis=1)
top3 = np.argsort(dists)[:3]
nearby = np.argsort(dists)[3:12]
far = np.argsort(dists)[12:]

# Draw far (gray)
for i in far:
    ax.plot(points[i, 0], points[i, 1], 'o', color=COLORS['lgray'], alpha=0.3, markersize=5)

# Draw nearby (light blue)
for i in nearby:
    ax.plot(points[i, 0], points[i, 1], 'o', color=COLORS['blue'], alpha=0.5, markersize=7)

# Draw top 3 (green)
for i in top3:
    ax.plot(points[i, 0], points[i, 1], 'o', color=COLORS['green'], alpha=0.9, markersize=10)
    ax.text(points[i, 0]+0.3, points[i, 1]+0.3, f'Top-{list(top3).index(i)+1}',
            fontsize=10, fontweight='bold', color=COLORS['green'])

# Query
ax.plot(query[0], query[1], 'D', color=COLORS['red'], markersize=12, zorder=5)
ax.text(query[0]-1.2, query[1]+0.8, 'Question\n(vecteur)', fontsize=11,
        fontweight='bold', color=COLORS['red'], ha='center')

# Cosine similarity formula
ax.text(0, -7, 'sim(Q, D) = cos(Q, D) = (Q·D) / (||Q|| × ||D||)', fontsize=13,
        ha='center', color=COLORS['dark'], fontweight='bold',
        bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

# Legend
leg = [mpatches.Patch(color=c, label=l)
       for c, l in [(COLORS['red'], 'Question'), (COLORS['green'], 'Top-3 resultats'),
                     (COLORS['blue'], 'Proches'), (COLORS['lgray'], 'Non pertinents')]]
ax.legend(handles=leg, loc='lower center', bbox_to_anchor=(0.5, -0.15), ncol=4, fontsize=9)
ax.set_facecolor(COLORS['bg'])
ax.set_xticks([])
ax.set_yticks([])
plt.subplots_adjust(bottom=0.15)
plt.savefig(os.path.join(OUT, 'vector_search.png'), dpi=150, bbox_inches='tight')
plt.close()

# ---- 7. Hybrid Search concept ----
fig, ax = plt.subplots(figsize=(10, 5))
ax.set_xlim(0, 10)
ax.set_ylim(0, 5)
ax.axis('off')
fig.patch.set_facecolor(COLORS['bg'])

ax.text(5, 4.6, 'Hybrid Search: Vectoriel + BM25', ha='center', fontsize=16,
        fontweight='bold', color=COLORS['purple'])

# Vector search box
r1 = mpatches.FancyBboxPatch((0.5, 2.0), 4.0, 2.0, boxstyle="round,pad=0.15",
                              facecolor=COLORS['blue'], alpha=0.1)
ax.add_patch(r1)
ax.text(2.5, 3.5, 'Recherche vectorielle', ha='center', fontsize=13, fontweight='bold', color=COLORS['blue'])
ax.text(2.5, 3.0, 'Similarite semantique', ha='center', fontsize=10, color=COLORS['gray'])
ax.text(2.5, 2.6, '"age legal" ∼ "conditions mariage"', ha='center', fontsize=9, color=COLORS['dark'])
ax.text(2.5, 2.3, 'score_vectoriel = 0.85', ha='center', fontsize=10, color=COLORS['blue'])

# BM25 box
r2 = mpatches.FancyBboxPatch((5.5, 2.0), 4.0, 2.0, boxstyle="round,pad=0.15",
                              facecolor=COLORS['orange'], alpha=0.1)
ax.add_patch(r2)
ax.text(7.5, 3.5, 'Recherche BM25', ha='center', fontsize=13, fontweight='bold', color=COLORS['orange'])
ax.text(7.5, 3.0, 'Correspondance lexicale', ha='center', fontsize=10, color=COLORS['gray'])
ax.text(7.5, 2.6, '"age" + "legal" + "mariage"', ha='center', fontsize=9, color=COLORS['dark'])
ax.text(7.5, 2.3, 'score_bm25 = 12.4', ha='center', fontsize=10, color=COLORS['orange'])

# Formula
ax.text(5, 1.3, 'score_final = 0.7 × score_vectoriel + 0.3 × score_bm25_normalise', ha='center',
        fontsize=12, fontweight='bold', color=COLORS['dark'],
        bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

ax.text(5, 0.5, 'α = 0.7 (poids vectoriel) | 1-α = 0.3 (poids BM25)', ha='center',
        fontsize=11, color=COLORS['gray'])

plt.savefig(os.path.join(OUT, 'hybrid_search.png'), dpi=150, bbox_inches='tight')
plt.close()

# ---- 8. Services overview (horizontal) ----
fig, ax = plt.subplots(figsize=(14, 3.5))
ax.set_xlim(0, 14)
ax.set_ylim(0, 3.5)
ax.axis('off')
fig.patch.set_facecolor(COLORS['bg'])

ax.text(7, 3.1, 'Les 6 services du systeme', ha='center', fontsize=15, fontweight='bold', color=COLORS['dark'])

svcs = [
    ('S1', 'Extraction', 'PDF → JSON\nart. structures', COLORS['blue']),
    ('S2', 'Segmentation', 'Art. → chunks\n500 tok, overlap', COLORS['teal']),
    ('S3', 'Vectorisation', 'Texte → vecteur\n384 dimensions', COLORS['purple']),
    ('S4', 'Indexation', 'Vecteurs → ChromaDB\n+ BM25', COLORS['orange']),
    ('S5', 'Recherche', 'Question → Top-K\nsimilarite cosinus', COLORS['green']),
    ('S6', 'Reponse', 'Contexte → LLM\nreponse citee', COLORS['red']),
]

for i, (num, name, desc, color) in enumerate(svcs):
    x = 0.3 + i * 2.3
    box(ax, x, 1.6, 2.0, 0.5, f'{num}: {name}', color, 'white', 10)
    ax.text(x+1.0, 1.0, desc, ha='center', fontsize=8, color=COLORS['gray'])

# Arrows
for i in range(5):
    arrow(ax, 2.3*(i+1), 1.85, 2.3*(i+1)+0.3, 1.85)

plt.savefig(os.path.join(OUT, 'services_overview.png'), dpi=150, bbox_inches='tight')
plt.close()

print("Tous les diagrammes ont ete generes dans", OUT)
