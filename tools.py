import json
import ast
import operator
from datetime import datetime
import pytz


_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval(node):
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Unsupported constant")
    if isinstance(node, ast.BinOp):
        return _OPERATORS[type(node.op)](
            _safe_eval(node.left), _safe_eval(node.right)
        )
    if isinstance(node, ast.UnaryOp):
        return _OPERATORS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("Unsupported expression")


def calculate(expression):
    try:
        tree = ast.parse(expression, mode="eval")
        result = _safe_eval(tree.body)
        return json.dumps({"expression": expression, "result": result})
    except Exception as e:
        return json.dumps({"error": f"Could not calculate: {e}"})


def web_search(query):
    mock_results = {
        "ai": "AI is transforming industries with rapid advances in LLMs, agents, and multimodal models.",
        "meeting": "Effective meetings require clear agendas, time limits, and documented action items.",
        "climate": "Global climate efforts focus on reducing emissions, renewable energy, and carbon neutrality by 2050.",
        "python": "Python 3.12 brings performance improvements, better error messages, and new typing features.",
        "business": "Modern business strategy emphasizes digital transformation, customer experience, and agility.",
        "health": "Regular exercise, balanced diet, and adequate sleep are pillars of long-term health.",
        "technology": "Emerging technologies in 2025 include AI agents, quantum computing, and edge AI.",
    }
    lower = query.lower()
    for key, val in mock_results.items():
        if key in lower:
            return json.dumps({"query": query, "results": [val]})
    generic = f"Recent information about '{query}' indicates ongoing developments and growing interest in this topic."
    return json.dumps({"query": query, "results": [generic]})


def analyze_data(data):
    try:
        if isinstance(data, str):
            cleaned = data.strip().strip("[]")
            numbers = [float(x.strip()) for x in cleaned.split(",") if x.strip()]
        elif isinstance(data, list):
            numbers = [float(x) for x in data]
        else:
            return json.dumps({"error": "Data must be a list of numbers or comma-separated string"})
        if not numbers:
            return json.dumps({"error": "No valid numbers found"})
        stats = {
            "count": len(numbers),
            "sum": sum(numbers),
            "average": sum(numbers) / len(numbers),
            "max": max(numbers),
            "min": min(numbers),
        }
        return json.dumps(stats)
    except Exception as e:
        return json.dumps({"error": f"Data analysis failed: {e}"})


def get_weather(location):
    weather_data = {
        "multan": "Hot, 38C, Sunny",
        "lahore": "Warm, 32C, Partly cloudy",
        "karachi": "Humid, 30C, Overcast",
        "islamabad": "Pleasant, 28C, Clear",
        "peshawar": "Warm, 35C, Sunny",
        "new york": "Cool, 18C, Rainy",
        "london": "Cold, 12C, Foggy",
        "dubai": "Hot, 41C, Sunny",
        "tokyo": "Mild, 22C, Cloudy",
    }
    weather = weather_data.get(location.lower(), "Unknown location")
    return json.dumps({"location": location, "weather": weather})


def get_time(timezone="UTC"):
    try:
        if timezone.upper() == "UTC":
            now = datetime.now(pytz.UTC)
        else:
            tz = pytz.timezone(timezone)
            now = datetime.now(tz)
        return json.dumps({
            "timezone": timezone,
            "time": now.strftime("%Y-%m-%d %H:%M:%S"),
            "day": now.strftime("%A"),
        })
    except Exception as e:
        return json.dumps({"error": f"Unknown timezone: {timezone}"})


calculator_tool = {
    "type": "function",
    "function": {
        "name": "calculate",
        "description": "Perform accurate mathematical calculations. Supports +, -, *, /, %, **, //, and parentheses.",
        "parameters": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Mathematical expression like '15 * 200 / 100' or '(10 + 5) * 3'"
                }
            },
            "required": ["expression"]
        }
    }
}

web_search_tool = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Search the web for current information on a topic. Returns relevant results.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query"
                }
            },
            "required": ["query"]
        }
    }
}

data_analyzer_tool = {
    "type": "function",
    "function": {
        "name": "analyze_data",
        "description": "Analyze a list of numbers and return sum, average, max, min, and count.",
        "parameters": {
            "type": "object",
            "properties": {
                "data": {
                    "type": "string",
                    "description": "Comma-separated numbers like '10, 20, 30, 40, 50'"
                }
            },
            "required": ["data"]
        }
    }
}

weather_tool = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Get current weather for a given location.",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "City name like 'Multan', 'Lahore', 'Karachi'"
                }
            },
            "required": ["location"]
        }
    }
}

time_tool = {
    "type": "function",
    "function": {
        "name": "get_time",
        "description": "Get current time in a specific timezone.",
        "parameters": {
            "type": "object",
            "properties": {
                "timezone": {
                    "type": "string",
                    "description": "Timezone like 'Asia/Karachi', 'America/New_York', 'UTC'"
                }
            },
            "required": ["timezone"]
        }
    }
}

ALL_TOOLS = [calculator_tool, web_search_tool, data_analyzer_tool, weather_tool, time_tool]
ALL_FUNCTIONS = {
    "calculate": calculate,
    "web_search": web_search,
    "analyze_data": analyze_data,
    "get_weather": get_weather,
    "get_time": get_time,
}
