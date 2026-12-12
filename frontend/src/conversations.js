export function createConversation(id = "initial") {
  return {
    id,
    title: "Nouvelle conversation",
    messages: [{ text: "Bonjour 👋", sender: "bot" }],
  };
}

export function loadConversations() {
  try {
    const saved = JSON.parse(localStorage.getItem("conversations"));
    if (Array.isArray(saved)) {
      const valid = saved.filter((conversation) =>
        conversation &&
        ["string", "number"].includes(typeof conversation.id) &&
        typeof conversation.title === "string" &&
        Array.isArray(conversation.messages) &&
        conversation.messages.every((message) =>
          message && typeof message.text === "string" &&
          ["user", "bot"].includes(message.sender)
        )
      );
      if (valid.length) return valid;
    }
  } catch {
    // Missing, invalid or unavailable local storage starts a fresh chat.
  }
  return [createConversation()];
}
