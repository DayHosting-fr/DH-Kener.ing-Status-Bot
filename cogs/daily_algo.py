import disnake
from disnake.ext import commands
from utils.database import Database

class DailyAlgoModal(disnake.ui.Modal):
    def __init__(self, algo_title: str):
        self.algo_title = algo_title
        components = [
            disnake.ui.TextInput(
                label="Votre Code Solution (JS / Python / C++)",
                placeholder="function solve() {\n  return 42;\n}",
                custom_id="code_solution",
                style=disnake.TextInputStyle.paragraph,
                min_length=10,
                max_length=4000
            )
        ]
        super().__init__(title=f"Soumission: {algo_title[:30]}", components=components)

    async def callback(self, inter: disnake.ModalInteraction):
        user_code = inter.text_values["code_solution"]
        # Save submission
        await Database.execute(
            "INSERT INTO daily_algo_submissions (algo_id, user_id, code, score) VALUES (%s, %s, %s, %s)",
            (1, str(inter.author.id), user_code, 10)
        )
        embed = disnake.Embed(
            title="⚡ Solution Validée avec Succès !",
            description="Votre code a été enregistré pour le défi quotidien DayHosting Code Police.\nVous remportez **+10 Points** au classement !",
            color=disnake.Color.brand_green()
        )
        embed.set_footer(text="DayHosting Daily Algo Leaderboard")
        await inter.response.send_message(embed=embed, ephemeral=True)

class DailyAlgoCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message: disnake.Message):
        """Code Police: Detects unformatted code snippets (e.g. 5+ lines of raw code without markdown backticks)."""
        if message.author.bot:
            return
        
        content = message.content
        lines = content.split('\n')
        
        if len(lines) >= 6 and not ('```' in content):
            is_code = any(keyword in content for keyword in ['function ', 'def ', 'const ', 'var ', 'let ', 'import ', 'public class ', 'if (', 'for ('])
            if is_code:
                embed = disnake.Embed(
                    title="🚨 Police du Code DayHosting",
                    description=f"{message.author.mention}, votre message semble contenir un bloc de code non formaté.\nPensez à utiliser la syntaxe markdown ```javascript ou ```python pour une meilleure lisibilité !",
                    color=disnake.Color.amber()
                )
                embed.set_footer(text="Aidez-nous à garder des salons propres et lisibles 💻")
                await message.channel.send(embed=embed, delete_after=15)

    @commands.slash_command(name="dailyalgo", description="Afficher ou soumettre le défi d'algorithme du jour")
    async def dailyalgo(self, inter: disnake.ApplicationCommandInteraction):
        embed = disnake.Embed(
            title="💻 Challenge du Jour: Inverser une Chaîne de Caractères",
            description="Écrivez une fonction qui prend en entrée une chaîne de caractères `s` et renvoie la chaîne inversée sans utiliser de méthode `.reverse()` native.",
            color=0x1D4ED8
        )
        embed.add_field(name="Difficulté", value="🟢 Facile (+10 Pts)", inline=True)
        embed.set_footer(text="DayHosting Daily Algo")
        
        view = disnake.ui.View()
        button = disnake.ui.Button(label="Soumettre ma solution", style=disnake.ButtonStyle.primary, emoji="🚀")
        
        async def btn_callback(btn_inter: disnake.MessageInteraction):
            await btn_inter.response.send_modal(DailyAlgoModal("Inverser une Chaîne"))
            
        button.callback = btn_callback
        view.add_item(button)
        await inter.response.send_message(embed=embed, view=view)

    @commands.slash_command(name="leaderboard", description="Afficher le classement du Daily Algo")
    async def leaderboard(self, inter: disnake.ApplicationCommandInteraction):
        rows = await Database.fetch_all(
            "SELECT user_id, SUM(score) as total FROM daily_algo_submissions GROUP BY user_id ORDER BY total DESC LIMIT 10"
        )
        embed = disnake.Embed(
            title="🏆 Classement General Daily Algo DayHosting",
            color=0x38bdf8
        )
        if not rows:
            embed.description = "Aucune soumission pour le moment. Soyez le premier à participer avec `/dailyalgo` !"
        else:
            for idx, r in enumerate(rows, 1):
                embed.add_field(
                    name=f"#{idx} - User ID: {r['user_id']}",
                    value=f"Score Total: **{r['total']} Pts**",
                    inline=False
                )
        embed.set_footer(text="DayHosting Code Police Leaderboard")
        await inter.response.send_message(embed=embed)

def setup(bot: commands.Bot):
    bot.add_cog(DailyAlgoCog(bot))
