import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import traceback
from datetime import datetime

# Import our modules
from config import DISCORD_TOKEN, GUILD_ID, LOG_CHANNEL_ID, COLORS
from database import db
from protection import ProtectionSystem

class ProtectionBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True
        intents.bans = True
        intents.webhooks = True
        
        super().__init__(
            command_prefix='!',
            intents=intents,
            help_command=None
        )
        
        self.protection_system = ProtectionSystem(self)
    
    async def setup_hook(self):
        """Setup hook called when bot is starting"""
        # Initialize database
        await db.init_db()
        
        # Sync commands to guild
        if GUILD_ID:
            guild = discord.Object(id=GUILD_ID)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            print(f"Slash komutları {GUILD_ID} sunucusuna senkronize edildi")
        else:
            await self.tree.sync()
            print("Slash komutları global olarak senkronize edildi")
    
    async def on_ready(self):
        """Called when bot is ready"""
        print(f'{self.user} olarak giriş yapıldı!')
        print(f'Bot ID: {self.user.id}')
        print(f'Sunucu sayısı: {len(self.guilds)}')
        
        # Set bot status
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="sunucu koruması 🛡️"
            )
        )
    
    async def on_member_ban(self, guild, user):
        """Called when a member is banned"""
        try:
            # Get ban entry from audit log
            async for entry in guild.audit_logs(action=discord.AuditLogAction.ban, limit=1):
                if entry.target.id == user.id:
                    await self.protection_system.handle_ban_protection(
                        guild, user, entry.user, entry.reason
                    )
                    break
        except Exception as e:
            print(f"Error in on_member_ban: {e}")
    
    async def on_member_remove(self, member):
        """Called when a member leaves or is kicked"""
        try:
            guild = member.guild
            # Check if it's a kick (not a leave)
            async for entry in guild.audit_logs(action=discord.AuditLogAction.kick, limit=1):
                if entry.target.id == member.id:
                    # This was a kick
                    await self.protection_system.handle_kick_protection(
                        guild, member, entry.user, entry.reason
                    )
                    break
        except Exception as e:
            print(f"Error in on_member_remove: {e}")
    
    async def on_webhooks_update(self, channel):
        """Called when webhooks are updated"""
        try:
            guild = channel.guild
            # Get webhook creation from audit log
            async for entry in guild.audit_logs(action=discord.AuditLogAction.webhook_create, limit=1):
                if entry.target.channel_id == channel.id:
                    await self.protection_system.handle_webhook_protection(
                        guild, entry.target, entry.user
                    )
                    break
        except Exception as e:
            print(f"Error in on_webhooks_update: {e}")
    
    async def on_guild_role_create(self, role):
        """Called when a role is created"""
        try:
            guild = role.guild
            async for entry in guild.audit_logs(action=discord.AuditLogAction.role_create, limit=1):
                if entry.target.id == role.id:
                    await self.protection_system.handle_role_protection(
                        guild, role, entry.user, "create"
                    )
                    break
        except Exception as e:
            print(f"Error in on_guild_role_create: {e}")
    
    async def on_guild_role_update(self, before, after):
        """Called when a role is updated"""
        try:
            guild = after.guild
            async for entry in guild.audit_logs(action=discord.AuditLogAction.role_update, limit=1):
                if entry.target.id == after.id:
                    await self.protection_system.handle_role_protection(
                        guild, after, entry.user, "update"
                    )
                    break
        except Exception as e:
            print(f"Error in on_guild_role_update: {e}")

# Initialize bot
bot = ProtectionBot()

# Slash Commands
@bot.tree.command(name="whitelist-add", description="Beyazlisteye kullanıcı ekle")
@app_commands.describe(
    user="Beyazlisteye eklenecek kullanıcı",
    reason="Beyazlisteye ekleme sebebi"
)
async def whitelist_add(interaction: discord.Interaction, user: discord.Member, reason: str = None):
    """Add user to whitelist"""
    # Check if user is guild owner or has administrator permission
    if not (interaction.user.id == interaction.guild.owner_id or interaction.user.guild_permissions.administrator):
        embed = discord.Embed(
            title="❌ Yetki Hatası",
            description="Bu komutu sadece sunucu sahibi ve yöneticiler kullanabilir.",
            color=COLORS['error']
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    # Add to whitelist
    await db.add_to_whitelist(user.id, interaction.user.id, reason)
    
    # Reset violations for the user
    await db.reset_violations(user.id)
    
    embed = discord.Embed(
        title="✅ Beyazliste Güncellendi",
        description=f"{user.mention} beyazlisteye eklendi.",
        color=COLORS['success']
    )
    
    if reason:
        embed.add_field(name="Sebep", value=reason, inline=False)
    
    embed.add_field(name="Eklenen", value=interaction.user.mention, inline=True)
    embed.add_field(name="Tarih", value=f"<t:{int(datetime.utcnow().timestamp())}:F>", inline=True)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="whitelist-remove", description="Beyazlisteden kullanıcı çıkar")
