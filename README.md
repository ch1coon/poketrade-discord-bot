# PokéTrade Discord Bot

A Discord bot to manage Pokemon card trades between players. Built with Python, `discord.py`, and PostgreSQL.

## Features

- Player registration with friend code.
- Manual addition of card collections.
- Trade requests with:
  - Desired card
  - Offered card will be automatically selected based on rarity and your cards avaliable for trade.

- Automatic matchmaking between compatible players.
- Creates private channels for negotiation.
- Supports Discord slash commands.

## Requirements

- Python 3.9+
- PostgreSQL
- Discord bot token

## Installation

Clone the repository:

```bash
git clone https://github.com/your-username/poketrade-discord-bot.git
cd poketrade-discord-bot
```
Create and activate a virtual environment;

Install dependencies:

```pip install -r requirements.txt```

Database creation command
```python setup_db.py```

Make your .env file with your database credentials and Discord bot token;


Run command
```python -m bot.bot```