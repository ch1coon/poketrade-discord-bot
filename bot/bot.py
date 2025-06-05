import asyncpg
import discord
import os
import asyncio
from discord.ext import commands
from dotenv import load_dotenv


load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = os.getenv("GUILD_ID")
DATABASE_URL = os.getenv("DATABASE_URL")
COGS_DIR = os.path.join(os.path.dirname(__file__), "cogs")

intents = discord.Intents.default()
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"✅ Bot connected as {bot.user}!")
    try:
        if GUILD_ID:
            guild = discord.Object(id=int(GUILD_ID))
            bot.tree.copy_global_to(guild=guild)
            await bot.tree.sync(guild=guild)
            print("✅ Commands synchronized with the server!")
        else:
            await bot.tree.sync()
            print("✅ Commands synchronized  Globally!")
    except Exception as e:
        print(f"❌ Error synchronizing commands: {e}")

async def setup_database():
    bot.db_pool = await asyncpg.create_pool(dsn=DATABASE_URL)

async def load_cogs():
    for filename in os.listdir("./bot/cogs"):
        if filename.endswith(".py") and filename != "__init__.py":
            await bot.load_extension(f"bot.cogs.{filename[:-3]}")

async def main():
    async with bot:
        await setup_database()
        await load_cogs()
        await bot.start(TOKEN)




if __name__ == "__main__":
    asyncio.run(main())
