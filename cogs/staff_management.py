import disnake
from disnake.ext import commands

class StaffManagementCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Le Bot Discord est centré sur la Modération, les Casier, les Tickets et le Statut Infrastructure.
    # Les demandes de congés, RH, démissions, notes et organigrammes sont désormais gérés exclusivement sur le Panel Web Admin.

def setup(bot: commands.Bot):
    bot.add_cog(StaffManagementCog(bot))
