import assert from "node:assert/strict";
import { after, test } from "node:test";
import React from "react";
import { renderToString } from "react-dom/server";
import { createServer } from "vite";

const server = await createServer({ server: { middlewareMode: true } });
const { default: App } = await server.ssrLoadModule("/src/App.jsx");
const { sendMessage } = await server.ssrLoadModule("/src/services/api.js");
const originalFetch = globalThis.fetch;
after(async () => {
  globalThis.fetch = originalFetch;
  delete globalThis.localStorage;
  await server.close();
});

for (const [label, saved] of [
  ["first visit", null],
  ["all conversations removed", "[]"],
  ["corrupt JSON", "{broken"],
  ["invalid stored conversation", '[{"id":1,"title":"Bad","messages":[null]}]'],
  ["original conversation deleted", JSON.stringify([
    { id: 123, title: "Retained chat", messages: [{ text: "Bonjour", sender: "bot" }] },
  ])],
]) {
  test(`React renders after ${label}`, () => {
    globalThis.localStorage = { getItem: () => saved };
    const html = renderToString(React.createElement(App));
    assert.match(html, /University FAQ Chatbot/);
    assert.match(html, /Bonjour/);
  });
}

test("React renders when local storage is blocked", () => {
  globalThis.localStorage = { getItem() { throw new Error("Blocked"); } };
  assert.match(renderToString(React.createElement(App)), /University FAQ Chatbot/);
});

test("API errors are surfaced instead of rendered as undefined answers", async () => {
  globalThis.fetch = async () => new Response(JSON.stringify({ detail: "Clé Groq absente." }), {
    status: 503, headers: { "Content-Type": "application/json" },
  });
  await assert.rejects(sendMessage("Bonjour"), /Clé Groq absente/);
});

test("A valid API response reaches the chat", async () => {
  globalThis.fetch = async () => new Response(JSON.stringify({ response: "Bonjour !" }));
  assert.deepEqual(await sendMessage("Bonjour"), { response: "Bonjour !" });
});
