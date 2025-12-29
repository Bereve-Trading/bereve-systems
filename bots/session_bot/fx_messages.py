import discord
import logging
from datetime import datetime

log = logging.getLogger('discord')

# Map session keys to flag emojis
FLAG_MAP = {
    "ASIA": "🇯🇵",
    "LONDON": "🇬🇧",
    "NY": "🇺🇸"
}

# Map session keys to embed colours
COLOR_MAP = {
    "ASIA": discord.Color.blue(),    # calm Asia
    "LONDON": discord.Color.gold(),  # golden London
    "NY": discord.Color.red()        # aggressive NY
}


async def broadcast_fx_event(bot, event, channel_map):
    channel_keys = event.get("channels", [])
    name = event.get("name", "FX Session")
    message_text = event.get("message", "")
    session_time = event.get("time_utc", "??:??")

    volatility = event.get("volatility", "Moderate")
    strategy = event.get("strategy", "Look for clean setups at session opens and closes.")

    for key in channel_keys:
        channel_id = channel_map.get(key)
        if not channel_id:
            log.warning(f"[FX warn] No channel mapped for '{key}'")
            continue

        channel = bot.get_channel(channel_id)
        if not channel:
            log.warning(f"[FX warn] Channel not found for ID {channel_id}")
            continue
        # Normalise session key (e.g. "asia" -> "ASIA")
        session_key = str(key).upper()

        # Pick flag + colour for this session
        flag = FLAG_MAP.get(session_key, "")
        color = COLOR_MAP.get(session_key, discord.Color.dark_grey())

        embed = discord.Embed(
            title=f"{flag} {name}",
            description=message_text,
            colour=color,
        )

        embed = discord.Embed(
            title=f"**{name}**",
            description=message_text,
            colour=discord.Color.gold()
        )

        embed.add_field(
            name="⏰ Session Time (UTC)",
            value=f"`{session_time}`",
            inline=True
        )

        embed.add_field(
            name="📈 Expected Volatility",
            value=volatility,
            inline=True
        )

        embed.add_field(
            name="🎯 Strategy Focus",
            value=strategy,
            inline=False
        )

        embed.set_footer(text="Bereve | Automated Session Engine")
        embed.timestamp = datetime.utcnow()

        await channel.send(embed=embed)
        log.info(f"[FX sent] {name} → {key} ({channel_id})")

