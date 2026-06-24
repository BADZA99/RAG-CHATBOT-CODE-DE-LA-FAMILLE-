export default function PdfViewer({ page, onClose }) {
  const src = `/api/viewer?page=${page}`;
  return (
    <div className="pdf-overlay">
      <div className="pdf-toolbar">
        <div className="pdf-info">
          <span>📄</span>
          <span>Code de la Famille du Sénégal</span>
        </div>
        <div className="pdf-controls">
          <span id="pdf-page-info">Page {page}</span>
          <button className="pdf-close-btn" onClick={onClose}>
            Retour au chat
          </button>
        </div>
      </div>
      <iframe
        id="pdf-viewer"
        title="Code de la Famille PDF"
        src={src}
      />
    </div>
  );
}
