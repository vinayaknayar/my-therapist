def wrap_tool_with_llm(tool_name: str, tool_result: str) -> str:
    """
    Wraps a tool result with an empathetic, context-aware LLM-style message.
    """
    if tool_name == "breathing_exercise":
        return (
            "I understand that you’re feeling short of breath. Let’s try a calming exercise together:\n\n"
            f"{tool_result}\n\n"
            "You’re not alone—take your time, and let me know how you feel after."
        )
    if tool_name == "journal_prompt":
        return (
            "Writing can help you process your feelings. Here’s a prompt to get started:\n\n"
            f"{tool_result}\n\n"
            "Take your time, and share anything you’d like."
        )
    if tool_name == "save_journal":
        return "I’ve saved that to your journal. It takes courage to put feelings into words — well done."
    if tool_name == "get_journal":
        return f"{tool_result}"
    if tool_name == "create_reminder":
        return (
            f"I've set a reminder for you: {tool_result}\n\n"
            "I'll check in with you when it's time. If you need to change or cancel it, just let me know!"
        )
    if tool_name == "list_reminders":
        return (
            "Here are all your reminders:\n\n"
            f"{tool_result}\n\n"
            "If you want to cancel or update any, just let me know!"
        )
    if tool_name == "cancel_reminder":
        return (
            f"{tool_result}\n\nIf you want to set a new reminder, just tell me!"
        )
    if tool_name == "update_reminder":
        return (
            f"{tool_result}\n\nYour reminder has been updated. If you need anything else, let me know!"
        )
    # Default fallback
    return tool_result
