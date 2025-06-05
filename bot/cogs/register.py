import discord
import re
import logging
import os
from discord import app_commands
from discord.ext import commands
from database.db import execute_query
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO)
load_dotenv()

REGISTER_CHANNEL_ID = int(os.getenv("REGISTERCHANNELID"))
COLLECTION_CHANNEL_ID = int(os.getenv("COLLECTIONCHANNELID"))
TRADE_CHANNEL_ID = int(os.getenv("TRADECHANNELID"))

REGISTERED_ROLE_ID = int(os.getenv("REGISTEREDROLEID"))

class Register(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="register", description="Register your friendcode to make trades.")
    async def register(self, interaction: discord.Interaction, friendcode: str):
        allowed_channel_id = REGISTER_CHANNEL_ID

        if interaction.channel.id != allowed_channel_id:
            await interaction.response.send_message(
                f"⚠️ This command can only be used on <#{REGISTER_CHANNEL_ID}>.", ephemeral=True)
            return

        user_id = interaction.user.id


        if not re.match(r'^\d{16}$', friendcode):
            await interaction.response.send_message(
                "⚠️ Your friendcode must have 16 numbers.", ephemeral=True)
            return

        existing_user = execute_query("SELECT * FROM users.users WHERE discord_id = %s", (str(user_id),), fetch=True)

        if existing_user:
            await interaction.response.send_message("⚠️ You are already registered!", ephemeral=True)
            return

        try:
            execute_query("INSERT INTO users.users (discord_id, username, friend_code) VALUES (%s, %s, %s)",
                          (str(user_id), interaction.user.name, friendcode))

            try:
                member = await interaction.guild.fetch_member(user_id)
            except discord.NotFound:
                member = None

            role = interaction.guild.get_role(REGISTERED_ROLE_ID)

            if role and member:
                await member.add_roles(role)


        except Exception as e:
            await interaction.response.send_message(
                "❌ Friend code already registered! Try again", ephemeral=True)
            return


        embed = discord.Embed(
            title="✅ Registration Complete",
            description="You’ve successfully registered! Here's what to do next:",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow()
        )
        embed.set_author(name="Bot Help Center", icon_url="https://cdn.discordapp.com/avatars/1348068445861711973/27c8b5e4af3c8319a901ea9e3c05f090")
        embed.set_footer(text="Trading System", icon_url="https://cdn.discordapp.com/avatars/1348068445861711973/27c8b5e4af3c8319a901ea9e3c05f090")
        embed.set_thumbnail(url="https://cdn.discordapp.com/avatars/1348068445861711973/27c8b5e4af3c8319a901ea9e3c05f090")

        embed.add_field(name="🎮 Friend Code", value=f"`{friendcode}`", inline=False)
        embed.add_field(
            name="📘 What’s Next?",
            value="Now that you're registered, you can start managing your collection and trading with other players!",
            inline=False
        )
        embed.add_field(
            name="📌 Important Commands",
            value=(
                f"- Use the <#{COLLECTION_CHANNEL_ID}> channel to add cards to your collection and view your collection.\n"
                f"- Use the <#{TRADE_CHANNEL_ID}> channel to request trades.\n"
            ),
            inline=False
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(Register(bot))