@app_commands.describe(user="Beyazlisteden çıkarılacak kullanıcı")
async def whitelist_remove(interaction: discord.Interaction, user: discord.Member):
    """Remove user from whitelist"""
    # Check if user is guild owner or has administrator permission
    if not (interaction.user.id == interaction.guild.owner_id or interaction.user.guild_permissions.administrator):
        embed = discord.Embed(
            title="❌ Yetki Hatası",
            description="Bu komutu sadece sunucu sahibi ve yöneticiler kullanabilir.",
            color=COLORS['error']
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    # Check if user is whitelisted
    is_whitelisted = await db.is_whitelisted(user.id)
    if not is_whitelisted:
        embed = discord.Embed(
            title="❌ Hata",
            description=f"{user.mention} zaten beyazlistede değil.",
            color=COLORS['error']
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    # Remove from whitelist
    await db.remove_from_whitelist(user.id)
    
    embed = discord.Embed(
        title="✅ Beyazliste Güncellendi",
        description=f"{user.mention} beyazlisteden çıkarıldı.",
        color=COLORS['success']
    )
    
    embed.add_field(name="Çıkaran", value=interaction.user.mention, inline=True)
    embed.add_field(name="Tarih", value=f"<t:{int(datetime.utcnow().timestamp())}:F>", inline=True)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="whitelist-list", description="Beyazliste kullanıcılarını listele")
async def whitelist_list(interaction: discord.Interaction):
    """List whitelisted users"""
    # Check if user has manage guild permission
    if not interaction.user.guild_permissions.manage_guild:
        embed = discord.Embed(
            title="❌ Yetki Hatası",
            description="Bu komutu kullanmak için 'Sunucuyu Yönet' yetkisine sahip olmalısınız.",
            color=COLORS['error']
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    whitelist = await db.get_whitelist()
    
    if not whitelist:
        embed = discord.Embed(
            title="📋 Beyazliste",
            description="Beyazlistede hiç kullanıcı yok.",
            color=COLORS['info']
        )
        await interaction.response.send_message(embed=embed)
        return
    
    embed = discord.Embed(
        title="📋 Beyazliste Kullanıcıları",
        color=COLORS['info']
    )
    
    for entry in whitelist[:10]:  # Limit to 10 entries
        user_id, added_by, added_at, reason = entry
        user = bot.get_user(user_id)
        added_by_user = bot.get_user(added_by)
        
        user_name = user.mention if user else f"<@{user_id}>"
        added_by_name = added_by_user.mention if added_by_user else f"<@{added_by}>"
        
        embed.add_field(
            name=f"👤 {user_name}",
            value=f"**Ekleyen:** {added_by_name}\n**Tarih:** {added_at}\n**Sebep:** {reason or 'Belirtilmemiş'}",
            inline=False
        )
    
    if len(whitelist) > 10:
        embed.set_footer(text=f"Ve {len(whitelist) - 10} kullanıcı daha...")
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="violations", description="Kullanıcının ihlal durumunu görüntüle")
@app_commands.describe(user="İhlal durumu görüntülenecek kullanıcı")
async def violations(interaction: discord.Interaction, user: discord.Member):
    """Check user violations"""
    # Check if user has manage guild permission
    if not interaction.user.guild_permissions.manage_guild:
        embed = discord.Embed(
            title="❌ Yetki Hatası",
            description="Bu komutu kullanmak için 'Sunucuyu Yönet' yetkisine sahip olmalısınız.",
            color=COLORS['error']
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    # Check if user is whitelisted
    is_whitelisted = await db.is_whitelisted(user.id)
    
    # Get violation counts
    ban_violations = await db.get_violation_count(user.id, 'ban')
    kick_violations = await db.get_violation_count(user.id, 'kick')
    webhook_violations = await db.get_violation_count(user.id, 'webhook_create')
    role_violations = await db.get_violation_count(user.id, 'role_create') + await db.get_violation_count(user.id, 'role_update')
    
    embed = discord.Embed(
        title=f"📊 İhlal Durumu - {user.display_name}",
        color=COLORS['success'] if is_whitelisted else COLORS['warning']
    )
    
    embed.set_thumbnail(url=user.display_avatar.url)
    
    if is_whitelisted:
        embed.add_field(
            name="✅ Beyazliste Durumu",
            value="Bu kullanıcı beyazlistede. Sınırı yok.",
            inline=False
        )
    
    embed.add_field(
        name="🔨 Ban İhlalleri",
        value=f"{ban_violations}/3",
        inline=True
    )
    
    embed.add_field(
        name="👢 Kick İhlalleri",
        value=f"{kick_violations}/3",
        inline=True
    )
    
    embed.add_field(
        name="🕸️ Webhook İhlalleri",
        value=f"{webhook_violations}/3",
        inline=True
    )
    
    embed.add_field(
        name="🛡️ Rol İhlalleri",
        value=f"{role_violations}/3",
        inline=True
    )
    
    total_violations = ban_violations + kick_violations + webhook_violations + role_violations
    embed.add_field(
        name="📈 Toplam İhlal",
        value=str(total_violations),
        inline=True
    )
    
    if not is_whitelisted and total_violations > 0:
        embed.add_field(
            name="⚠️ Uyarı",
            value="3 ihlale ulaşıldığında tehlikeli yetkiler otomatik olarak kaldırılacak.",
            inline=False
        )
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="reset-violations", description="Kullanıcının ihlallerini sıfırla")
@app_commands.describe(
    user="İhlalleri sıfırlanacak kullanıcı",
    violation_type="Sıfırlanacak ihlal türü (boş bırakılırsa tümü)"
)
@app_commands.choices(violation_type=[
    app_commands.Choice(name="Tümü", value="all"),
    app_commands.Choice(name="Ban", value="ban"),
    app_commands.Choice(name="Kick", value="kick"),
    app_commands.Choice(name="Webhook", value="webhook_create"),
    app_commands.Choice(name="Rol", value="role")
])
async def reset_violations(interaction: discord.Interaction, user: discord.Member, violation_type: str = "all"):
    """Reset user violations"""
    # Check if user is guild owner or has administrator permission
    if not (interaction.user.id == interaction.guild.owner_id or interaction.user.guild_permissions.administrator):
        embed = discord.Embed(
            title="❌ Yetki Hatası",
            description="Bu komutu sadece sunucu sahibi ve yöneticiler kullanabilir.",
            color=COLORS['error']
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    # Reset violations
    if violation_type == "all":
        await db.reset_violations(user.id)
        violation_text = "tüm ihlalleri"
    elif violation_type == "role":
        await db.reset_violations(user.id, "role_create")
        await db.reset_violations(user.id, "role_update")
        violation_text = "rol ihlalleri"
    else:
        await db.reset_violations(user.id, violation_type)
        violation_text = f"{violation_type} ihlalleri"
    
    embed = discord.Embed(
        title="✅ İhlaller Sıfırlandı",
        description=f"{user.mention} kullanıcısının {violation_text} sıfırlandı.",
        color=COLORS['success']
    )
    
    embed.add_field(name="Sıfırlayan", value=interaction.user.mention, inline=True)
    embed.add_field(name="Tarih", value=f"<t:{int(datetime.utcnow().timestamp())}:F>", inline=True)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="protection-settings", description="Koruma ayarlarını yapılandır")
@app_commands.describe(
    log_channel="Log kanalı",
    ban_protection="Ban koruması",
    kick_protection="Kick koruması",
    webhook_protection="Webhook koruması"
)
async def protection_settings(
    interaction: discord.Interaction,
    log_channel: discord.TextChannel = None,
    ban_protection: bool = None,
    kick_protection: bool = None,
    webhook_protection: bool = None
):
    """Configure protection settings"""
    # Check if user is guild owner or has administrator permission
    if not (interaction.user.id == interaction.guild.owner_id or interaction.user.guild_permissions.administrator):
        embed = discord.Embed(
            title="❌ Yetki Hatası",
            description="Bu komutu sadece sunucu sahibi ve yöneticiler kullanabilir.",
            color=COLORS['error']
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    # Get current settings
    current_settings = await db.get_settings(interaction.guild.id)
    
    # Update settings
    settings_kwargs = {}
    if log_channel:
        settings_kwargs['log_channel_id'] = log_channel.id
    elif current_settings:
        settings_kwargs['log_channel_id'] = current_settings[1]
    
    if ban_protection is not None:
        settings_kwargs['ban_protection'] = ban_protection
    elif current_settings:
        settings_kwargs['ban_protection'] = current_settings[3]
    
    if kick_protection is not None:
        settings_kwargs['kick_protection'] = kick_protection
    elif current_settings:
        settings_kwargs['kick_protection'] = current_settings[4]
    
    if webhook_protection is not None:
        settings_kwargs['webhook_protection'] = webhook_protection
    elif current_settings:
        settings_kwargs['webhook_protection'] = current_settings[5]
    
    await db.update_settings(interaction.guild.id, **settings_kwargs)
    
    embed = discord.Embed(
        title="⚙️ Koruma Ayarları Güncellendi",
        color=COLORS['success']
    )
    
    if log_channel:
        embed.add_field(name="📝 Log Kanalı", value=log_channel.mention, inline=False)
    
    if ban_protection is not None:
        embed.add_field(name="🔨 Ban Koruması", value="✅ Aktif" if ban_protection else "❌ Pasif", inline=True)
    
    if kick_protection is not None:
        embed.add_field(name="👢 Kick Koruması", value="✅ Aktif" if kick_protection else "❌ Pasif", inline=True)
    
    if webhook_protection is not None:
        embed.add_field(name="🕸️ Webhook Koruması", value="✅ Aktif" if webhook_protection else "❌ Pasif", inline=True)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="bot-info", description="Bot hakkında bilgi")
async def bot_info(interaction: discord.Interaction):
    """Show bot information"""
    embed = discord.Embed(
        title="🛡️ Koruma Botu",
        description="Discord sunucunuzu korumak için tasarlanmış gelişmiş koruma botu.",
        color=COLORS['info']
    )
    
    embed.set_thumbnail(url=bot.user.display_avatar.url)
    
    embed.add_field(
        name="🔧 Özellikler",
        value="• Ban Koruması\n• Kick Koruması\n• Webhook Koruması\n• Rol Koruması\n• Beyazliste Sistemi\n• İhlal Takip Sistemi",
        inline=False
    )
    
    embed.add_field(
        name="📊 İstatistikler",
        value=f"• Sunucu Sayısı: {len(bot.guilds)}\n• Kullanıcı Sayısı: {len(bot.users)}\n• Ping: {round(bot.latency * 1000)}ms",
        inline=True
    )
    
    embed.add_field(
        name="⚙️ Komutlar",
        value="• `/whitelist-add` - Beyazlisteye ekle\n• `/whitelist-remove` - Beyazlisteden çıkar\n• `/whitelist-list` - Beyazliste listesi\n• `/violations` - İhlal durumu\n• `/reset-violations` - İhlalleri sıfırla\n• `/protection-settings` - Koruma ayarları",
        inline=False
    )
    
    embed.set_footer(text="Güvenli sunucular için tasarlandı ❤️")
    
    await interaction.response.send_message(embed=embed)

# Error handler
@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    """Handle slash command errors"""
    if isinstance(error, app_commands.CommandOnCooldown):
        embed = discord.Embed(
            title="⏰ Cooldown",
            description=f"Bu komutu tekrar kullanabilmek için {error.retry_after:.2f} saniye bekleyin.",
            color=COLORS['warning']
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
    elif isinstance(error, app_commands.MissingPermissions):
        embed = discord.Embed(
            title="❌ Yetki Hatası",
            description="Bu komutu kullanmak için gerekli yetkilere sahip değilsiniz.",
            color=COLORS['error']
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
    else:
        print(f"Slash command error: {error}")
        embed = discord.Embed(
            title="❌ Hata",
            description="Komut işlenirken bir hata oluştu.",
            color=COLORS['error']
        )
        try:
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except:
            pass

# Run the bot
if __name__ == "__main__":
    if not DISCORD_TOKEN:
        print("❌ DISCORD_TOKEN bulunamadı! .env dosyasını kontrol edin.")
    else:
        bot.run(DISCORD_TOKEN)