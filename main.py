import os
import discord
from discord.ext import commands
from threading import Thread
from flask import Flask

from config import TOKEN, DEFAULT_PREFIX, FORMATIONS
from match_engine import Team, MatchSession
from ui_components import FormationSelectView, PlayerAssignmentView

# Simple background server wrapper to ensure Render 7/24 hosting compliance
app = Flask('')

@app.route('/')
def home():
    return "🟢 Football Match Bot 7/24 Active and Running smoothly!"

def run_http_server():
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))

# Initialize Discord Intents
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix=DEFAULT_PREFIX, intents=intents, help_command=None)

# Store global active match sessions per channel
active_matches = {}

@bot.event
async def on_ready():
    print(f"🤖 Bot Giriş Yaptı: {bot.user.name} ({bot.user.id})")
    await bot.change_presence(activity=discord.Game(name="⚽ Canlı Maç Simülasyonu | !yardim"))

@bot.command(name="yardim")
async def help_command(ctx):
    embed = discord.Embed(title="📋 Maç Botu Yardım Paneli", description="Canlı maç simülasyonu botunu yönetmek için aşağıdaki komutları kullanabilirsiniz:", color=0x3498db)
    embed.add_field(name="🏁 !baslat @EvSahibiRol @DeplasmanRol", value="Yeni bir maç başlatır veya devresi biten maçı 2. yarıdan devam ettirir. Kadro kurma ve diziliş ekranını panel olarak açar.", inline=False)
    embed.add_field(name="🛑 !durdur", value="Devam eden canlı simülasyonu anlık olarak dondurur ve oyuncu değişikliği/taktik yenileme yapmanıza olanak tanır.", inline=False)
    embed.add_field(name="ℹ️ Önemli Bilgiler", value="• Oyuncuların isminde yazan `| 120M€` gibi değerler otomatik algılanarak oran sistemine etki eder.\n• Kadroya eklenmeyen oyuncuların yerine otomatik `NPC (Pozisyon)` yerleştirilir.", inline=False)
    await ctx.send(embed=embed)

@bot.command(name="baslat")
async def start_command(ctx, home_role: discord.Role = None, away_role: discord.Role = None):
    channel_id = ctx.channel.id
    
    # If match exists and is paused at half time, resume it
    if channel_id in active_matches:
        session = active_matches[channel_id]
        if session.is_paused and session.minute == 45:
            session.is_paused = False
            session.half = 2
            embed = discord.Embed(title="🏃‍♂️ İKİNCİ YARI BAŞLADI!", description=f"Takımlar sahaya dönüyor. {session.home.name} vs {session.away.name} karşılaşmasında heyecan devam ediyor!", color=0x2ecc71)
            await ctx.send(embed=embed)
            bot.loop.create_task(session.simulation_loop())
            return
        else:
            await ctx.send("⚠️ Bu kanalda zaten aktif bir maç oynanıyor! Durdurmak için `!durdur` yazabilirsiniz.")
            return

    if not home_role or not away_role:
        await ctx.send("❌ Hata! Kullanım: `!baslat @EvSahibiTakımRol @DeplasmanTakımRol` şeklinde olmalıdır.")
        return

    player_role = discord.utils.get(ctx.guild.roles, name="Futbolcu")
    if not player_role:
        # Create or notify about required Futbolcu role
        await ctx.send("⚠️ Sunucuda `Futbolcu` isminde bir rol bulunamadı! Lütfen oyuncuların listelenmesi için bu rolü oluşturun.")
        return

    # Initialize teams
    home_team = Team(home_role.name, home_role.id)
    away_team = Team(away_role.name, away_role.id)
    
    session = MatchSession(ctx.channel, home_team, away_team)
    active_matches[channel_id] = session

    await ctx.send(f"🏟️ **{home_team.name}** ve **{away_team.name}** arasındaki dev derbi kurulum aşamasında!")

    # Flow sequence for setup
    async def finalize_away_squad(inter, team_obj):
        await ctx.send("✅ Her iki takımın da dizilişleri ve kadroları başarıyla tamamlandı! Maç başlatılıyor...")
        session.is_active = True
        session.is_paused = False
        bot.loop.create_task(session.simulation_loop())

    async def start_away_setup(inter, team_obj):
        await ctx.send(f"📐 **{away_team.name}** (Deplasman) için diziliş seçimi bekleniyor...")
        
        async def away_formation_done(inter2, t):
            view_players = PlayerAssignmentView(session, t, ctx.author, away_role, player_role, finalize_away_squad)
            await ctx.send(f"👥 **{away_team.name}** İlk 11 Kadrosunu Aşağıdaki Buton ve Listeden Ayarlayın:", view=view_players)

        view_form = FormationSelectView(session, away_team, ctx.author, away_formation_done)
        await ctx.send(f"📐 **{away_team.name}** Diziliş Seçimi:", view=view_form)

    async def start_home_setup():
        await ctx.send(f"📐 **{home_team.name}** (Ev Sahibi) için diziliş seçimi bekleniyor...")
        
        async def home_formation_done(inter2, t):
            view_players = PlayerAssignmentView(session, t, ctx.author, home_role, player_role, start_away_setup)
            await ctx.send(f"👥 **{home_team.name}** İlk 11 Kadrosunu Aşağıdaki Buton ve Listeden Ayarlayın:", view=view_players)

        view_form = FormationSelectView(session, home_team, ctx.author, home_formation_done)
        await ctx.send(f"📐 **{home_team.name}** Diziliş Seçimi:", view=view_form)

    await start_home_setup()

@bot.command(name="durdur")
async def stop_command(ctx):
    channel_id = ctx.channel.id
    if channel_id not in active_matches:
        await ctx.send("❌ Bu kanalda şu an oynanan aktif bir maç bulunamadı.")
        return

    session = active_matches[channel_id]
    if session.is_paused:
        await ctx.send("⚠️ Maç zaten durdurulmuş veya devre arasında.")
        return

    session.is_paused = True
    embed = discord.Embed(title="⏸️ MAÇ DURDURULDU!", description="Karşılaşma teknik direktör kararıyla geçici olarak durduruldu. Kadro revizyonu yapabilir veya `!baslat` yazarak kaldığı yerden devam ettirebilirsiniz.", color=0xe74c3c)
    await ctx.send(embed=embed)

if __name__ == "__main__":
    # Start the keep-alive web server thread for Render 7/24 capability
    server_thread = Thread(target=run_http_server)
    server_thread.daemon = True
    server_thread.start()

    # Launch Discord Bot
    token_env = os.environ.get("DISCORD_BOT_TOKEN") or TOKEN
    if token_env == "YOUR_BOT_TOKEN_HERE":
        print("❌ HATA: Lütfen config.py veya Render ortam değişkenlerindeki DISCORD_BOT_TOKEN alanını doldurun!")
    else:
        bot.run(token_env)
