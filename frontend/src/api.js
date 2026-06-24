const BASE = "";

export async function healthCheck() {
  const r = await fetch(`${BASE}/api/health`);
  return r.json();
}

export async function ingestSample() {
  const r = await fetch(`${BASE}/api/ingest?use_sample=true`, { method: "POST" });
  const data = await r.json();
  if (!r.ok) throw new Error(data.detail || "Erreur d'indexation");
  return data;
}

export async function ingestPdf(file) {
  const fd = new FormData();
  fd.append("file", file);
  const r = await fetch(`${BASE}/api/ingest`, { method: "POST", body: fd });
  const data = await r.json();
  if (!r.ok) throw new Error(data.detail || "Erreur d'indexation");
  return data;
}

export async function sendQuestion(text, top_k) {
  const body = { text };
  if (top_k) body.top_k = top_k;
  const r = await fetch(`${BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await r.json();
  if (!r.ok) throw new Error(data.detail || "Erreur serveur");
  return data;
}

export function getPdfUrl(page) {
  return `${BASE}/api/pdf#page=${page}`;
}
