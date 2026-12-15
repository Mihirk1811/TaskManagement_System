import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { Bot, LoaderCircle, Send, Sparkles, X } from "lucide-react";
import { getApiErrorMessage } from "../Services/api";
import { streamAIMessage } from "../Services/aiservice";
import "./AIChatWidget.css";

const LazyMarkdownMessage = lazy(() => import("./MarkdownMessage"));

const initialMessage = {
  role: "assistant",
  content: "Hi! I'm your Taskflow AI assistant. What can I help you with?",
};

function AIChatWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([initialMessage]);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const triggerRef = useRef(null);
  const nextMessageId = useRef(0);
  const pendingStreamText = useRef("");
  const streamFrame = useRef(null);

  useEffect(() => {
    if (isOpen) {
      inputRef.current?.focus();
    }
  }, [isOpen]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: isSending ? "auto" : "smooth",
    });
  }, [isOpen, isSending, messages]);

  useEffect(() => {
    if (!isOpen) {
      return undefined;
    }

    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        setIsOpen(false);
        triggerRef.current?.focus();
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [isOpen]);

  const appendStreamText = (responseId, text) => {
    if (!text) {
      return;
    }

    setMessages((currentMessages) =>
      currentMessages.map((currentMessage) =>
        currentMessage.id === responseId
          ? { ...currentMessage, content: currentMessage.content + text }
          : currentMessage
      )
    );
  };

  const flushStreamText = (responseId) => {
    if (streamFrame.current !== null) {
      cancelAnimationFrame(streamFrame.current);
      streamFrame.current = null;
    }

    const remainingText = pendingStreamText.current;
    pendingStreamText.current = "";
    appendStreamText(responseId, remainingText);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    const message = input.trim();
    if (!message || isSending) {
      return;
    }

    const responseId = nextMessageId.current++;
    pendingStreamText.current = "";
    streamFrame.current = null;
    setInput("");
    setMessages((currentMessages) => [
      ...currentMessages,
      { role: "user", content: message },
      {
        id: responseId,
        role: "assistant",
        content: "",
      },
    ]);
    setIsSending(true);

    try {
      await streamAIMessage(message, (chunk) => {
        pendingStreamText.current += chunk;

        if (streamFrame.current !== null) {
          return;
        }

        streamFrame.current = requestAnimationFrame(() => {
          streamFrame.current = null;
          const nextText = pendingStreamText.current;
          pendingStreamText.current = "";
          appendStreamText(responseId, nextText);
        });
      });
      flushStreamText(responseId);
    } catch (error) {
      flushStreamText(responseId);

      const errorMessage = {
        id: nextMessageId.current++,
        role: "assistant",
        isError: true,
        content: getApiErrorMessage(error, "Unable to get an AI response."),
      };

      setMessages((currentMessages) => {
        const response = currentMessages.find(
          (currentMessage) => currentMessage.id === responseId
        );
        const messagesWithResponse =
          response && !response.content
            ? currentMessages.filter(
                (currentMessage) => currentMessage.id !== responseId
              )
            : currentMessages;

        return [
          ...messagesWithResponse,
          errorMessage,
        ];
      });
    } finally {
      setIsSending(false);
      inputRef.current?.focus();
    }
  };

  const closeChat = () => {
    setIsOpen(false);
    triggerRef.current?.focus();
  };

  return (
    <div className="ai-chat-widget">
      {isOpen && (
        <section
          className="ai-chat-panel"
          id="ai-chat-panel"
          role="dialog"
          aria-modal="false"
          aria-labelledby="ai-chat-title"
        >
          <header className="ai-chat-header">
            <span className="ai-chat-avatar" aria-hidden="true">
              <Bot size={21} />
            </span>
            <div className="ai-chat-heading">
              <h2 id="ai-chat-title">Taskflow AI</h2>
              <p><span className="ai-status-dot" /> Powered by Ollama</p>
            </div>
            <button
              className="ai-chat-close"
              type="button"
              aria-label="Close AI assistant"
              onClick={closeChat}
            >
              <X size={19} aria-hidden="true" />
            </button>
          </header>

          <div className="ai-chat-messages" aria-live="polite">
            {messages.map((message, index) => (
              <div
                className={`ai-chat-message ai-chat-message-${message.role}${message.isError ? " is-error" : ""}`}
                key={message.id ?? `${message.role}-${index}`}
              >
                {message.role === "assistant" && !message.isError ? (
                  <Suspense fallback={message.content}>
                    <LazyMarkdownMessage content={message.content} />
                  </Suspense>
                ) : (
                  message.content
                )}
              </div>
            ))}
            {isSending && !messages[messages.length - 1]?.content && (
              <div className="ai-chat-message ai-chat-message-assistant ai-chat-typing">
                <LoaderCircle size={16} aria-hidden="true" />
                <span>Thinking...</span>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <form className="ai-chat-form" onSubmit={handleSubmit}>
            <label className="ai-chat-input-label" htmlFor="ai-chat-input">
              Message the AI assistant
            </label>
            <textarea
              id="ai-chat-input"
              ref={inputRef}
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  event.currentTarget.form.requestSubmit();
                }
              }}
              placeholder="Ask about planning or managing tasks…"
              rows={2}
              maxLength={4000}
            />
            <button
              className="ai-chat-send"
              type="submit"
              aria-label="Send message"
              disabled={!input.trim() || isSending}
            >
              <Send size={17} aria-hidden="true" />
            </button>
            <p className="ai-chat-hint">Enter to send · Shift + Enter for a new line</p>
          </form>
        </section>
      )}

      <button
        ref={triggerRef}
        className={`ai-chat-trigger${isOpen ? " is-open" : ""}`}
        type="button"
        aria-label={isOpen ? "Close AI assistant" : "Open AI assistant"}
        aria-expanded={isOpen}
        aria-controls="ai-chat-panel"
        onClick={() => setIsOpen((open) => !open)}
      >
        {isOpen
          ? <X size={22} aria-hidden="true" />
          : <><Sparkles size={19} aria-hidden="true" /><span>Ask AI</span></>}
      </button>
    </div>
  );
}

export default AIChatWidget;
