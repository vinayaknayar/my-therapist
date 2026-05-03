import ast
import re
import json


def parse_tool_call(text: str):
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None, None

    dict_str = match.group(0)
    for loader in (json.loads, ast.literal_eval):
        try:
            data = loader(dict_str)
            if isinstance(data, dict) and "tool_call" in data:
                return data["tool_call"], data.get("confirmation")
        except (json.JSONDecodeError, ValueError, SyntaxError):
            continue

    return None, None