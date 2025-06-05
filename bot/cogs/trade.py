import os
import discord
from discord import app_commands
from discord.ext import commands
from bot.modules.autocompletes import autocomplete_tradeable_cards
from bot.views.confirm_trade_view import ConfirmTradeView, generate_countdown


TRADE_CATEGORY_ID = int(os.getenv("TRADECATEGORYID"))

class Trade(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="trade", description="Request a card for trading")
    async def offer_trade(self, interaction: discord.Interaction, wanted_card: str):
        user_id = int(interaction.user.id)

        if not hasattr(self.bot, "db_pool") or self.bot.db_pool is None:
            await interaction.response.send_message("❌ The bot is not connected to the database!", ephemeral=True)
            return

        async with self.bot.db_pool.acquire() as conn:
            existing_request = await conn.fetchrow("""
                SELECT id FROM trades.trade_requests
                WHERE discord_id = $1 AND wanted_card_id = $2 AND status = 'P';
            """, user_id, wanted_card)

            if existing_request:
                await interaction.response.send_message("❌ You have already requested this card!", ephemeral=True)
                return

            rarity = await conn.fetchval("""
                SELECT rarity FROM cards.cards WHERE id = $1;
            """, wanted_card)

            if rarity is None:
                await interaction.response.send_message("❌ Invalid card!", ephemeral=True)
                return

            user_cards = await conn.fetch("""
                SELECT card_id FROM users.users_cards
                WHERE discord_id = $1 AND for_trade = true
                AND card_id IN (SELECT id FROM cards.cards WHERE rarity = $2);
            """, user_id, rarity)

            if not user_cards:
                await interaction.response.send_message(
                    "❌ You don't have any tradeable cards of this rarity!", ephemeral=True)
                return
            new_trade_id = await conn.fetchval("""
                INSERT INTO trades.trade_requests (discord_id, wanted_card_id, rarity, status)
                VALUES ($1, $2, $3, 'P')
                RETURNING id;
            """, user_id, wanted_card, rarity)

            user_card_ids = [r['card_id'] for r in user_cards]

            match = await conn.fetchrow("""
                SELECT tr.id as other_request_id,
                       tr.discord_id as other_user_id,
                       tr.wanted_card_id as other_wanted_card_id,
                       uc.card_id as other_offered_card_id
                FROM trades.trade_requests tr
                JOIN users.users_cards uc ON uc.card_id = $4 AND uc.discord_id = tr.discord_id
                WHERE tr.status = 'P'
                  AND tr.discord_id <> $1
                  AND tr.wanted_card_id = ANY($2::text[])
                  AND tr.rarity = $3
                  AND uc.for_trade = true
                LIMIT 1;
            """, user_id, user_card_ids, rarity, wanted_card)

            if not match:
                await interaction.response.send_message(
                    "✅ Request registered! We’ll notify you once someone with the desired card is found.",
                    ephemeral=True)
                return

            offered_card_1 = next((card['card_id'] for card in user_cards), None)
            offered_card_2 = match['other_offered_card_id']

            await conn.execute("""
                UPDATE trades.trade_requests
                SET offered_card_id = $1, status = 'M'
                WHERE id = $2;
            """, offered_card_1, new_trade_id)

            await conn.execute("""
                UPDATE trades.trade_requests
                SET offered_card_id = $1, status = 'M'
                WHERE id = $2;
            """, offered_card_2, match['other_request_id'])

            trade_match_id = await conn.fetchval("""
                INSERT INTO trades.trade_matches (
                    trade_request_1_id, trade_request_2_id,
                    discord_user_1_id, discord_user_2_id,
                    offered_card_1_id, wanted_card_1_id,
                    offered_card_2_id, wanted_card_2_id,
                    rarity, status
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 'M')
                RETURNING id;
            """,
                new_trade_id, match['other_request_id'],
                user_id, match['other_user_id'],
                offered_card_1, wanted_card,
                offered_card_2, match['other_wanted_card_id'],
                rarity
            )

            guild = interaction.guild
            category = discord.utils.get(guild.categories, id=TRADE_CATEGORY_ID)
            if not category:
                print("❌ Trade category not found!")
                return
            trade_channel = await guild.create_text_channel(
                name=f"trade-{user_id}-{match['other_user_id']}",
                category=category,
                overwrites={
                    guild.default_role: discord.PermissionOverwrite(view_channel=False),
                    interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
                    guild.get_member(match['other_user_id']): discord.PermissionOverwrite(view_channel=True, send_messages=True)
                }
            )
            view = ConfirmTradeView(self.bot, trade_channel, trade_match_id, user_id, match['other_user_id'])
            expiration_time = view.expiration_time

            await trade_channel.send(
                f"🎉 Match found between {interaction.user.mention} and "
                f"<@{match['other_user_id']}>!\n"
                f"The trade will automatically be canceled in {generate_countdown(expiration_time)} if both parties do not confirm."
            )

            await trade_channel.send(view=view)

            await interaction.response.send_message("🎉 Match found! Trade channel created successfully.", ephemeral=True)

    @offer_trade.autocomplete("wanted_card")
    async def wanted_card_autocomplete(self, interaction: discord.Interaction, current: str):
        if not hasattr(self.bot, "db_pool") or self.bot.db_pool is None:
            print("❌ ERROR: Database connection not found!")
            return []

        return await autocomplete_tradeable_cards(self.bot, interaction, current)


async def setup(bot):
    await bot.add_cog(Trade(bot))
