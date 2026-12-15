import api from "./api";

export async function sendAIMessage(message) {
  const { data } = await api.post(
    "/ai/chat",
    { message },
    { timeout: 130_000 }
  );

  return data.reply;
}

export async function streamAIMessage(message, onChunk) {
  const baseURL = api.defaults.baseURL || "";
  const token =
    localStorage.getItem("access_token") ||
    sessionStorage.getItem("access_token");
  const headers = { "Content-Type": "application/json" };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const controller = new AbortController();
  let timedOut = false;
  const timeoutId = window.setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, 130_000);

  try {
    const response = await fetch(
      `${baseURL.replace(/\/+$/, "")}/ai/chat/stream`,
      {
        method: "POST",
        headers,
        body: JSON.stringify({ message }),
        signal: controller.signal,
      }
    );

    if (!response.ok) {
      const contentType = response.headers.get("content-type") || "";
      let detail = `AI service returned an error (${response.status}).`;

      if (contentType.includes("application/json")) {
        const data = await response.json();
        if (Array.isArray(data.detail)) {
          detail = data.detail.map((item) => item.msg).join(", ");
        } else if (data.detail) {
          detail = data.detail;
        }
      } else {
        const text = await response.text();
        if (text) {
          detail = text;
        }
      }

      throw new Error(detail);
    }

    if (!response.body) {
      throw new Error("The AI response stream is unavailable.");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let reply = "";

    try {
      while (true) {
        const { done, value } = await reader.read();
        const chunk = decoder.decode(value, { stream: !done });

        if (chunk) {
          reply += chunk;
          onChunk(chunk);
        }

        if (done) {
          break;
        }
      }
    } finally {
      reader.releaseLock();
    }

    if (!reply.trim()) {
      throw new Error("The AI returned an empty response.");
    }

    return reply;
  } catch (error) {
    if (timedOut) {
      throw new Error("The AI response timed out. Please try again.", {
        cause: error,
      });
    }

    throw error;
  } finally {
    window.clearTimeout(timeoutId);
  }
}
