import discord
from discord.ui import View, Button

class ConfirmView(View):
    def __init__(self, on_confirm, on_cancel, timeout=60):
        super().__init__(timeout=timeout)
        self.on_confirm = on_confirm
        self.on_cancel = on_cancel

        self.confirm_button = Button(label="Confirm", style=discord.ButtonStyle.green)
        self.cancel_button = Button(label="Cancel", style=discord.ButtonStyle.red)

        self.confirm_button.callback = self.confirm
        self.cancel_button.callback = self.cancel

        self.add_item(self.confirm_button)
        self.add_item(self.cancel_button)

    async def confirm(self, interaction: discord.Interaction):
            await self.on_confirm(interaction)

    async def cancel(self, interaction: discord.Interaction):
            await self.on_cancel(interaction)