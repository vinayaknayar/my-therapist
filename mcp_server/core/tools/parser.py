import ast
import re
import json

def parse_tool_call(text: str):
    # The LLM can sometimes return a tool call wrapped in other text.
    # We'll try to extract the dictionary part of the string.
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None

    dict_str = match.group(0)
    try:
        # First, try to parse with json.loads for strict JSON
        data = json.loads(dict_str)
        if isinstance(data, dict) and "tool_call" in data:
            return data["tool_call"]
    except json.JSONDecodeError:
        # If json.loads fails, fall back to ast.literal_eval for Python dicts
        try:
            data = ast.literal_eval(dict_str)
            if isinstance(data, dict) and "tool_call" in data:
                return data["tool_call"]
        except (ValueError, SyntaxError):
            return None

    return None