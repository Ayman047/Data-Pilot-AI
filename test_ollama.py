
import ollama

response = ollama.chat(
    model="qwen3:4b",
    messages=[
        {
            "role": "user",
            "content": "You are DataPilot AI. Introduce yourself in three sentences."
        }
    ]
)

print(response["message"]["content"])
