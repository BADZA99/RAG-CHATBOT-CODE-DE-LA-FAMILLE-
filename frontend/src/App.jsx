import { useState, useEffect, useCallback, useRef } from "react";
import Sidebar from "./components/Sidebar";
import ChatMessages from "./components/ChatMessages";
import ChatInput from "./components/ChatInput";
import PdfViewer from "./components/PdfViewer";
import { healthCheck, ingestSample, ingestPdf, sendQuestion } from "./api";

export default function App() {
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState("Connexion...");
  const [connected, setConnected] = useState(false);
  const [pdfView, setPdfView] = useState(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    healthCheck()
      .then(() => {
        setConnected(true);
        setStatus("Prêt – indexez les données pour commencer");
      })
      .catch(() => {
        setConnected(false);
        setStatus("API non disponible");
      });
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const handleIngestSample = useCallback(async () => {
    setStatus("Indexation en cours...");
    try {
      const data = await ingestSample();
      setStatus(`${data.indexed} chunks indexés (${data.articles} articles)`);
    } catch (err) {
      setStatus(err.message);
    }
  }, []);

  const handleIngestPdf = useCallback(async (file) => {
    setStatus("Indexation en cours...");
    try {
      const data = await ingestPdf(file);
      setStatus(`${data.indexed} chunks indexés (${data.articles} articles)`);
    } catch (err) {
      setStatus(err.message);
    }
  }, []);

  const handleNewChat = useCallback(() => {
    setMessages([]);
  }, []);

  const handleSend = useCallback(async (text) => {
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setLoading(true);
    setStatus("Génération de la réponse...");

    try {
      const data = await sendQuestion(text);
      setMessages((prev) => [
        ...prev,
        { role: "bot", content: data.answer, sources: data.sources || [] },
      ]);
      setStatus("Prêt");
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "bot", content: `Erreur : ${err.message}` },
      ]);
      setStatus("Erreur");
    } finally {
      setLoading(false);
    }
  }, []);

  const handleExampleClick = useCallback((question) => {
    handleSend(question);
  }, [handleSend]);

  const handleSourceClick = useCallback(({ page }) => {
    setPdfView({ page });
  }, []);

  const handleClosePdf = useCallback(() => {
    setPdfView(null);
  }, []);

  return (
    <div className="app">
      <Sidebar
        onNewChat={handleNewChat}
        onIngestSample={handleIngestSample}
        onIngestPdf={handleIngestPdf}
        status={status}
        connected={connected}
      />

      <div className="main-area">
        <header className="chat-header">
          <h1>Chatbot Juridique</h1>
          <div className="header-badge">ISI 2025-2026</div>
        </header>

        <div className="chat-container">
          <ChatMessages
            messages={messages}
            loading={loading}
            onSourceClick={handleSourceClick}
            onExampleClick={handleExampleClick}
          />
          <div ref={messagesEndRef} />

          <div className="chat-input-area">
            <ChatInput onSend={handleSend} disabled={loading} />
            <p className="disclaimer">
              Les réponses sont générées à partir du Code de la Famille. Vérifiez toujours les sources citées.
            </p>
          </div>
        </div>
      </div>

      {pdfView && (
        <PdfViewer page={pdfView.page} onClose={handleClosePdf} />
      )}
    </div>
  );
}
