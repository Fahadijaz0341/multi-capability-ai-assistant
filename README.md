# Multi-Capability AI Assistant (Gemini)

A single Python program that combines chat, tools, and enhanced features powered by Google's free Gemini API.

## What It Does

The assistant intelligently routes user requests to one of three capabilities:

1. **Enhanced Email Writer** - Drafts complete emails with subject lines. Supports formal / friendly / casual tones. Optionally performs web research before writing.
2. **Smart Summarizer** - Generates 2-3 sentence summaries of pasted text. Shows word count reduction statistics. Supports short / medium / long lengths.
3. **Chat Assistant with Memory** - General conversational Q&A that remembers previous exchanges within a session.

## Tools (5 total)

The assistant has access to 5 tools that Gemini can call automatically:

| Tool           | Description                                                |
| -------------- | ---------------------------------------------------------- |
| `calculate`    | Safe arithmetic evaluation (+, -, *, /, %, **, //, parens) |
| `web_search`   | Mock web search that returns topical results              |
| `analyze_data` | Computes sum, average, max, min, count for number lists   |
| `get_weather`  | Mock weather data for major cities                        |
| `get_time`     | Real current time in any timezone                          |

## Installation

1. Clone or download this repository.
2. Create a virtual environment (optional but recommended):

   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and add your Gemini API key:

   ```bash
   cp .env.example .env
   ```

   Then edit `.env` and replace `your-gemini-api-key-here` with your real key.

## Getting a Free Gemini API Key

1. Visit **https://aistudio.google.com/apikey**
2. Sign in with a Google account.
3. Click **Create API key**.
4. Copy the generated key (starts with `AIza...`).
5. Paste it into your `.env` file:

   ```
   GEMINI_API_KEY=AIzaSy...your...key...
   ```

The free tier is generous and sufficient for this project (15 RPM, 1500 requests/day on `gemini-2.0-flash`).

## Usage

Run the assistant:

```bash
python assistant.py
```

Then start chatting. Type `/help` for usage tips, `/examples` for sample interactions, `/clear` to reset memory, or `/exit` to quit.

## Example Interactions

### Calculator

```
You> what is 15% of 200?
Assistant> 15% of 200 is 30.
```

### Email Writer (with research)

```
You> write a formal email about a project deadline extension
Assistant> Subject: Request for Project Deadline Extension

Dear [Name],

I hope this message finds you well. I am writing to formally request...
```

### Smart Summarizer (with analytics)

```
You> summarize: Artificial intelligence is rapidly transforming industries
across the globe. From healthcare to finance, organizations are leveraging
AI to automate tasks, gain insights, and improve decision making...

Assistant> ============================================================
SUMMARY
============================================================
AI is transforming industries worldwide by automating tasks and improving
decisions, with applications spanning healthcare and finance.
------------------------------------------------------------
ANALYTICS
------------------------------------------------------------
Original word count : 32
Summary word count  : 19
Words reduced       : 13
Reduction           : 40.6%
Summary length      : short
============================================================
```

### Data Analyzer

```
You> analyze these numbers: 10, 20, 30, 40, 50
Assistant> Count: 5, Sum: 150, Average: 30.0, Max: 50.0, Min: 10.0
```

### Weather

```
You> what is the weather in Multan?
Assistant> The weather in Multan is: Hot, 38C, Sunny
```

### Time

```
You> what time is it in Tokyo?
Assistant> The current time in Asia/Tokyo is 2025-07-07 14:30:15 (Monday)
```

### Chat with Memory

```
You> my name is Ahmed
Assistant> Nice to meet you, Ahmed! How can I help you today?

You> what is my name?
Assistant> Your name is Ahmed.
```

## File Structure

```
my-ai-assistant/
├── assistant.py        # Main program with MultiCapabilityAssistant class
├── tools.py            # Tool functions and schemas
├── README.md           # This file
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
└── examples.txt        # Additional usage examples
```

## Design Highlights

- **Input validation** - Empty input is rejected; commands are validated; email description and tone are checked.
- **Error handling** - All API calls and tool executions are wrapped in try/except.
- **Safe calculator** - Uses AST parsing instead of `eval()` to prevent code injection.
- **Modular structure** - Tools are isolated in `tools.py`; capabilities are methods on the assistant class.
- **Tool registry** - `self.functions` (callable dict) and `self.tool_schemas` (JSON schemas) are both registered on the assistant, matching the OpenAI-style function-calling pattern.
- **Automatic function calling** - Gemini decides which tool to invoke based on the user's request, with no manual routing.
- **Memory** - The underlying chat session retains context for follow-up questions.
- **Multi-line input** - `/summarize` enters paste mode so users can paste multi-paragraph text terminated by `END`.

## Commands

| Command      | Action                                              |
| ------------ | --------------------------------------------------- |
| `/help`      | Show usage tips                                     |
| `/examples`  | Show example interactions                           |
| `/clear`     | Reset conversation memory                           |
| `/summarize` | Multi-line paste mode for the summarizer            |
| `/email`     | Guided email writer (asks for tone + research flag) |
| `/exit`      | Quit the assistant                                  |

## Notes

- The web search and weather tools return mock data. They can be upgraded to real APIs (e.g., Google Custom Search, OpenWeatherMap) by editing `tools.py`.
- The calculator tool uses Python's `ast` module for safe evaluation; arbitrary code execution is blocked.
- Conversation memory lives only for the current session. Restarting the program clears it.

## License

Free for educational use.
