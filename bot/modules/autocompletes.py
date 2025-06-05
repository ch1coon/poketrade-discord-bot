import discord
from discord import app_commands
from typing import List

rarity_map = {
    "Promo": 0,
    "◊": 1,
    "◊◊": 2,
    "◊◊◊": 3,
    "◊◊◊◊": 4,
    "☆": 5,
    "☆☆": 6,
    "☆☆☆": 7,
    "♕": 8
}

reverse_rarity_map = {v: k for k, v in rarity_map.items()}

async def autocomplete_owned_cards(
        bot, 
        interaction: discord.Interaction, 
        current: str, 
        filter_rarity: int = None, 
        offered_card_id: str = None
) -> List[app_commands.Choice[str]]:
    user_id = int(interaction.user.id)

    if not hasattr(bot, "db_pool") or bot.db_pool is None:
        return []

    async with bot.db_pool.acquire() as conn:
        if filter_rarity is not None:
            query = """
            SELECT id AS card_id, name AS card_name, rarity, set_name
            FROM cards.cards
            WHERE rarity = $1;
            """
            cards = await conn.fetch(query, filter_rarity)
        else:
            query = """
            SELECT uc.card_id, uc.quantity, c.name AS card_name, c.rarity, c.set_name, uc.for_trade
            FROM users.users_cards uc
            INNER JOIN cards.cards c ON uc.card_id = c.id
            WHERE uc.discord_id = $1
            AND c.rarity BETWEEN 1 AND 5;
            """
            cards = await conn.fetch(query, user_id)

    if cards:
        filtered_cards = [card for card in cards if card["card_id"] != offered_card_id]

    card_choices = [
        app_commands.Choice(
            name=(
                f"{card['card_name']} "
                f"[{reverse_rarity_map.get(card['rarity'])}] - {card['set_name']} - Quantity: {card['quantity']} - {'🔄 Available for trade' if card['for_trade'] else '🔒 Unavailable for trade'}"
            ),
            value=str(card["card_id"])
        )
        for card in filtered_cards if current.lower() in card["card_name"].lower()
    ]

    return card_choices[:25]


async def autocomplete_all_cards(bot, interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
    if not hasattr(bot, "db_pool") or bot.db_pool is None:
        return []

    async with bot.db_pool.acquire() as conn:
        query = """
        SELECT id, name, rarity, set_name 
        FROM cards.cards
        WHERE LOWER(name) LIKE $1
        LIMIT 25;
        """
        cards = await conn.fetch(query, f"%{current.lower()}%")

    card_choices = [
        app_commands.Choice(
            name=f"{card['name']} [{reverse_rarity_map.get(card['rarity'], 'Desconhecido')}] - {card['set_name']}",
            value=str(card["id"])
        ) for card in cards
    ]

    return card_choices[:25]


async def autocomplete_tradeable_cards(bot, interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
    if not hasattr(bot, "db_pool") or bot.db_pool is None:
        return []

    async with bot.db_pool.acquire() as conn:
        query = """
        SELECT id, name, rarity, set_name 
        FROM cards.cards
        WHERE LOWER(name) LIKE $1
        AND rarity BETWEEN 1 AND 5
        LIMIT 25;
        """
        cards = await conn.fetch(query, f"%{current.lower()}%")

    card_choices = [
        app_commands.Choice(
            name=f"{card['name']} [{reverse_rarity_map.get(card['rarity'], 'Unknown')}] - {card['set_name']}",
            value=str(card["id"])
        ) for card in cards
    ]

    return card_choices
