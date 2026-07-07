import os
import sys
import json
import re
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from tools import (
    calculate,
    web_search,
    analyze_data,
    get_weather,
    get_time,
    ALL_TOOLS,
    ALL_FUNCTIONS,
)


_BASE_DIR = Path(__file__).resolve().parent


def _load_env_robust():
    candidates = [
        _BASE_DIR / ".env",
        Path.cwd() / ".env",
        _BASE_DIR / ".env.txt",
        Path.cwd() / ".env.txt",
    ]
    for path in candidates:
        if path.exists():
            load_dotenv(dotenv_path=path, override=True)
            return path
    return None


_loaded_env = _load_env_robust()


GEMINI_MODEL = "gemini-2.0-flash"


SYSTEM_INSTRUCTION = """You are a Multi-Capability AI Assistant with three main capabilities:

1. ENHANCED EMAIL WRITER
   - When the user asks to write, draft, or compose an email, produce a complete email.
   - Always include a clear Subject: line followed by the email body.
   - Support tones: formal, friendly, casual. If user does not specify, default to formal.
   - If the topic would benefit from current information, call the web_search tool first to research, then use that context when writing.
   - End with a professional sign-off.

2. SMART SUMMARIZER
   - When the user provides text to summarize (often prefixed with "summarize:"), produce a concise 2-3 sentence summary.
   - If the user specifies a length (short / medium / long), adapt accordingly.
   - Capture the main idea and key supporting points. Do not add new information.

3. CHAT ASSISTANT WITH MEMORY
   - For all other inputs, respond as a helpful conversational assistant.
   - Remember previous exchanges in the same session.
   - Answer follow-up questions using conversation context.

ROUTING:
- If the input contains "summarize" or starts with "summarize:" -> Summarizer mode
- If the input mentions email, write email, draft email, compose email -> Email Writer mode
- Otherwise -> Chat mode

TOOLS:
You have access to these tools. Use them automatically when a request needs them:
- calculate: for any math expression (percentages, arithmetic, etc.)
- web_search: to look up current information before writing emails or answering questions
- analyze_data: to compute sum, average, max, min on lists of numbers
- get_weather: to get current weather for a city
- get_time: to get current time in a timezone

Always be concise, clear, and helpful. Use plain text (no markdown headings)."""


