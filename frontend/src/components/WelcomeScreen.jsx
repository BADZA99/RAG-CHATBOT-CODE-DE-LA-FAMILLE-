const EXAMPLES = [
  "Quelles sont les conditions d'âge pour se marier au Sénégal ?",
  "Quels sont les empêchements au mariage ?",
  "Comment établir la filiation d'un enfant ?",
  "Qui obtient la garde des enfants en cas de divorce ?",
];

export default function WelcomeScreen({ onExampleClick }) {
  return (
    <div className="welcome">
      <div className="welcome-icon">⚖️</div>
      <h2>Bienvenue sur le Chatbot Juridique</h2>
      <p>
        Posez une question sur le <strong>Code de la Famille du Sénégal</strong> en langage naturel.
      </p>
      <div className="welcome-examples">
        {EXAMPLES.map((q) => (
          <button key={q} className="example-btn" onClick={() => onExampleClick(q)}>
            {q}
          </button>
        ))}
      </div>
    </div>
  );
}
