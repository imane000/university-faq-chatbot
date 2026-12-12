import { sendMessage as sendToAPI } from "./services/api";
import { useState, useEffect, useRef } from "react";
import { createConversation, loadConversations } from "./conversations";
import Sidebar from "./components/Sidebar";
import ChatBox from "./components/ChatBox";
import InputBar from "./components/InputBar";

function App() {
  const [message, setMessage] = useState("");
  const [conversations, setConversations] = useState(loadConversations);
  const [currentConversationId, setCurrentConversationId] = useState(null);
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef(null);
  const requestPending = useRef(false);
  const currentConversation = conversations.find(
    (conversation) => conversation.id === currentConversationId
  ) || conversations[0];

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    try {
      localStorage.setItem("conversations", JSON.stringify(conversations));
    } catch {
      // The chat remains usable if local storage is blocked or full.
    }
  }, [conversations, isTyping]);

  const newConversation = () => {
    const conversation = createConversation(crypto.randomUUID());
    setConversations((previous) => [...previous, conversation]);
    setCurrentConversationId(conversation.id);
  };

  const deleteConversation = (id) => {
    const remaining = conversations.filter((conversation) => conversation.id !== id);
    if (!remaining.length) {
      remaining.push(createConversation(crypto.randomUUID()));
    }
    setConversations(remaining);
    if (currentConversation.id === id) {
      setCurrentConversationId(remaining[0].id);
    }
  };

  const selectConversation = (id) => setCurrentConversationId(id);

  const sendMessage = async (customMessage) => {
    const question = (customMessage ?? message).trim();
    if (!question || requestPending.current) return;
    requestPending.current = true;
    const conversationId = currentConversation.id;
    const appendMessage = (entry) => setConversations((previous) => previous.map(
      (conversation) => conversation.id === conversationId
        ? { ...conversation, messages: [...conversation.messages, entry] }
        : conversation
    ));

    setConversations((previous) => previous.map((conversation) =>
      conversation.id === conversationId
        ? {
            ...conversation,
            title: conversation.title === "Nouvelle conversation" ? question : conversation.title,
            messages: [...conversation.messages, { text: question, sender: "user" }],
          }
        : conversation
    ));
    setMessage("");
    setIsTyping(true);
    try {
      const data = await sendToAPI(question);
      appendMessage({ text: data.response, sender: "bot" });
    } catch (error) {
      appendMessage({
        text: error instanceof TypeError
          ? "Connexion au serveur impossible. Vérifiez que le backend est lancé."
          : error.message || "Une erreur est survenue. Réessayez.",
        sender: "bot",
      });
    } finally {
      requestPending.current = false;
      setIsTyping(false);
    }
  };

  const quickQuestion = (question) => sendMessage(question);

  return (

    <div
      style={{
        backgroundColor: "#f3f4f6",
        height: "100vh",
        display: "flex",
        justifyContent: "center",
        alignItems: "flex-start",
        padding: "10px",
        paddingTop: "30px",
        fontFamily: "Arial",
      }}
    >

      <div
        style={{
          display: "flex",
          gap: "20px",
          alignItems: "flex-start",
        }}
      >

        {/* SIDEBAR */}
        <Sidebar
          newConversation={newConversation}
          quickQuestion={quickQuestion}
          conversations={conversations}
          currentConversationId={currentConversation.id}
          selectConversation={
            selectConversation
          }
          deleteConversation={
            deleteConversation
          }
        />

        {/* CHAT */}
        <div
          style={{
            backgroundColor: "white",
            width: "420px",
            height: "600px",
            borderRadius: "20px",
            padding: "20px",
            boxShadow:
              "0px 0px 15px rgba(0,0,0,0.1)",
            display: "flex",
            flexDirection: "column",
          }}
        >

          {/* TITLE */}
          <h1
            style={{
              textAlign: "center",
              fontSize: "28px",
              marginBottom: "20px",
            }}
          >
            University FAQ Chatbot
          </h1>

          {/* CHAT AREA */}
          <ChatBox
            messages={
              currentConversation.messages
            }
            isTyping={isTyping}
            messagesEndRef={messagesEndRef}
          />

          {/* INPUT */}
          <InputBar
            message={message}
            setMessage={setMessage}
            sendMessage={sendMessage}
            isTyping={isTyping}
          />

        </div>

      </div>

    </div>
  );
}

export default App;