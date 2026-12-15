
import httpx

OLLAMA_URL = "http://localhost:11434"

CHAT_MODEL = "llama3.2"
EMBEDDING_MODEL = "nomic-embed-text"

# Chat settings
temperature = 0.7
context_window = 4096
top_p = 0.9

# Token tracking
total_input_tokens = 0
total_output_tokens = 0

messages = [
    {
        "role": "system",
        "content": "You are a helpful AI assistant. Explain technical concepts in simple language."
    }
]


def show_help():
    print("""
Available commands:

/temperature 0.2   Change temperature
/context 8192      Change context window
/top_p 0.9         Change top-p
/embed some text   Generate text embeddings
/help              Show commands
/exit              Exit chat
""")


def show_settings():
    print("\n----- Current Settings -----")
    print("Temperature:", temperature)
    print("Context Window:", context_window)
    print("Top-p:", top_p)
    print("Chat Model:", CHAT_MODEL)
    print("Embedding Model:", EMBEDDING_MODEL)
    print("----------------------------\n")


def generate_embedding(text):
    url = f"{OLLAMA_URL}/api/embed"

    payload = {
        "model": EMBEDDING_MODEL,
        "input": text
    }

    response = httpx.post(
        url,
        json=payload,
        timeout=120.0
    )

    response.raise_for_status()

    result = response.json()

    embedding = result["embeddings"][0]

    print("\n----- Embedding Result -----")
    print("Text:", text)
    print("Vector dimensions:", len(embedding))
    print("First 8 values:", embedding[:8])
    print("----------------------------\n")


def chat_with_ollama():

    global total_input_tokens
    global total_output_tokens

    url = f"{OLLAMA_URL}/api/chat"

    payload = {
        "model": CHAT_MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": temperature,
            "num_ctx": context_window,
            "top_p": top_p
        }
    }

    response = httpx.post(
        url,
        json=payload,
        timeout=120.0
    )

    response.raise_for_status()

    result = response.json()

    reply = result["message"]["content"]

    input_tokens = result.get("prompt_eval_count", 0)
    output_tokens = result.get("eval_count", 0)

    total_input_tokens += input_tokens
    total_output_tokens += output_tokens

    messages.append({
        "role": "assistant",
        "content": reply
    })

    print("\nAI:", reply)

    print("\n----- Token Usage -----")
    print("Input tokens:", input_tokens)
    print("Output tokens:", output_tokens)
    print("Total tokens:", input_tokens + output_tokens)

    print("\n----- Session Usage -----")
    print("Total input:", total_input_tokens)
    print("Total output:", total_output_tokens)
    print("Total session tokens:",
          total_input_tokens + total_output_tokens)

    print("\n----- Model Settings -----")
    print("Temperature:", temperature)
    print("Context Window:", context_window)
    print("Top-p:", top_p)
    print("-----------------------\n")


def chat():

    global temperature
    global context_window
    global top_p

    print("\n===== Ollama Advanced Chat CLI =====")

    show_settings()
    show_help()

    while True:

        user_input = input("You: ").strip()

        if not user_input:
            continue

        if user_input == "/exit":
            print("\nChat ended.")
            print("Session tokens:",
                  total_input_tokens + total_output_tokens)
            break

        if user_input == "/help":
            show_help()
            continue

        if user_input == "/temperature":
            print("Usage: /temperature 0.7")
            continue

        if user_input.startswith("/temperature "):
            try:
                value = float(user_input.split(maxsplit=1)[1])

                if not 0 <= value <= 2:
                    print("Temperature must be between 0 and 2.")
                    continue

                temperature = value
                print("Temperature updated:", temperature)

            except ValueError:
                print("Enter a valid number.")

            continue

        if user_input.startswith("/context "):
            try:
                value = int(user_input.split(maxsplit=1)[1])

                if value < 512:
                    print("Context must be at least 512.")
                    continue

                context_window = value
                print("Context window updated:", context_window)

            except ValueError:
                print("Enter a valid integer.")

            continue

        if user_input.startswith("/top_p "):
            try:
                value = float(user_input.split(maxsplit=1)[1])

                if not 0 <= value <= 1:
                    print("Top-p must be between 0 and 1.")
                    continue

                top_p = value
                print("Top-p updated:", top_p)

            except ValueError:
                print("Enter a valid number.")

            continue

        if user_input.startswith("/embed "):
            text_to_embed = user_input[len("/embed "):].strip()

            if not text_to_embed:
                print("Please provide text to embed.")
                continue

            try:
                generate_embedding(text_to_embed)

            except httpx.HTTPError as error:
                print("Embedding error:", error)

            continue

        messages.append({
            "role": "user",
            "content": user_input
        })

        try:
            chat_with_ollama()

        except httpx.HTTPError as error:
            messages.pop()
            print("Chat error:", error)


if __name__ == "__main__":
    chat()
