from mcp_server.core.tools.impl import breathing_exercise, journal_prompt, create_reminder, list_reminders, cancel_reminder, update_reminder

def run_tool(name: str, args: dict, user_id: int = None):
    if name == "breathing_exercise":
        return breathing_exercise()
    if name == "journal_prompt":
        return journal_prompt()
    if name == "create_reminder":
        return create_reminder(
            user_id=user_id,
            message=args["message"],
            minutes=args["minutes"]
        )
    if name == "list_reminders":
        return list_reminders(user_id)
    if name == "cancel_reminder":
        return cancel_reminder(user_id, args["message"])
    if name == "update_reminder":
        return update_reminder(
            user_id,
            old_message=args["old_message"],
            new_message=args.get("new_message"),
            new_minutes=args.get("new_minutes")
        )
    raise ValueError(f"Unknown tool: {name}")