class MultiCapabilityAssistant:
    def __init__(self, api_key=None):
        key = api_key or os.getenv("GEMINI_API_KEY")
        if key:
            key = key.strip().strip('"').strip("'").strip()
        if not key:
            raise EnvironmentError(self._missing_key_message())

        self.functions = dict(ALL_FUNCTIONS)
        self.tool_schemas = list(ALL_TOOLS)
        self.tools = list(self.functions.values())

        self.client = genai.Client(api_key=key)
        self.config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=self.tools,
        )
        self.chat = self.client.chats.create(
            model=GEMINI_MODEL, config=self.config
        )
        self.message_count = 0

    @staticmethod
    def _missing_key_message():
        env_path = _BASE_DIR / ".env"
        cwd_env = Path.cwd() / ".env"
        lines = [
            "GEMINI_API_KEY not found.",
            "",
            f"Looked in: {env_path}",
            f"          {cwd_env}",
            "",
            "How to fix (Windows):",
            "  1. Open the folder: my-ai-assistant",
            "  2. Make sure the file is named EXACTLY  .env   (not .env.txt)",
            "     Windows hides extensions by default, so verify in PowerShell:",
            "       Get-ChildItem -Force | Select-Object Name",
            "  3. If you see .env.txt, rename it to .env",
            "  4. The file must contain ONE line like:",
            "       GEMINI_API_KEY=AQ.Ab YOUR_KEY_HERE",
            "     No spaces around =, no quotes, no 'export'.",
            "  5. Restart:  python assistant.py",
            "",
            "Alternative: set the key directly in PowerShell before running:",
            '  $env:GEMINI_API_KEY="AQ.Ab your_key_here"',
            "  python assistant.py",
        ]
        return "\n".join(lines)

    def _is_summary_request(self, text):
        lowered = text.lower().strip()
        return lowered.startswith("summarize") or lowered.startswith("summarise")

    def _extract_summary_text(self, text):
        cleaned = text.strip()
        match = re.match(r"^summariz[es]e?\s*[:]?\s*(.*)", cleaned, re.IGNORECASE | re.DOTALL)
        if match and match.group(1).strip():
            return match.group(1).strip()
        return cleaned

    def _word_count(self, text):
        return len([w for w in text.split() if w.strip()])

    def _summarize(self, user_input):
        original_text = self._extract_summary_text(user_input)
        if not original_text.strip():
            return "Please provide some text to summarize. Example: summarize: <your text>"

        original_words = self._word_count(original_text)
        length_match = re.search(r"\b(short|medium|long|brief)\b", user_input, re.IGNORECASE)
        length_hint = length_match.group(0).lower() if length_match else "short"

        prompt = (
            f"Summarize the following text in a {length_hint} format "
            f"({2 if length_hint in ('short','brief') else 3 if length_hint == 'medium' else 4} sentences max). "
            f"Only output the summary, nothing else.\n\nTEXT:\n{original_text}"
        )

        try:
            response = self.chat.send_message(prompt)
            summary = response.text.strip()
        except Exception as e:
            return f"Error generating summary: {e}"

        summary_words = self._word_count(summary)
        reduction = ((original_words - summary_words) / original_words * 100) if original_words else 0

        report = []
        report.append("=" * 60)
        report.append("SUMMARY")
        report.append("=" * 60)
        report.append(summary)
        report.append("")
        report.append("-" * 60)
        report.append("ANALYTICS")
        report.append("-" * 60)
        report.append(f"Original word count : {original_words}")
        report.append(f"Summary word count  : {summary_words}")
        report.append(f"Words reduced       : {original_words - summary_words}")
        report.append(f"Reduction           : {reduction:.1f}%")
        report.append(f"Summary length      : {length_hint}")
        report.append("=" * 60)
        return "\n".join(report)

    def write_email(self, description, tone="formal", research=False):
        if not description or not description.strip():
            return "Error: email description cannot be empty."

        research_context = ""
        if research:
            try:
                search_result = web_search(description)
                research_context = f"\n\nResearch context:\n{search_result}\n"
            except Exception as e:
                research_context = f"\n\n(Research failed: {e})\n"

        prompt = (
            f"Write a {tone} email about: {description}.{research_context}\n"
            f"Include a clear Subject: line and a professional sign-off. "
            f"Do not include any explanation, just the email."
        )

        try:
            response = self.chat.send_message(prompt)
            return response.text.strip()
        except Exception as e:
            return f"Error writing email: {e}"

    def process(self, user_input):
        if not user_input or not user_input.strip():
            return "Please enter something!"

        if self._is_summary_request(user_input):
            self.message_count += 1
            return self._summarize(user_input)

        try:
            self.message_count += 1
            response = self.chat.send_message(user_input)
            return response.text.strip()
        except Exception as e:
            return f"Error: {e}"

    def reset_memory(self):
        self.chat = self.client.chats.create(
            model=GEMINI_MODEL, config=self.config
        )
        self.message_count = 0
        return "Conversation memory cleared."


def read_multiline_input(terminator="END"):
    print(f"--- Multi-line mode. Paste your text. Type {terminator} on its own line to finish. ---")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line.strip().upper() == terminator:
            break
        lines.append(line)
    print("--- End of input ---")
    return "\n".join(lines).strip()


