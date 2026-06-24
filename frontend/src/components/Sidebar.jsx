export default function Sidebar({ onNewChat, onIngestSample, onIngestPdf, status, connected }) {
  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div className="logo">
          <span className="logo-icon">⚖️</span>
          <div className="logo-text">
            <strong>RAG Juridique</strong>
            <small>Code de la Famille du Sénégal</small>
          </div>
        </div>
      </div>

      <div className="sidebar-actions">
        <button className="sidebar-btn" onClick={onNewChat}>
          <span>+</span> Nouvelle conversation
        </button>
      </div>

      <div className="sidebar-section">
        <h3>Base de connaissances</h3>
        <button className="sidebar-btn secondary" onClick={onIngestSample}>
          Indexer données démo
        </button>
        <label className="sidebar-btn secondary upload-btn">
          Indexer un PDF
          <input type="file" accept=".pdf" hidden onChange={(e) => {
            const f = e.target.files[0];
            if (f) onIngestPdf(f);
            e.target.value = "";
          }} />
        </label>
      </div>

      <div className="sidebar-status">
        <div className={`status-dot ${connected ? "connected" : ""}`} />
        <span>{status}</span>
      </div>
    </aside>
  );
}
