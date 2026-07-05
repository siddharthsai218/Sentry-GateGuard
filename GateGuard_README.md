# Sentry-GateGuard 🛡️

A Discord bot that automates faction/role assignment for **Praveshan 2026**, replacing a manual Google Sheets workflow with a Supabase-backed, sequential round-robin assignment system.

## How it works

1. A participant fills out a Google Form
2. A Google Apps Script trigger fires on form submission
3. GateGuard receives the event and assigns the participant to a faction using round-robin logic
4. Assignment + participant data is stored in **Supabase** (Postgres)
5. The bot updates Discord roles automatically — no manual sheet-checking needed

## Tech Stack

- Python — [`discord.py`](https://discordpy.readthedocs.io/)
- Supabase (Postgres) for persistent storage
- Google Apps Script — form submission trigger/webhook

## Setup

1. Clone the repo
   ```bash
   git clone https://github.com/siddharthsai218/Sentry-GateGuard.git
   cd Sentry-GateGuard
   ```

2. Create a virtual environment and install dependencies
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Create a `.env` file (see `.env.example`) with:
   ```
   DISCORD_BOT_TOKEN=your_token_here
   SUPABASE_URL=your_supabase_url
   SUPABASE_KEY=your_supabase_key
   ```

4. Run the bot
   ```bash
   python main.py
   ```

## Why this exists

Praveshan 2026 previously relied on manually updating a Google Sheet to track faction assignments — slow, error-prone, and hard to scale. GateGuard automates the entire pipeline: form → assignment → Discord role, with no manual intervention needed.

## License

MIT
