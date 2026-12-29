import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

def ask_tutor(prompt, history):
    key = os.getenv("OPENAI_API_KEY")
    if key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=key)
            messages = [{"role": "system", "content": "You are a clear, encouraging study tutor. Explain concepts step by step, use examples, and help students learn rather than simply giving unexplained answers. For code, provide correct fenced code blocks. Keep answers age-appropriate."}]
            messages.extend(history)
            messages.append({"role": "user", "content": prompt})
            response = client.chat.completions.create(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"), messages=messages, temperature=0.4)
            return response.choices[0].message.content, "openai"
        except Exception as e:
         print("OpenAI API Error:", type(e).__name__, str(e))
    return "AI service error. Please check the VS Code terminal.", "error"

    return demo_reply(prompt), "demo"


def demo_reply(prompt):
    q = prompt.strip()
    return ("**Demo tutor mode** — add `OPENAI_API_KEY` to your `.env` file and restart the server for AI-powered replies.\n\n"
            "Here’s a useful way to approach your question:\n\n"
            "1. **Identify the idea:** What definition, rule, or goal is the question testing?\n"
            "2. **Work one step at a time:** Write down what you know, then apply one rule at a time.\n"
            "3. **Check your result:** Substitute your answer back in or test the code with a small example.\n\n"
            f"You asked: *{q[:500]}*\n\nOnce configured, I can give a tailored explanation, examples, and follow-up help.")
