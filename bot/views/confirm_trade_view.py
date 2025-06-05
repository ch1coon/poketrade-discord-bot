import discord
from datetime import datetime, timezone, timedelta


async def get_friend_code(bot, player_id):
    async with bot.db_pool.acquire() as conn:
        row = await conn.fetchrow("SELECT friend_code FROM users.users WHERE discord_id = $1", player_id)
        return row["friend_code"] if row else "Friend code not found"


def generate_countdown(expiration_time: datetime) -> str:
    return f"<t:{int(expiration_time.timestamp())}:R>"


class ConfirmTradeView(discord.ui.View):
    def __init__(self, bot, trade_channel, trade_match_id, user_1_id, user_2_id):
        super().__init__(timeout=300)
        self.bot = bot
        self.trade_channel = trade_channel
        self.trade_match_id = trade_match_id
        self.user_1_id = user_1_id
        self.user_2_id = user_2_id
        self.confirmed_users = set()
        self.expiration_time = datetime.now(timezone.utc) + timedelta(seconds=self.timeout)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id in {self.user_1_id, self.user_2_id}

    @discord.ui.button(label="Confirm Presence", style=discord.ButtonStyle.green)
    async def confirm_trade(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.confirmed_users.add(interaction.user.id)
        await interaction.response.send_message("✅ You confirmed your presence!", ephemeral=True)

        if len(self.confirmed_users) == 2:
            player1 = await self.bot.fetch_user(self.user_1_id)
            player2 = await self.bot.fetch_user(self.user_2_id)

            async with self.bot.db_pool.acquire() as conn:
                request1 = await conn.fetchrow("""
                    SELECT 
                        u.friend_code, 
                        c.name AS card_name, 
                        c.image_url
                    FROM trades.trade_requests tr
                    JOIN users.users u ON tr.discord_id = u.discord_id
                    JOIN cards.cards c ON wanted_card_id = c.id
                    WHERE tr.discord_id = $1 AND tr.status = 'M'
                """, self.user_1_id)

                request2 = await conn.fetchrow("""
                    SELECT 
                        u.friend_code, 
                        c.name AS card_name, 
                        c.image_url
                    FROM trades.trade_requests tr
                    JOIN users.users u ON tr.discord_id = u.discord_id
                    JOIN cards.cards c ON wanted_card_id = c.id
                    WHERE tr.discord_id = $1 AND tr.status = 'M'
                """, self.user_2_id)

            await self.trade_channel.send(f"✅ Both players confirmed presence!")

            embed1 = discord.Embed(
                title=f"👤 {player1.display_name}",
                description=f"**Wants:** {request1['card_name']}\n"
                            f"📨 Friend code: `{request1['friend_code']}`",
                color=discord.Color.blue()
            )
            embed1.set_image(url=request1["image_url"])

            embed2 = discord.Embed(
                title=f"👤 {player2.display_name}",
                description=f"**Wants:** {request2['card_name']}\n"
                            f"📨 Friend code: `{request2['friend_code']}`",
                color=discord.Color.red()
            )
            embed2.set_image(url=request2["image_url"])

            class FinishTradeView(discord.ui.View):
                def __init__(self, bot, trade_channel, user_1_id, user_2_id, trade_match_id):
                    super().__init__(timeout=None)
                    self.bot = bot
                    self.trade_channel = trade_channel
                    self.user_1_id = user_1_id
                    self.user_2_id = user_2_id
                    self.trade_match_id = trade_match_id
                    self.confirmed_users = set()

                @discord.ui.button(label="Finish Trade", style=discord.ButtonStyle.green)
                async def finish_trade(self, interaction: discord.Interaction, button: discord.ui.Button):
                    self.confirmed_users.add(interaction.user.id)
                    await interaction.response.send_message("✅ You confirmed the trade. Waiting for the other player...",
                                                            ephemeral=True)

                    if len(self.confirmed_users) == 2:
                        async with self.bot.db_pool.acquire() as conn:
                            offered1 = await conn.fetchrow("""
                                SELECT offered_card_id FROM trades.trade_requests 
                                WHERE discord_id = $1 AND status = 'M'
                            """, self.user_1_id)

                            offered2 = await conn.fetchrow("""
                                SELECT offered_card_id FROM trades.trade_requests 
                                WHERE discord_id = $1 AND status = 'M'
                            """, self.user_2_id)

                            for user_id, offered in [(self.user_1_id, offered1), (self.user_2_id, offered2)]:
                                card_id = offered["offered_card_id"]
                                if card_id:
                                    await conn.execute("""
                                        UPDATE users.users_cards 
                                        SET quantity = quantity - 1 
                                        WHERE discord_id = $1 AND card_id = $2
                                    """, user_id, card_id)

                                    await conn.execute("""
                                        DELETE FROM users.users_cards 
                                        WHERE discord_id = $1 AND card_id = $2 AND quantity <= 0
                                    """, user_id, card_id)

                            await conn.execute("UPDATE trades.trade_matches SET status = 'C' WHERE id = $1;",
                                               self.trade_match_id)

                            await conn.execute(
                                "DELETE FROM trades.trade_requests WHERE discord_id = $1 AND status = 'M';",
                                self.user_1_id)
                            await conn.execute(
                                "DELETE FROM trades.trade_requests WHERE discord_id = $1 AND status = 'M';",
                                self.user_2_id)

                        await self.trade_channel.send("✅ Trade successfully completed!")
                        await self.trade_channel.delete()

            await self.trade_channel.send(embed=embed1)
            await self.trade_channel.send(embed=embed2)
            await self.trade_channel.send("Once both players have completed the trade, click the button below to finalize it.",
                                          view=FinishTradeView(self.bot, self.trade_channel, self.user_1_id,
                                                               self.user_2_id, self.trade_match_id))

