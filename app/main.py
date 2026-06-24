import json
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.config import DATA_DIR, PDF_PATH, STATIC_DIR, logger
from app.models import QuestionRequest
from app.services import extraction, indexation, reponse, recherche, segmentation, vectorisation

app = FastAPI(
    title="Chatbot RAG - Code de la Famille",
    description="Système RAG juridique sénégalais – ISI 2025-2026",
    version="1.0.0",
)

logger.info("Démarrage de l'API RAG – Code de la Famille")

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def home():
    index = STATIC_DIR / "index.html"
    if index.exists():
        return FileResponse(index)
    return {"message": "API RAG Code de la Famille – utilisez /docs"}


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.get("/api/viewer", response_class=HTMLResponse)
async def pdf_viewer(page: int = Query(1)):
    return HTMLResponse(f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>
<style>
  body{{margin:0;background:#333;display:flex;flex-direction:column;height:100vh;}}
  #toolbar{{background:#1a1a1a;color:#fff;padding:8px 16px;display:flex;align-items:center;gap:12px;font-family:sans-serif;font-size:14px;}}
  #toolbar button{{background:#444;color:#fff;border:none;padding:6px 14px;border-radius:4px;cursor:pointer;font-size:13px;}}
  #toolbar button:hover{{background:#666;}}
  #page-num{{width:50px;text-align:center;padding:4px;border-radius:3px;border:1px solid #555;background:#222;color:#fff;font-size:13px;}}
  #canvas-container{{flex:1;overflow:auto;display:flex;justify-content:center;padding:16px;}}
  canvas{{box-shadow:0 2px 12px rgba(0,0,0,.5);}}
</style></head><body>
<div id="toolbar">
  <button onclick="prevPage()">&larr; Precedent</button>
  <input id="page-num" type="number" value="{page}" min="1" onchange="goPage(this.value)">
  <span>/ <span id="page-count">?</span></span>
  <button onclick="nextPage()">Suivant &rarr;</button>
  <span style="margin-left:auto;opacity:.7;">Page {page}</span>
</div>
<div id="canvas-container"><canvas id="pdf-canvas"></canvas></div>
<script>
pdfjsLib.GlobalWorkerOptions.workerSrc='https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
let pdfDoc=null,pageNum={page},pending=null,rendering=false;
const c=document.getElementById('pdf-canvas'),ctx=c.getContext('2d');
async function loadPDF(){{
  pdfDoc=await pdfjsLib.getDocument('/api/pdf').promise;
  document.getElementById('page-count').textContent=pdfDoc.numPages;
  renderPage(pageNum);
}}
function renderPage(num){{
  rendering=true;pageNum=num;
  pdfDoc.getPage(num).then(p=>{{
    const vp=p.getViewport({{scale:1.5}});
    c.height=vp.height;c.width=vp.width;
    p.render({{canvasContext:ctx,viewport:vp}}).promise.then(()=>{{rendering=false;if(pending!==null){{renderPage(pending);pending=null;}}}});
  }});
}}
function queue(n){{if(rendering){{pending=n;}}else{{renderPage(n);}}}}
function prevPage(){{if(pageNum<=1)return;pageNum--;document.getElementById('page-num').value=pageNum;queue(pageNum);}}
function nextPage(){{if(pageNum>=pdfDoc.numPages)return;pageNum++;document.getElementById('page-num').value=pageNum;queue(pageNum);}}
function goPage(n){{n=parseInt(n);if(n<1||n>pdfDoc.numPages)return;pageNum=n;queue(n);}}
loadPDF();
</script></body></html>""")

@app.get("/api/pdf")
async def get_pdf():
    if not PDF_PATH.exists():
        raise HTTPException(404, "PDF non trouvé. Placez CODE-DE-LA-FAMILLE.pdf dans data/")
    return FileResponse(PDF_PATH, media_type="application/pdf", headers={"Content-Disposition": "inline"})


@app.post("/api/extract")
async def extract_pdf(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Fichier PDF requis")
    return extraction.extract(file)


@app.post("/api/segment")
async def segment_articles(data: dict):
    return segmentation.segment(data)


@app.post("/api/vectorize")
async def vectorize_chunks(data: dict):
    return vectorisation.vectorize(data)


@app.post("/api/index")
async def index_chunks(data: dict):
    return indexation.index(data)


@app.post("/api/search")
async def search_question(body: QuestionRequest):
    return recherche.search(body.text, top_k=body.top_k)


@app.post("/api/chat")
async def chat_with_llm(body: QuestionRequest):
    return reponse.generate(body.text, top_k=body.top_k)


class _PathUpload:
    def __init__(self, path: Path):
        self.file = open(path, "rb")
        self.filename = path.name


@app.post("/api/ingest")
async def ingest_pipeline(file: UploadFile = File(None), use_sample: bool = False):
    """Pipeline complet : extraction → segmentation → vectorisation → indexation."""
    if use_sample:
        sample_path = DATA_DIR / "sample_articles.json"
        if not sample_path.exists():
            raise HTTPException(404, "sample_articles.json introuvable")
        with open(sample_path, encoding="utf-8") as f:
            articles_data = json.load(f)
    elif file and file.filename:
        pdf_bytes = await file.read()
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        PDF_PATH.write_bytes(pdf_bytes)

        class _BytesUpload:
            def __init__(self, data: bytes):
                import io

                self.file = io.BytesIO(data)
                self.filename = file.filename

        articles_data = extraction.extract(_BytesUpload(pdf_bytes))
    elif PDF_PATH.exists():
        upload = _PathUpload(PDF_PATH)
        try:
            articles_data = extraction.extract(upload)
        finally:
            upload.file.close()
    else:
        raise HTTPException(
            400,
            "Fournissez un PDF, use_sample=true, ou placez CODE-DE-LA-FAMILLE.pdf dans data/",
        )

    segmented = segmentation.segment(articles_data)
    vectorized = vectorisation.vectorize(segmented)
    indexed = indexation.index({**vectorized, "recreate": True})

    return {
        "articles": articles_data.get("count", len(articles_data.get("articles", []))),
        "chunks": segmented["count"],
        "indexed": indexed["indexed"],
        "collection": indexed["collection"],
    }
