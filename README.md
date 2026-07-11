# PICO

PICO is a personal AI companion on Telegram. Think of it as a dear diary — always available to listen, help you reflect, and keep you on track.

## What PICO can do

**Emotional support**
Just talk. PICO listens without judgment, asks gentle follow-up questions, and adapts its tone based on how you're feeling — whether you're stressed, sad, or just want to chat.

**Journaling**
- `/journal` — guided journaling flow where PICO helps you articulate your thoughts and saves a polished entry
- Ask PICO to show your past entries anytime ("show me my journal", "entries from last week")
- Search entries by theme or emotion ("when did I last feel anxious?", "entries about work stress") using semantic search powered by Gemini embeddings

**Reminders**
- Set reminders in natural language ("remind me to call mom tomorrow at 5pm", "in 10 minutes check the oven")
- PICO resolves relative times using your local timezone
- Reminders are delivered with Done / Snooze 10 min buttons
- List or cancel reminders anytime

**Daily check-in**
PICO sends a gentle check-in every evening at 10pm in your local timezone, inviting you to journal about your day.

**Timezone-aware**
- Set your timezone with `/timezone` — PICO will use it for all reminders and journal timestamps
- On first start, PICO automatically prompts you to set your timezone

## Commands

| Command | Description |
|---|---|
| `/start` | Start PICO and set your timezone |
| `/journal` | Begin a guided journal entry |
| `/timezone` | Change your timezone |
| `/help` | Show available commands |

## Architecture

```
Telegram Bot (python-telegram-bot)
        ↓
MCP Server (FastAPI)
        ↓
Gemini 2.5 Flash (primary LLM) / Groq llama-3.3-70b (fallback)
        ↓
PostgreSQL (users, messages, reminders, journal entries)
```

- **Bot** — handles Telegram updates, scheduler for reminders and daily check-ins
- **MCP Server** — intent detection, prompt building, tool dispatch, conversation memory
- **LLM** — Gemini 2.5 Flash for chat and tool calls; Gemini text-embedding-004 for journal semantic search

## Deployment

Deployed on [Fly.io](https://fly.io) with three services:
- `pico-mcp` — FastAPI backend (Singapore region)
- `pico-ai-bot-vn` — Telegram polling bot (Singapore region)
- `pico-db-vn` — Managed PostgreSQL

## Local development

```bash
cp .env.example .env  # fill in TELEGRAM_BOT_TOKEN, GEMINI_API_KEY, GROQ_API_KEY
docker compose up --build
```
