function formatText(text) {
  return text
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\n/g, "<br>");
}

export default function MessageBubble({ role, content, sources, onSourceClick }) {
  return (
    <div className={`msg ${role}`}>
      {role === "bot" ? (
        <div dangerouslySetInnerHTML={{ __html: formatText(content) }} />
      ) : (
        <div>{content}</div>
      )}

      {sources?.length > 0 && (
        <div className="sources">
          <h4>Sources utilisées</h4>
          {sources.map((s, i) => (
            <button
              key={i}
              className="source-link"
              onClick={() => onSourceClick({ page: s.page })}
              title={`Page ${s.page} – Cliquez pour ouvrir le PDF`}
            >
              <span>📄 Art. {s.id_article} – {s.titre || "Sans titre"}</span>
              <span className="src-score">{s.score}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