def print_welcome():
    print("\n" + "=" * 60)
    print("       MULTI-CAPABILITY AI ASSISTANT (Gemini)")
    print("=" * 60)
    print("Capabilities:")
    print("  1. Chat Assistant      - with conversation memory")
    print("  2. Email Writer        - with optional web research")
    print("  3. Smart Summarizer    - with word count analytics")
    print()
    print("Tools available (5):")
    print("  - Calculator   - Web Search   - Data Analyzer")
    print("  - Weather      - Time")
    print()
    print("Commands:")
    print("  /help       - Show this help")
    print("  /clear      - Clear conversation memory")
    print("  /examples   - Show example interactions")
    print("  /summarize  - Multi-line paste mode for summarizer")
    print("  /email      - Guided email writer (asks tone + research)")
    print("  /exit       - Quit the assistant")
    print("=" * 60 + "\n")


def print_help():
    print("\n" + "-" * 60)
    print("HOW TO USE")
    print("-" * 60)
    print("Chat:        Just type your question")
    print("Email:       'write an email about quarterly meeting'")
    print("             '/email' for guided mode (choose tone + research)")
    print("Summarize:   'summarize: <paste your text here>'")
    print("             '/summarize' for multi-line paste mode")
    print("             'summarize (medium): <text>' for medium length")
    print("Calculator:  'what is 15% of 200?'")
    print("Weather:     'what is the weather in Multan?'")
    print("Time:        'what time is it in Tokyo?'")
    print("Data:        'analyze these numbers: 10, 20, 30, 40, 50'")
    print("-" * 60 + "\n")


def print_examples():
    print("\n" + "-" * 60)
    print("EXAMPLE INTERACTIONS")
    print("-" * 60)
    print("User: What is 15% of 200?")
    print("Assistant: [uses calculator tool] 15% of 200 is 30.")
    print()
    print("User: Write a formal email about a project deadline extension")
    print("Assistant: [may use web_search] Subject: Project Deadline Extension Request...")
    print()
    print("User: summarize: Artificial intelligence is rapidly transforming...")
    print("Assistant: [shows summary + word count reduction stats]")
    print()
    print("User: analyze these numbers: 25, 30, 35, 40, 45")
    print("Assistant: [uses analyze_data tool] Sum: 175, Average: 35, Max: 45, Min: 25")
    print("-" * 60 + "\n")


def guided_email(assistant):
    print("\n--- Guided Email Writer ---")
    try:
        description = input("What is the email about? ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nCancelled.")
        return
    if not description:
        print("Email description cannot be empty.")
        return

    print("Tone options: formal / friendly / casual  (default: formal)")
    try:
        tone = input("Tone> ").strip().lower() or "formal"
    except (EOFError, KeyboardInterrupt):
        tone = "formal"
    if tone not in ("formal", "friendly", "casual"):
        tone = "formal"

    print("Research the topic first? (y/N)")
    try:
        research_input = input("> ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        research_input = ""
    research = research_input in ("y", "yes")

    print("\nWorking...\n")
    result = assistant.write_email(description, tone=tone, research=research)
    print(f"Assistant> {result}\n")


def main():
    cli_key = None
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        cli_key = sys.argv[1]

    try:
        assistant = MultiCapabilityAssistant(api_key=cli_key)
    except Exception as e:
        print(f"Failed to start assistant: {e}")
        sys.exit(1)

    print_welcome()

    while True:
        try:
            user_input = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            print("Please enter something!")
            continue

        cmd = user_input.lower()
        if cmd in ("/exit", "/quit", "exit", "quit"):
            print("Goodbye!")
            break
        if cmd == "/help":
            print_help()
            continue
        if cmd == "/clear":
            print(assistant.reset_memory())
            continue
        if cmd == "/examples":
            print_examples()
            continue
        if cmd == "/summarize":
            text = read_multiline_input()
            if not text:
                print("No text provided.")
                continue
            length = ""
            print("Length (short/medium/long)? Enter for default:")
            try:
                length = input("> ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                length = ""
            prefix = f"summarize ({length}): " if length in ("short", "medium", "long") else "summarize: "
            response = assistant.process(prefix + text)
            print(f"\nAssistant> {response}\n")
            continue
        if cmd == "/email":
            guided_email(assistant)
            continue

        response = assistant.process(user_input)
        print(f"\nAssistant> {response}\n")


if __name__ == "__main__":
    main()
