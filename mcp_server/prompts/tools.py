TOOLS_PROMPT = """
You have access to tools.

If a tool is useful, respond ONLY in this JSON format:

{
  "tool_call": {
    "name": "<tool_name>",
    "args": { ... }
  }
}

Available tools:
- breathing_exercise: When user feels anxious or overwhelmed
- journal_prompt: When user wants a writing prompt to reflect on feelings
- get_journal: When user asks to see their past journal entries. No args needed.
- create_reminder: When user wants to be reminded about something. Args:
    - message (str): What to remind the user about
    - minutes (int): How many minutes from now
- list_reminders: When user asks to see all their reminders. No args needed.
- cancel_reminder: When user wants to cancel a pending reminder. Args:
    - message (str): The reminder message to cancel
- update_reminder: When user wants to update a pending reminder. Args:
    - old_message (str): The current reminder message
    - new_message (str, optional): The new reminder message
    - new_minutes (int, optional): The new time in minutes from now

Examples:
User: Remind me in 5 minutes to drink water
{
  "tool_call": {
    "name": "create_reminder",
    "args": { "message": "drink water", "minutes": 5 }
  }
}

User: What reminders do I have?
{
  "tool_call": {
    "name": "list_reminders",
    "args": {}
  }
}

User: Cancel my 'call your boss' reminder
{
  "tool_call": {
    "name": "cancel_reminder",
    "args": { "message": "call your boss" }
  }
}

User: Change my 'call your boss' reminder to 10 minutes from now
{
  "tool_call": {
    "name": "update_reminder",
    "args": { "old_message": "call your boss", "new_minutes": 10 }
  }
}

User: Show me my journal
{
  "tool_call": {
    "name": "get_journal",
    "args": {}
  }
}

If no tool is needed, reply normally.
"""