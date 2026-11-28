"use strict";

const chat = document.getElementById("chat");
const form = document.getElementById("chatForm");
const input = document.getElementById("messageInput");
const sendButton = document.getElementById("sendButton");
const microphoneConsent = document.getElementById("microphoneConsent");
const spokenReplies = document.getElementById("spokenReplies");
const voiceButton = document.getElementById("voiceButton");
const voiceStatus = document.getElementById("voiceStatus");
const BrowserSpeechRecognition =
  window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;
let isListening = false;

function createSessionId() {
  if (window.crypto && typeof window.crypto.randomUUID === "function") {
    return window.crypto.randomUUID();
  }

  const bytes = new Uint8Array(24);
  window.crypto.getRandomValues(bytes);
  return Array.from(bytes, (value) => value.toString(16).padStart(2, "0")).join("");
}

function getSessionId() {
  const storageKey = "jarvis_session_id";
  let sessionId = sessionStorage.getItem(storageKey);
  if (!sessionId) {
    sessionId = createSessionId();
    sessionStorage.setItem(storageKey, sessionId);
  }
  return sessionId;
}

function appendMessage(role, text) {
  const message = document.createElement("div");
  message.classList.add("message", role);
  message.textContent = text;
  chat.appendChild(message);
  chat.scrollTop = chat.scrollHeight;
}

function setSending(isSending) {
  input.disabled = isSending;
  sendButton.disabled = isSending;
  sendButton.textContent = isSending ? "Sending..." : "Send";
}

function setListening(listening) {
  isListening = listening;
  voiceButton.textContent = listening ? "Stop listening" : "Start voice input";
  voiceStatus.textContent = listening
    ? "Listening. Speak clearly, then wait for the transcript."
    : "Voice input is ready.";
}

function speakReply(text) {
  if (!spokenReplies.checked || !("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = navigator.language || "en-US";
  window.speechSynthesis.speak(utterance);
}

function initializeVoice() {
  if (!BrowserSpeechRecognition) {
    voiceStatus.textContent =
      "Voice input is not supported by this browser. Text chat remains available.";
    return;
  }

  recognition = new BrowserSpeechRecognition();
  recognition.continuous = false;
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;
  recognition.lang = navigator.language || "en-US";

  recognition.addEventListener("result", (event) => {
    const transcript = event.results[0][0].transcript.trim();
    input.value = transcript;
    voiceStatus.textContent =
      "Transcript ready. Review or edit it, then press Send.";
    input.focus();
  });

  recognition.addEventListener("error", (event) => {
    const denied = event.error === "not-allowed" || event.error === "service-not-allowed";
    voiceStatus.textContent = denied
      ? "Microphone permission was not granted. Text chat remains available."
      : `Voice input failed: ${event.error}.`;
  });

  recognition.addEventListener("end", () => {
    isListening = false;
    voiceButton.textContent = "Start voice input";
    if (voiceStatus.textContent.startsWith("Listening.")) {
      voiceStatus.textContent = "Voice input is ready.";
    }
  });

  microphoneConsent.addEventListener("change", () => {
    voiceButton.disabled = !microphoneConsent.checked;
    if (!microphoneConsent.checked) {
      if (isListening) recognition.abort();
      window.speechSynthesis?.cancel();
      voiceStatus.textContent = "Voice input is off.";
    } else {
      voiceStatus.textContent = "Voice input is ready.";
    }
  });

  voiceButton.addEventListener("click", () => {
    if (!microphoneConsent.checked) return;
    if (isListening) {
      recognition.stop();
      return;
    }

    try {
      setListening(true);
      recognition.start();
    } catch (error) {
      isListening = false;
      voiceButton.textContent = "Start voice input";
      voiceStatus.textContent = "Voice input could not start. Text chat remains available.";
    }
  });
}

async function sendMessage(message) {
  setSending(true);
  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, session_id: getSessionId() })
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "The request could not be completed.");
    }

    appendMessage("jarvis", data.reply);
    speakReply(data.reply);
  } catch (error) {
    appendMessage("error", `Jarvis is unavailable: ${error.message}`);
  } finally {
    setSending(false);
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message) return;
  appendMessage("user", message);
  input.value = "";
  sendMessage(message);
});

appendMessage("jarvis", "Jarvis online. How can I help?");
initializeVoice();
input.focus();
