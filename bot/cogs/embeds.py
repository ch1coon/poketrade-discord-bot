import os
import discord
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv

load_dotenv()

REGISTER_CHANNEL_ID = int(os.getenv("REGISTERCHANNELID"))
COLLECTION_CHANNEL_ID = int(os.getenv("COLLECTIONCHANNELID"))
TRADE_CHANNEL_ID = int(os.getenv("TRADECHANNELID"))

class EmbedSender(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="sendembed", description="Send an onboarding embed to the appropriate channel.")
    @app_commands.describe(embed_type="Which embed to send")
    async def send_embed(self, interaction: discord.Interaction, embed_type: str):
        await interaction.response.defer(ephemeral=True)

        embed = None
        target_channel = None

        if embed_type == "register":
            embed = discord.Embed(
                title="📋 Player Registration",
                description="Welcome! To join the trading system, you need to register first.\n\nUse the `/register` command followed by your **16-digit friend code**.",
                color=discord.Color.blue(),
            )
            embed.set_author(name="Bot Help Center", icon_url="https://cdn.discordapp.com/avatars/1348068445861711973/27c8b5e4af3c8319a901ea9e3c05f090")
            embed.set_footer(text="Registration System", icon_url="https://cdn.discordapp.com/avatars/1348068445861711973/27c8b5e4af3c8319a901ea9e3c05f090")
            embed.set_thumbnail(url="https://cdn.discordapp.com/avatars/1348068445861711973/27c8b5e4af3c8319a901ea9e3c05f090")
            embed.add_field(name="❓ How to Register", value="Type the command: \n`/register "
                                                            "friendcode: <number>`\nReplace the `<number>` with "
                                                            "your actual friend code.")
            embed.add_field(name="📌 Note", value="The `<number>` must be exactly **16 numeric digits**, with no spaces or dashes.")

            target_channel = self.bot.get_channel(REGISTER_CHANNEL_ID)

        elif embed_type == "collection":
            embed = discord.Embed(
                title="📁 Collection Commands",
                description="This channel is for managing your personal card collection.\nUse the commands below to keep your inventory updated.",
                color=discord.Color.purple(),
            )
            embed.set_author(name="Collection Center", icon_url="https://cdn.discordapp.com/avatars/1348068445861711973/27c8b5e4af3c8319a901ea9e3c05f090")
            embed.set_footer(text="Card Collection System", icon_url="https://cdn.discordapp.com/avatars/1348068445861711973/27c8b5e4af3c8319a901ea9e3c05f090")
            embed.set_thumbnail(url="https://cdn.discordapp.com/avatars/1348068445861711973/27c8b5e4af3c8319a901ea9e3c05f090")

            embed.add_field(
                name="➕ Add a New Card",
                value="`/addcard card_name:<card_name> quantity:<number>`\nAdd a new card to your collection.\n",
                inline=False
            )
            embed.add_field(
                name="📋 View Your Collection",
                value="`/viewcollection`\nTo see all your owned cards.",
                inline=False
            )
            embed.add_field(
                name="🗑️ Remove a Card",
                value="`/removecard card_name:<card_name> quantity:<number>`\nTo delete or decrease the quantity of a "
                      "card from your collection.",
                inline=False
            )
            embed.add_field(
                name="🔁 Update Quantity",
                value="`/updatequantity card_name:<card_name> amount:<new_quantity>`\nTo change the quantity of a "
                      "card in your collection.",
                inline=False
            )
            embed.add_field(
                name="🔄 Toggle Trade Status",
                value="`/toggletradestatus card_name:<card_name>`\nSwitch the trade status of a card between "
                      "available for trade and not available for trade.",
                inline=False
            )

            target_channel = self.bot.get_channel(COLLECTION_CHANNEL_ID)

        elif embed_type == "trade":
            embed = discord.Embed(
                title="🔄 Trade Commands",
                description="Use this channel to initiate card trades with other players.",
                color=discord.Color.orange(),
            )
            embed.set_author(name="Trade Center", icon_url="https://cdn.discordapp.com/avatars/1348068445861711973/27c8b5e4af3c8319a901ea9e3c05f090")
            embed.set_footer(text="Trading System", icon_url="https://cdn.discordapp.com/avatars/1348068445861711973/27c8b5e4af3c8319a901ea9e3c05f090")
            embed.set_thumbnail(url="https://cdn.discordapp.com/avatars/1348068445861711973/27c8b5e4af3c8319a901ea9e3c05f090")

            embed.add_field(
                name="💬 Start a Trade",
                value="`/trade want:<card_name> offer:<your_card>`\nFind a player who has the card you want and wants the one you're offering.",
                inline=False
            )

            embed.add_field(
                name="📌 Reminder",
                value="You must have both cards registered in your collection before requesting a trade.",
                inline=False
            )


            target_channel = self.bot.get_channel(TRADE_CHANNEL_ID)

        else:
            await interaction.followup.send("Unknown embed type.", ephemeral=True)
            return

        if target_channel and embed:
            await target_channel.send(embed=embed)
            await interaction.followup.send(f"Embed sent to {target_channel.mention}", ephemeral=True)
        else:
            await interaction.followup.send("Failed to send embed.", ephemeral=True)

    @send_embed.autocomplete("embed_type")
    async def embed_type_autocomplete(self, interaction: discord.Interaction, current: str):
        options = ["register", "collection", "trade",]
        return [
            app_commands.Choice(name=opt, value=opt)
            for opt in options if current.lower() in opt.lower()
        ]

async def setup(bot):
    await bot.add_cog(EmbedSender(bot))
