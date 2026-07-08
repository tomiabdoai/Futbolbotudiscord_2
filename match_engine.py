import random
import asyncio
import discord
from config import get_multiplier

class Player:
    def __init__(self, name, position, market_value=1.0, is_npc=False):
        self.name = name
        self.position = position
        self.market_value = market_value
        self.is_npc = is_npc
        self.multiplier = get_multiplier(market_value)
        self.yellow_cards = 0
        self.red_card = False
        self.injured = False

    def get_display_name(self):
        if self.is_npc:
            return f"NPC ({self.position})"
        return f"{self.name} | {self.position} | {self.market_value}M€"

class Team:
    def __init__(self, name, role_id):
        self.name = name
        self.role_id = role_id
        self.formation = "4-4-2"
        self.players = {}  # pos -> Player object
        self.score = 0

    def load_npcs(self, positions):
        for pos in positions:
            if pos not in self.players or self.players[pos] is None:
                self.players[pos] = Player(f"NPC ({pos})", pos, 1.0, is_npc=True)

class MatchSession:
    def __init__(self, channel, home_team, away_team):
        self.channel = channel
        self.home = home_team
        self.away = away_team
        
        self.minute = 0
        self.event_counter = 0
        self.half = 1  # 1 or 2
        self.is_active = False
        self.is_paused = False
        
        # Match State variables
        self.possessor_team = home_team
        self.opponent_team = away_team
        self.distance_to_goal = 50  # 50m means midfield, 0m means opponent's goal line
        self.current_player_pos = "MDO1" if "MDO1" in home_team.players else list(home_team.players.keys())[2]
        
    def switch_possession(self, reason_distance=None):
        if self.possessor_team == self.home:
            self.possessor_team = self.away
            self.opponent_team = self.home
        else:
            self.possessor_team = self.home
            self.opponent_team = self.away
            
        if reason_distance is not None:
            self.distance_to_goal = reason_distance
        else:
            self.distance_to_goal = max(15, 100 - self.distance_to_goal)
            
        # Select a logical player from the new possessor team
        avail_positions = [pos for pos, p in self.possessor_team.players.items() if not p.red_card and not p.injured]
        if self.distance_to_goal > 70:
            pos_pool = [p for p in avail_positions if "STP" in p or "B" in p or p == "KL"]
        elif self.distance_to_goal > 35:
            pos_pool = [p for p in avail_positions if "MDO" in p or "OOS" in p or "MO" in p or "KNT" in p]
        else:
            pos_pool = [p for p in avail_positions if "SNT" in p or "KNT" in p or "OOS" in p]
            
        if not pos_pool:
            pos_pool = avail_positions
        self.current_player_pos = random.choice(pos_pool)

    def get_current_player(self):
        p = self.possessor_team.players.get(self.current_player_pos)
        if not p:
            p = Player(f"NPC ({self.current_player_pos})", self.current_player_pos, 1.0, is_npc=True)
            self.possessor_team.players[self.current_player_pos] = p
        return p

    def get_random_opponent(self):
        avail = [p for p in self.opponent_team.players.values() if not p.red_card and not p.injured]
        return random.choice(avail) if avail else Player("NPC", "DEF", 1.0, is_npc=True)

    def generate_embed(self, title, description, color=0x3498db):
        embed = discord.Embed(title=title, description=description, color=color)
        embed.add_field(name="📊 CANLI SKOR", value=f"⚽ **{self.home.name}** {self.home.score} - {self.away.score} **{self.away.name}**", inline=False)
        embed.add_field(name="📍 Pozisyon Bilgisi", value=f"🔄 Top Sahibi: **{self.possessor_team.name}**\n📌 Konum: {self.possessor_team.name} hücum yönüne göre kaleye **{self.distance_to_goal}m** uzaklıkta.", inline=False)
        return embed

    async def simulation_loop(self):
        while self.is_active and not self.is_paused:
            if self.minute >= 45 and self.half == 1:
                self.is_paused = True
                embed = self.generate_embed("⏸️ DEVRE ARASI!", f"İlk yarı sona erdi! Takımlar soyunma odasına gidiyor.\n\nİkinci yarıyı başlatmak için lütfen `!baslat` komutunu tekrar kullanın veya yetkili girişini bekleyin.")
                await self.channel.send(embed=embed)
                break
                
            if self.minute >= 90 and self.half == 2:
                self.is_active = False
                embed = self.generate_embed("🏁 MAÇ SONU!", f"Hakem son düdüğü çaldı! Muhteşem karşılaşma bitti!\n\n🏆 **Maç Skoru:** {self.home.name} {self.home.score} - {self.away.score} {self.away.name}")
                await self.channel.send(embed=embed)
                break

            await asyncio.sleep(2)
            self.event_counter += 1
            if self.event_counter >= 5:
                self.minute += 1
                self.event_counter = 0

            # Core probability engine
            p_att = self.get_current_player()
            p_def = self.get_random_opponent()
            
            # Base logic influenced by multipliers
            success_rate = 55 + (p_att.multiplier - p_def.multiplier) * 8
            success_rate = max(15, min(90, success_rate))
            
            # Check for random standard foul/card/injury occurrences (5% chance)
            if random.random() < 0.06:
                await self.handle_foul_or_injury(p_att, p_def)
                continue

            # Tactical state machine based on distance
            if self.distance_to_goal <= 30:
                # Inside final third: can shoot, pass, or dribble
                action = random.choice(["şut", "kısa_pas", "ara_pas", "çalım"])
            else:
                action = random.choice(["kısa_pas", "uzun_pas", "ara_pas", "depar", "çalım"])

            if action == "şut":
                await self.handle_shot(p_att, success_rate)
            elif action in ["kısa_pas", "uzun_pas", "ara_pas"]:
                await self.handle_pass(p_att, p_def, action, success_rate)
            elif action in ["depar", "çalım"]:
                await self.handle_progression(p_att, p_def, action, success_rate)

    async def handle_shot(self, player, success_rate):
        embed_init = self.generate_embed(f"⚡ Dakika {self.minute}' | 🚀 ŞUT DENEMESİ!", f"**{player.get_display_name()}** kaleyi karşısına aldı, uzaklık **{self.distance_to_goal}m**! Kaleyi yoklamayı seçti!\n\n*Sistem Kararı Veriliyor...*")
        await self.channel.send(embed=embed_init)
        
        # Crucial 5-second suspense buffer requested by user
        await asyncio.sleep(5)
        
        roll = random.random() * 100
        if roll < (success_rate * 0.4): # GOAL
            self.possessor_team.score += 1
            embed_goal = discord.Embed(title="GOOOOLL!! ⚽🔥", description=f"Dakika {self.minute}' | **{player.get_display_name()}** muazzam bir vuruşla topu ağlara gönderdi! Kaleci çaresiz!\n\nSkor şimdi: **{self.home.name} {self.home.score} - {self.away.score} {self.away.name}**", color=0x2ecc71)
            await self.channel.send(embed=embed_goal)
            # Reset to midfield after goal
            self.switch_possession(reason_distance=50)
        elif roll < (success_rate * 0.85): # SAVE
            gk = self.opponent_team.players.get("KL") or Player("NPC (KL)", "KL", 1.0, is_npc=True)
            embed_save = self.generate_embed(f"🧤 Dakika {self.minute}' | KALECİ KURTARIŞI!", f"**{player.get_display_name()}** şutunu çekti fakat kalede **{gk.get_display_name()}** devleşti! Topu parmaklarının ucuyla çeldi!", color=0xe67e22)
            await self.channel.send(embed=embed_save)
            await self.handle_keeper_restart(gk)
        else: # OUT / AUT
            embed_aut = self.generate_embed(f"❌ Dakika {self.minute}' | AUT!", f"**{player.get_display_name()}** şutunda çerçeveyi bulamadı. Top doğrudan dışarı, auta çıkıyor.", color=0x95a5a6)
            await self.channel.send(embed=embed_aut)
            gk = self.opponent_team.players.get("KL") or Player("NPC (KL)", "KL", 1.0, is_npc=True)
            await self.handle_keeper_restart(gk)

    async def handle_pass(self, p_att, p_def, pass_type, success_rate):
        is_success = random.random() * 100 < success_rate
        pt_name = "KISA PAS" if pass_type == "kısa_pas" else ("UZUN PAS" if pass_type == "uzun_pas" else "ARA PAS")
        
        if is_success:
            gain = random.randint(8, 16)
            self.distance_to_goal = max(6, self.distance_to_goal - gain)
            # Move ball to next player
            avail = [pos for pos in self.possessor_team.players.keys() if pos != self.current_player_pos]
            self.current_player_pos = random.choice(avail) if avail else self.current_player_pos
            p_next = self.get_current_player()
            
            embed = self.generate_embed(f"🟢 Dakika {self.minute}' | {pt_name} BAŞARILI", f"**{p_att.get_display_name()}** harika bir {pt_name.lower()} ile takım arkadaşı **{p_next.get_display_name()}** ile topu buluşturdu. Takım ilerliyor!", color=0x2ecc71)
            await self.channel.send(embed=embed)
        else:
            embed = self.generate_embed(f"🔴 Dakika {self.minute}' | {pt_name} BAŞARISIZ", f"**{p_att.get_display_name()}** tarafından gönderilen {pt_name.lower()} isabetsiz! Rakipte **{p_def.get_display_name()}** araya girerek topu takımına kazandı!", color=0xe74c3c)
            await self.channel.send(embed=embed)
            self.switch_possession()

    async def handle_progression(self, p_att, p_def, prog_type, success_rate):
        is_success = random.random() * 100 < success_rate
        action_name = "UZUN DEPAR" if prog_type == "depar" else "ZARİF ÇALIM"
        
        if is_success:
            gain = random.randint(12, 22)
            self.distance_to_goal = max(6, self.distance_to_goal - gain)
            embed = self.generate_embed(f"💨 Dakika {self.minute}' | {action_name} BAŞARILI", f"**{p_att.get_display_name()}** müthiş bir hızla **{p_def.get_display_name()}** oyuncusunu ekarte etti ve kaleye doğru aktı!", color=0x2ecc71)
            await self.channel.send(embed=embed)
        else:
            embed = self.generate_embed(f"🛡️ Dakika {self.minute}' | BASKI BAŞARILI!", f"**{p_att.get_display_name()}** hamle yaparken, savunmada **{p_def.get_display_name()}** soğukkanlı kalıp kusursuz bir müdahaleyle topu söktü aldı!", color=0xe74c3c)
            await self.channel.send(embed=embed)
            self.switch_possession()

    async def handle_keeper_restart(self, gk):
        self.switch_possession(reason_distance=85) # Ball goes back deep to other side's keeper area
        restart_type = random.choice(["Kısa Başlatma", "Uzun Başlatma"])
        is_success = random.random() > 0.15 # 85% keeper distribution success rate
        
        if is_success:
            embed = self.generate_embed(f"🧤 Kaleci Başlatma | {restart_type}", f"Kaleci **{gk.get_display_name()}** oyunu `{restart_type.lower()}` ile başarıyla hareketlendirdi.", color=0x3498db)
            await self.channel.send(embed=embed)
        else:
            self.switch_possession(reason_distance=40) # Intercepted in midfield
            p_intercept = self.get_current_player()
            embed = self.generate_embed(f"⚠️ Kaleci Başlatma Hatası!", f"Kaleci **{gk.get_display_name()}** pas hatası yaptı! Orta sahada **{p_intercept.get_display_name()}** topu kaptı ve tehlike yaratıyor!", color=0xe74c3c)
            await self.channel.send(embed=embed)

    async def handle_foul_or_injury(self, p_att, p_def):
        event_type = random.choice(["foul", "injury"])
        if event_type == "foul":
            if self.distance_to_goal <= 16: # Penalty box range
                embed = self.generate_embed(f"🚨 Dakika {self.minute}' | PENALTI!!", f"**{p_def.get_display_name()}** ceza sahası içerisinde **{p_att.get_display_name()}** oyuncusunu yere indirdi! Hakem tereddütsüz beyaz noktayı gösterdi!", color=0xe74c3c)
                await self.channel.send(embed=embed)
                await asyncio.sleep(4)
                await self.handle_shot(p_att, 85) # High conversion penalty shot
            else:
                embed = self.generate_embed(f"📯 Dakika {self.minute}' | FRİKİK!", f"**{p_def.get_display_name()}** sert bir müdahaleyle **{p_att.get_display_name()}** takımını durdurdu. Hakem faul düdüğünü çaldı.", color=0xf1c40f)
                
                # Check for cards
                card_roll = random.random()
                if card_roll < 0.3:
                    p_def.yellow_cards += 1
                    if p_def.yellow_cards >= 2:
                        p_def.red_card = True
                        embed.description += f"\n\n🟨🟥 **{p_def.get_display_name()}** ikinci sarı karttan kırmızı kart görerek oyundan ihraç edildi!"
                    else:
                        embed.description += f"\n\n🟨 **{p_def.get_display_name()}** sert faulü sonrası sarı kart gördü!"
                elif card_roll < 0.05:
                    p_def.red_card = True
                    embed.description += f"\n\n🟥 **{p_def.get_display_name()}** doğrudan kırmızı kart görerek oyun dışı kaldı!"
                
                await self.channel.send(embed=embed)
                # Free kick action sequences into a shot if fairly close
                if self.distance_to_goal <= 35:
                    await asyncio.sleep(3)
                    await self.handle_shot(p_att, 45)
                else:
                    self.distance_to_goal = max(15, self.distance_to_goal - 5)
        else:
            p_injured = random.choice([p_att, p_def])
            p_injured.injured = True
            embed = self.generate_embed(f"🏥 Dakika {self.minute}' | SAKATLIK ACISI!", f"**{p_injured.get_display_name()}** ikili mücadele sonrasında yerde kaldı ve acı içinde bileğini tutuyor! Sağlık görevlileri sahada.", color=0x95a5a6)
            await self.channel.send(embed=embed)
            # Automatic temporary substitution check or display notice
            p_injured.injured = False # Reset state after message for continuity unless user replaces via !durdur
