## Telegram Task Bot with SQLite and Pandas Analytics

This bot manages per-user task lists stored in SQLite and logs all user queries/commands for analytics using Pandas.

### Features
- Per-user tasks stored in SQLite: add, list, delete, clear, count, rename, find
- Query analytics with SQLite + Pandas: stats, top commands, search, CSV export
- Unit tests with pytest

### Requirements
- Python 3.10+

Install dependencies:
```bash
pip install -r requirements.txt
```

### Configuration
Create a `.env` file in the project root:
```bash
TOKEN=YOUR_TELEGRAM_BOT_TOKEN
```

The bot uses `python-dotenv` to load the token. The SQLite file `queries.db` will be created in the project root.

### Running the Bot
```bash
python bot.py
```

### Commands
- `/start` — welcome and help
- `/help` — list of commands
- `/add <text>` — add a task
- `/list` — list tasks
- `/delete <number>` — delete task by 1-based number
- `/clear` — clear all tasks
- `/count` — show number of tasks
- `/rename <number> <new text>` — rename a task
- `/find <term>` — search tasks
- `/stats` — usage statistics
- `/search_queries <term>` — search previous messages/commands
- `/export_queries` — export all queries to CSV

### Analytics Details
All messages and commands are logged into the `queries` table with a timestamp. The `analytics.py` module exposes helpers for loading data into Pandas, computing summaries, top commands, searching, and exporting.

### Testing
Run unit tests:
```bash
pytest -q
```

### Project Structure
- `bot.py` — Telegram bot handlers and command wiring
- `analytics.py` — SQLite schema, logging, analytics, and tasks CRUD
- `tests/` — pytest unit tests for analytics and tasks
- `requirements.txt` — dependencies


