from mcp_server.core.tools.impl import breathing_exercise, journal_prompt, save_journal, get_journal, search_journal, create_reminder, list_reminders, cancel_reminder, update_reminder

def run_tool(name: str, args: dict, user_id: int = None, timezone: str = "UTC"):
    if name == "breathing_exercise":
        return breathing_exercise()
    if name == "journal_prompt":
        return journal_prompt()
    if name == "save_journal":
        return save_journal(user_id, args["content"])
    if name == "get_journal":
        return get_journal(user_id, timezone=timezone, date=args.get("date"))
    if name == "search_journal":
        return search_journal(user_id, query=args["query"], timezone=timezone)
    if name == "create_reminder":
        return create_reminder(
            user_id=user_id,
            message=args["message"],
            run_at=args["run_at"],
            timezone=timezone,
        )
    if name == "list_reminders":
        return list_reminders(user_id, timezone=timezone)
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