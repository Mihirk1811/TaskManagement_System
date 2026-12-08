import api from "./api";

export async function sendAIMessage(message) {
  const { data } = await api.post(
    "/ai/chat",
    { message },
    { timeout: 130_000 }
  );

  return data.reply;
}
