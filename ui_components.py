import discord
from config import FORMATIONS

class FormationSelectView(discord.ui.View):
    def __init__(self, match_session, team, author, callback_func):
        super().__init__(timeout=180)
        self.match_session = match_session
        self.team = team
        self.author = author
        self.callback_func = callback_func

        options = [discord.SelectOption(label=f, description=f"{f} taktiksel dizilişini kur.") for f in FORMATIONS.keys()]
        self.select = discord.ui.Select(placeholder="📐 Takımınız için bir diziliş seçin...", options=options)
        self.select.callback = self.select_callback
        self.add_item(self.select)

    async def select_callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.author.id:
            await interaction.response.send_message("❌ Bu ayarları yalnızca maçı başlatan yetkili yönetebilir.", ephemeral=True)
            return
        
        selected_form = self.select.values[0]
        self.team.formation = selected_form
        self.team.players = {pos: None for pos in FORMATIONS[selected_form]}
        
        await interaction.response.defer()
        self.stop()
        await self.callback_func(interaction, self.team)

class PlayerAssignmentView(discord.ui.View):
    def __init__(self, match_session, team, author, team_role, player_role, finalize_callback):
        super().__init__(timeout=300)
        self.match_session = match_session
        self.team = team
        self.author = author
        self.team_role = team_role
        self.player_role = player_role
        self.finalize_callback = finalize_callback
        self.current_pos_index = 0
        self.positions_to_fill = list(self.team.players.keys())
        
        self.build_buttons()

    def build_buttons(self):
        self.clear_items()
        
        # Display current position selection status
        if self.current_pos_index < len(self.positions_to_fill):
            current_pos = self.positions_to_fill[self.current_pos_index]
            status_text = f"Pozisyon Seçiliyor: {current_pos}"
        else:
            status_text = "Tüm kadro tamamlandı!"

        # Action layout to safely assign players without locking interactions
        btn_info = discord.ui.Button(label=status_text, style=discord.ButtonStyle.secondary, disabled=True, row=0)
        self.add_item(btn_info)

        if self.current_pos_index < len(self.positions_to_fill):
            current_pos = self.positions_to_fill[self.current_pos_index]
            # Filter guild members possessing BOTH required roles
            guild = self.team_role.guild
            eligible_members = []
            for member in guild.members:
                if self.team_role in member.roles and self.player_role in member.roles:
                    eligible_members.append(member)

            select_options = []
            for m in eligible_members[:25]: # Discord select max 25 elements
                # Try to extract market value if it matches pattern in display name, else default to 25M€
                val = 25.0
                if "|" in m.display_name:
                    try:
                        val = float(m.display_name.split("|")[-1].replace("M€", "").strip())
                    except:
                        pass
                select_options.append(discord.SelectOption(label=m.display_name, value=f"{m.id}:{m.display_name}"))

            # Always offer NPC fallthrough choice
            select_options.append(discord.SelectOption(label=f"NPC ({current_pos}) - Boş Bırak", value=f"NPC:{current_pos}"))

            select_menu = discord.ui.Select(placeholder=f"{current_pos} pozisyonuna oyuncu yerleştirin...", options=select_options, row=1)
            select_menu.callback = self.player_select_callback
            self.add_item(select_menu)
            
        # Complete button
        btn_done = discord.ui.Button(label="📋 Kadroyu Onayla ve İlerle", style=discord.ButtonStyle.success, row=2)
        btn_done.callback = self.done_callback
        self.add_item(btn_done)

    async def player_select_callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.author.id:
            await interaction.response.send_message("❌ Kadroları yalnızca yetkili seçebilir.", ephemeral=True)
            return
            
        val_selected = interaction.data["values"][0]
        current_pos = self.positions_to_fill[self.current_pos_index]

        from match_engine import Player
        if val_selected.startswith("NPC:"):
            self.team.players[current_pos] = Player(f"NPC ({current_pos})", current_pos, 1.0, is_npc=True)
        else:
            m_id, m_name = val_selected.split(":", 1)
            # Try parsing custom market value from name safely
            val = 45.0
            clean_name = m_name
            if "|" in m_name:
                parts = m_name.split("|")
                clean_name = parts[0].strip()
                try:
                    val = float(parts[-1].replace("M€", "").strip())
                except:
                    pass
            self.team.players[current_pos] = Player(clean_name, current_pos, val, is_npc=False)

        self.current_pos_index += 1
        self.build_buttons()
        
        # Edit components gracefully to prevent crashing or frozen buttons
        await interaction.response.edit_message(view=self)

    async def done_callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.author.id:
            await interaction.response.send_message("❌ Kadroları yalnızca yetkili onaylayabilir.", ephemeral=True)
            return
        
        # Load default NPCs into any slots left empty
        self.team.load_npcs(self.positions_to_fill)
        await interaction.response.defer()
        self.stop()
        await self.finalize_callback(interaction, self.team)
