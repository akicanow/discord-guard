import discord
from discord.ext import commands
from datetime import datetime, timedelta
from database import db
from config import MAX_VIOLATIONS, COLORS
import asyncio

class ProtectionSystem:
    def __init__(self, bot):
        self.bot = bot
    
    async def handle_ban_protection(self, guild, user, moderator, reason=None):
        """Handle ban protection logic"""
        if not moderator or moderator.bot:
            return
        
        # Check if moderator is whitelisted
        is_whitelisted = await db.is_whitelisted(moderator.id)
        
        # Add violation if not whitelisted
        violation_count = 0
        if not is_whitelisted:
            violation_count = await db.add_violation(
                moderator.id, 
                'ban', 
                target_user=user.id, 
                reason=reason
            )
        
        # Get log channel
        settings = await db.get_settings(guild.id)
        if not settings or not settings[1]:  # log_channel_id
            return
        
        log_channel = guild.get_channel(settings[1])
        if not log_channel:
            return
        
        # Create log embed
        embed = discord.Embed(
            title="🔨 Ban İşlemi Tespit Edildi",
            color=COLORS['warning'] if not is_whitelisted else COLORS['info'],
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(
            name="Banlanan Kullanıcı",
            value=f"{user.mention} (`{user.id}`)",
            inline=True
        )
        
        embed.add_field(
            name="Yetkili",
            value=f"{moderator.mention} (`{moderator.id}`)",
            inline=True
        )
        
        embed.add_field(
            name="Sebep",
            value=reason or "Belirtilmemiş",
            inline=False
        )
        
        if is_whitelisted:
            embed.add_field(
                name="Durum",
                value="✅ Bu yetkili beyazlistte. Sınırı yok.",
                inline=False
            )
        else:
            remaining_rights = MAX_VIOLATIONS - violation_count
            embed.add_field(
                name="İhlal Durumu",
                value=f"⚠️ {violation_count}/{MAX_VIOLATIONS} ihlal. {remaining_rights} hakkı kaldı.",
                inline=False
            )
            
            # Check if should remove permissions
            if violation_count >= MAX_VIOLATIONS:
                await self.remove_dangerous_permissions(guild, moderator)
                embed.add_field(
                    name="Ceza",
                    value="🚫 Maksimum ihlal sayısına ulaşıldı. Tehlikeli yetkiler kaldırıldı!",
                    inline=False
                )
                embed.color = COLORS['error']
        
        try:
            await log_channel.send(embed=embed)
        except discord.Forbidden:
            pass
    
    async def handle_kick_protection(self, guild, user, moderator, reason=None):
        """Handle kick protection logic"""
        if not moderator or moderator.bot:
            return
        
        # Check if moderator is whitelisted
        is_whitelisted = await db.is_whitelisted(moderator.id)
        
        # Add violation if not whitelisted
        violation_count = 0
        if not is_whitelisted:
            violation_count = await db.add_violation(
                moderator.id, 
                'kick', 
                target_user=user.id, 
                reason=reason
            )
        
        # Get log channel
        settings = await db.get_settings(guild.id)
        if not settings or not settings[1]:  # log_channel_id
            return
        
        log_channel = guild.get_channel(settings[1])
        if not log_channel:
            return
        
        # Create log embed
        embed = discord.Embed(
            title="👢 Kick İşlemi Tespit Edildi",
            color=COLORS['warning'] if not is_whitelisted else COLORS['info'],
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(
            name="Kicklenen Kullanıcı",
            value=f"{user.mention} (`{user.id}`)",
            inline=True
        )
        
        embed.add_field(
            name="Yetkili",
            value=f"{moderator.mention} (`{moderator.id}`)",
            inline=True
        )
        
        embed.add_field(
            name="Sebep",
            value=reason or "Belirtilmemiş",
            inline=False
        )
        
        if is_whitelisted:
            embed.add_field(
                name="Durum",
                value="✅ Bu yetkili beyazlistte. Sınırı yok.",
                inline=False
            )
        else:
            remaining_rights = MAX_VIOLATIONS - violation_count
            embed.add_field(
                name="İhlal Durumu",
                value=f"⚠️ {violation_count}/{MAX_VIOLATIONS} ihlal. {remaining_rights} hakkı kaldı.",
                inline=False
            )
            
            # Check if should remove permissions
            if violation_count >= MAX_VIOLATIONS:
                await self.remove_dangerous_permissions(guild, moderator)
                embed.add_field(
                    name="Ceza",
                    value="🚫 Maksimum ihlal sayısına ulaşıldı. Tehlikeli yetkiler kaldırıldı!",
                    inline=False
                )
                embed.color = COLORS['error']
        
        try:
            await log_channel.send(embed=embed)
        except discord.Forbidden:
            pass
    
    async def handle_webhook_protection(self, guild, webhook, moderator):
        """Handle webhook protection logic"""
        if not moderator or moderator.bot:
            return
        
        # Check if moderator is whitelisted
        is_whitelisted = await db.is_whitelisted(moderator.id)
        
        # Add violation if not whitelisted
        violation_count = 0
        if not is_whitelisted:
            violation_count = await db.add_violation(
                moderator.id, 
                'webhook_create', 
                reason=f"Webhook oluşturuldu: {webhook.name}"
            )
        
        # Get log channel
        settings = await db.get_settings(guild.id)
        if not settings or not settings[1]:  # log_channel_id
            return
        
        log_channel = guild.get_channel(settings[1])
        if not log_channel:
            return
        
        # Create log embed
        embed = discord.Embed(
            title="🕸️ Webhook Oluşturuldu",
            color=COLORS['warning'] if not is_whitelisted else COLORS['info'],
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(
            name="Webhook Adı",
            value=webhook.name,
            inline=True
        )
        
        embed.add_field(
            name="Oluşturan",
            value=f"{moderator.mention} (`{moderator.id}`)",
            inline=True
        )
        
        embed.add_field(
            name="Kanal",
            value=webhook.channel.mention if webhook.channel else "Bilinmiyor",
            inline=True
        )
        
        if is_whitelisted:
            embed.add_field(
                name="Durum",
                value="✅ Bu yetkili beyazlistte. Sınırı yok.",
                inline=False
            )
        else:
            remaining_rights = MAX_VIOLATIONS - violation_count
            embed.add_field(
                name="İhlal Durumu",
                value=f"⚠️ {violation_count}/{MAX_VIOLATIONS} ihlal. {remaining_rights} hakkı kaldı.",
                inline=False
            )
            
            # Check if should remove permissions
            if violation_count >= MAX_VIOLATIONS:
                await self.remove_dangerous_permissions(guild, moderator)
                embed.add_field(
                    name="Ceza",
                    value="🚫 Maksimum ihlal sayısına ulaşıldı. Tehlikeli yetkiler kaldırıldı!",
                    inline=False
                )
                embed.color = COLORS['error']
                
                # Delete the webhook
                try:
                    await webhook.delete(reason="Koruma sistemi tarafından silindi - maksimum ihlal")
                    embed.add_field(
                        name="Eylem",
                        value="🗑️ Webhook otomatik olarak silindi.",
                        inline=False
                    )
                except discord.Forbidden:
                    embed.add_field(
                        name="Uyarı",
                        value="⚠️ Webhook silinemedi - yeterli yetki yok.",
                        inline=False
                    )
        
        try:
            await log_channel.send(embed=embed)
        except discord.Forbidden:
            pass
    
    async def remove_dangerous_permissions(self, guild, member):
        """Remove dangerous permissions from member"""
        try:
            # Get member object if we have user ID
            if isinstance(member, int):
                member = guild.get_member(member)
            
            if not member:
                return
            
            # List of dangerous permissions to remove
            dangerous_perms = [
                'administrator',
                'ban_members',
                'kick_members',
                'manage_guild',
                'manage_roles',
                'manage_channels',
                'manage_webhooks',
                'manage_messages',
                'mention_everyone'
            ]
            
            # Remove roles with dangerous permissions
            roles_to_remove = []
            for role in member.roles:
                if role == guild.default_role:
                    continue
                
                role_perms = role.permissions
                has_dangerous_perm = any(getattr(role_perms, perm, False) for perm in dangerous_perms)
                
                if has_dangerous_perm:
                    roles_to_remove.append(role)
            
            if roles_to_remove:
                await member.remove_roles(*roles_to_remove, reason="Koruma sistemi - maksimum ihlal sayısına ulaşıldı")
                
                # Send DM to user
                try:
                    embed = discord.Embed(
                        title="⚠️ Yetki Kaldırma",
                        description=f"**{guild.name}** sunucusunda maksimum ihlal sayısına ulaştığınız için tehlikeli yetkilerin kaldırıldı.",
                        color=COLORS['error']
                    )
                    embed.add_field(
                        name="Kaldırılan Roller",
                        value=", ".join([role.name for role in roles_to_remove]),
                        inline=False
                    )
                    embed.add_field(
                        name="Beyazlisteye Alınma",
                        value="Eğer bu bir hata olduğunu düşünüyorsanız, sunucu yöneticileri ile iletişime geçin.",
                        inline=False
                    )
                    await member.send(embed=embed)
                except discord.Forbidden:
                    pass
        
        except discord.Forbidden:
            pass
        except Exception as e:
            print(f"Error removing permissions: {e}")
    
    async def handle_role_protection(self, guild, role, moderator, action="create"):
        """Handle role creation/modification protection"""
        if not moderator or moderator.bot:
            return
        
        # Check if moderator is whitelisted
        is_whitelisted = await db.is_whitelisted(moderator.id)
        
        # Check if role has dangerous permissions
        dangerous_perms = ['administrator', 'ban_members', 'kick_members', 'manage_guild', 'manage_roles']
        has_dangerous_perm = any(getattr(role.permissions, perm, False) for perm in dangerous_perms)
        
        if not has_dangerous_perm:
            return  # No need to log safe roles
        
        # Add violation if not whitelisted
        violation_count = 0
        if not is_whitelisted:
            violation_count = await db.add_violation(
                moderator.id, 
                f'role_{action}', 
                reason=f"Tehlikeli yetkili rol {action}: {role.name}"
            )
        
        # Get log channel
        settings = await db.get_settings(guild.id)
        if not settings or not settings[1]:
            return
        
        log_channel = guild.get_channel(settings[1])
        if not log_channel:
            return
        
        # Create log embed
        embed = discord.Embed(
            title=f"🛡️ Tehlikeli Rol {action.title()}",
            color=COLORS['warning'] if not is_whitelisted else COLORS['info'],
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(
            name="Rol",
            value=f"{role.mention} (`{role.id}`)",
            inline=True
        )
        
        embed.add_field(
            name="Yetkili",
            value=f"{moderator.mention} (`{moderator.id}`)",
            inline=True
        )
        
        embed.add_field(
            name="İşlem",
            value=action.title(),
            inline=True
        )
        
        if is_whitelisted:
            embed.add_field(
                name="Durum",
                value="✅ Bu yetkili beyazlistte. Sınırı yok.",
                inline=False
            )
        else:
            remaining_rights = MAX_VIOLATIONS - violation_count
            embed.add_field(
                name="İhlal Durumu",
                value=f"⚠️ {violation_count}/{MAX_VIOLATIONS} ihlal. {remaining_rights} hakkı kaldı.",
                inline=False
            )
            
            if violation_count >= MAX_VIOLATIONS:
                await self.remove_dangerous_permissions(guild, moderator)
                embed.add_field(
                    name="Ceza",
                    value="🚫 Maksimum ihlal sayısına ulaşıldı. Tehlikeli yetkiler kaldırıldı!",
                    inline=False
                )
                embed.color = COLORS['error']
        
        try:
            await log_channel.send(embed=embed)
        except discord.Forbidden:
            pass

# Global protection system instance
protection = None