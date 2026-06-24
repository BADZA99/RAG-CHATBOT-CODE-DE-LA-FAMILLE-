import MessageBubble from "./MessageBubble";
import WelcomeScreen from "./WelcomeScreen";

export default function ChatMessages({ messages, loading, onSourceClick, onExampleClick }) {
  return (
    <div className="messages">
      {messages.length === 0 && !loading && (
        <WelcomeScreen onExampleClick={onExampleClick} />
      )}
      {messages.map((m, i) => (
        <MessageBubble
          key={i}
          role={m.role}
          content={m.content}
          sources={m.sources}
          onSourceClick={onSourceClick}
        />
      ))}
      {loading && <div className="msg bot loading">Analyse en cours...</div>}
    </div>
  );
}
