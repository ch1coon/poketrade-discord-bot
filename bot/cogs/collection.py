import discord
import logging
from database.db import execute_query
from discord import app_commands
from discord.ext import commands
from discord.ui import Button, View
from discord import Embed, ButtonStyle, Interaction
from bot.modules.autocompletes import rarity_map, autocomplete_all_cards, autocomplete_owned_cards
from bot.modules.confirmation_message import ConfirmView

logging.basicConfig(level=logging.INFO)


async def autocomplete_all(interaction: discord.Interaction, current: str):
    return await autocomplete_all_cards(interaction.client, interaction, current)


async def autocomplete_owned(interaction: discord.Interaction, current: str):
    return await autocomplete_owned_cards(interaction.client, interaction, current)

class Collection(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    from discord import app_commands


    @app_commands.command(name="addcard", description="Add new card to your collection.")
    @app_commands.autocomplete(card_name=autocomplete_all)
    async def add_card(self, interaction: discord.Interaction, card_name: str, quantity: int, for_trade: str):
        user_id = interaction.user.id

        card_data = execute_query("SELECT id, name, rarity, set_name FROM cards.cards WHERE id = %s",
                                  (card_name,), fetch=True)

        if not card_data:
            await interaction.response.send_message("⚠️ Card not found in database.",
                                                    ephemeral=True)
            return

        card_id, card_name, rarity, set_name = card_data[0]


        rarity_name = [key for key, value in rarity_map.items() if value == rarity][0]


        trade_options = {
            "Available for trade": True,
            "Unavailable for trade": False
        }


        if for_trade not in trade_options:
            await interaction.response.send_message(
                "⚠️ Invalid trade status provided. Choose between 'Available for trade' or 'Unavailable for trade'.",
                ephemeral=True)
            return


        for_trade_bool = trade_options[for_trade]


        existing_card = execute_query("SELECT * FROM users.users_cards WHERE discord_id = %s AND card_id = %s",
                                      (str(user_id), card_id), fetch=True)

        if existing_card:
            async def on_confirm(interaction: discord.Interaction):

                execute_query("""
                    UPDATE users.users_cards
                    SET quantity = quantity + %s, for_trade = %s
                    WHERE discord_id = %s AND card_id = %s
                """, (quantity, for_trade_bool, str(user_id), card_id))

                updated_card = execute_query("""
                    SELECT quantity FROM users.users_cards
                    WHERE discord_id = %s AND card_id = %s
                """, (str(user_id), card_id), fetch=True)

                if updated_card:
                    total_quantity = updated_card[0][0]
                    trade_status = "Available for trade" if for_trade_bool else "Unavailable for trade"
                    msg = (f"✅ You confirmed the update of the card `{card_name}` (Rarity: {rarity_name}, "
                           f"Set: {set_name}) to a total quantity of {total_quantity} and status `{trade_status}`.")
                else:
                    msg = "❌ Could not update the card quantity."

                await interaction.response.edit_message(content=msg, view=None)

            async def on_cancel(interaction: discord.Interaction):
                await interaction.response.edit_message(content="❌ The operation was cancelled.", view=None)

            view = ConfirmView(on_confirm, on_cancel)

            await interaction.response.send_message(
                f"⚠️ You already own the card `{card_name}` (Rarity: {rarity_name}, Set: {set_name}). "
                f"Do you want to update the quantity by {quantity}?",
                ephemeral=True,
                view=view
            )

        else:

            execute_query(
                "INSERT INTO users.users_cards (discord_id, card_id, quantity, for_trade) VALUES (%s, %s, %s, %s)",
                (str(user_id), str(card_id), quantity, for_trade_bool)
            )

            trade_status = "🔄 Available for trade" if for_trade_bool else "🔒 Unavailable for trade"


            await interaction.response.send_message(
                f"✅ Card successfully registered!\n"
                f"Card Name: **{card_name}**\n"
                f"Rarity: **{rarity_name}**\n"
                f"Set: **{set_name}**\n"
                f"Quantity: **{quantity}**\n"
                f"Trade Status: **{trade_status}**",
                ephemeral=True
            )
    @add_card.autocomplete("for_trade")
    async def for_trade_autocomplete(self, interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
        options = [
            "Available for trade",
            "Unavailable for trade"
        ]
        return [
            app_commands.Choice(name=opt, value=opt)
            for opt in options if current.lower() in opt.lower()
        ]


    @app_commands.command(name="viewcollection", description="View your collection of cards.")
    async def view_collection(self, interaction: discord.Interaction):
        user_id = interaction.user.id

        cards = execute_query("""
            SELECT c.name, uc.quantity, c.rarity, c.set_name, uc.for_trade
            FROM users.users_cards uc
            JOIN cards.cards c ON uc.card_id = c.id
            WHERE uc.discord_id = %s
            ORDER BY c.name
        """, (str(user_id),), fetch=True)

        if not cards:
            await interaction.response.send_message(
                "📭 You don't have any cards in your collection yet.",
                ephemeral=True
            )
            return

        items_per_page = 5
        total_pages = (len(cards) + items_per_page - 1) // items_per_page

        def create_embed(page: int):
            embed = Embed(
                title=f"📚 Card Collection — Page {page + 1}/{total_pages}",
                color=0x3498db
            )
            start = page * items_per_page
            end = start + items_per_page
            for name, quantity, rarity, set_name, for_trade in cards[start:end]:
                rarity_name = [key for key, value in rarity_map.items() if value == rarity][0]
                status = "✅" if for_trade else "❌"
                embed.add_field(
                    name=f"{name} — {rarity_name}",
                    value=f"Quantity: `{quantity}`\n"
                          f"Set: `{set_name}`\n"
                          f"For trade: {status}",
                    inline=False
                )
            embed.set_footer(text=f"{len(cards)} Owned cards.")
            return embed

        current_page = 0
        message = await interaction.response.send_message(
            embed=create_embed(current_page),
            ephemeral=True,
        )
        message = await interaction.original_response()

        class Paginator(View):
            def __init__(self):
                super().__init__(timeout=60)

            @discord.ui.button(label="◀️", style=ButtonStyle.secondary)
            async def go_prev(self, interaction: Interaction, button: Button):
                nonlocal current_page
                current_page = (current_page - 1) % total_pages
                await interaction.response.edit_message(embed=create_embed(current_page), view=self)

            @discord.ui.button(label="▶️", style=ButtonStyle.secondary)
            async def go_next(self, interaction: Interaction, button: Button):
                nonlocal current_page
                current_page = (current_page + 1) % total_pages
                await interaction.response.edit_message(embed=create_embed(current_page), view=self)

        await message.edit(view=Paginator())


    @app_commands.command(name="removecard", description="Remove a card from your collection")
    @app_commands.autocomplete(card_name=autocomplete_owned)
    async def remove_card(self, interaction: Interaction, card_name: str, quantity: int):
        user_id = interaction.user.id

        card_data = execute_query("""
            SELECT uc.quantity, c.name, uc.for_trade
            FROM users.users_cards uc
            JOIN cards.cards c ON uc.card_id = c.id
            WHERE uc.discord_id = %s AND uc.card_id = %s
        """, (str(user_id), card_name), fetch=True)

        if not card_data:
            await interaction.response.send_message("❌ Card not found in your collection.", ephemeral=True)
            return

        current_quantity = card_data[0]["quantity"]
        card_display_name = card_data[0]["name"]

        if quantity > current_quantity:
            await interaction.response.send_message(
                f"❌ You are trying to remove more cards than you own. You have {current_quantity}.", ephemeral=True)
            return

        if quantity < current_quantity:
            execute_query("""
                UPDATE users.users_cards SET quantity = quantity - %s
                WHERE discord_id = %s AND card_id = %s
            """, (quantity, str(user_id), card_name))

            await interaction.response.send_message(
                f"✅ Removed **{quantity}** copy(ies) of **{card_display_name}** from your collection. "
                f"You now have **{current_quantity - quantity}** left.",
                ephemeral=True)
            return

        async def on_confirm(interaction_confirm):
            execute_query("""
                DELETE FROM users.users_cards
                WHERE discord_id = %s AND card_id = %s
            """, (str(user_id), card_name))

            await interaction_confirm.response.edit_message(
                content=f"🗑️ **{card_display_name}** completely removed from your collection.", view=None)

        async def on_cancel(interaction_cancel):
            await interaction_cancel.response.edit_message(
                content="❌ Operation cancelled. No changes made.", view=None)

        view = ConfirmView(on_confirm, on_cancel)
        await interaction.response.send_message(
            f"⚠️ You are about to remove all your copies of **{card_display_name}**. Are you sure?",
            ephemeral=True,
            view=view
        )


    @app_commands.command(name="updatequantity", description="Update the quantity of a card in your collection")
    @app_commands.autocomplete(card_name=autocomplete_owned)
    async def update_quantity(self, interaction: Interaction, card_name: str, amount: int):
        user_id = interaction.user.id


        card_data = execute_query("""
            SELECT c.id AS card_id, c.name, uc.quantity
            FROM users.users_cards uc
            JOIN cards.cards c ON uc.card_id = c.id
            WHERE uc.discord_id = %s AND c.id = %s
        """, (str(user_id), card_name), fetch=True)

        if not card_data:
            await interaction.response.send_message("❌ Card not found in your collection.", ephemeral=True)
            return

        card_id = card_data[0]["card_id"]
        card_display_name = card_data[0]["name"]
        current_quantity = card_data[0]["quantity"]

        if amount == current_quantity:
            await interaction.response.send_message(
                f"⚠️ The quantity for `{card_display_name}` is already set to {amount}. No changes made.",
                ephemeral=True)
            return

        execute_query("""
            UPDATE users.users_cards
            SET quantity = %s
            WHERE discord_id = %s AND card_id = %s
        """, (amount, str(user_id), card_id))

        await interaction.response.send_message(
            f"🔁 Quantity for `{card_display_name}` updated: was {current_quantity}, now {amount}.", ephemeral=True)

    @app_commands.command(name="toggletradestatus", description="Toggle the 'for trade' status of a card")
    @app_commands.autocomplete(card_name=autocomplete_owned)
    async def toggle_trade_status(self, interaction: Interaction, card_name: str):
        user_id = interaction.user.id


        card_data = execute_query("""
            SELECT uc.card_id, c.name AS card_name, uc.for_trade
            FROM users.users_cards uc
            JOIN cards.cards c ON uc.card_id = c.id
            WHERE uc.discord_id = %s AND uc.card_id = %s
        """, (str(user_id), card_name), fetch=True)

        if not card_data:
            await interaction.response.send_message("❌ Card not found in your collection.", ephemeral=True)
            return

        card_id, real_card_name, current_status = card_data[0]
        new_status = not current_status

        async def on_confirm(interaction_confirm):
            execute_query("""
                UPDATE users.users_cards SET for_trade = %s
                WHERE discord_id = %s AND card_id = %s
            """, (new_status, str(user_id), card_id))
            status_text = "🔄 Available for trade" if new_status else "🔒 Unavailable for trade"
            await interaction_confirm.response.edit_message(
                content=f"🔄 Trade status for `{real_card_name}` set to: `{status_text}`.", view=None)

        async def on_cancel(interaction_cancel):
            await interaction_cancel.response.edit_message(
                content="❌ Trade status change cancelled.", view=None)

        view = ConfirmView(on_confirm, on_cancel)
        await interaction.response.send_message(
            f"⚠️ Do you really want to toggle the trade status of `{real_card_name}`? Current: `{'🔄 Available for trade' if current_status else '🔒 Unavailable for trade'}`",
            ephemeral=True,
            view=view
        )


async def setup(bot):
    await bot.add_cog(Collection(bot))