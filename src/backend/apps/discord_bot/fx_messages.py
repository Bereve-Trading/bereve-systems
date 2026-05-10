import discord
import logging
from itertools import batched
from aiohttp import ClientSession
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

log = logging.getLogger('django')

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

# Map news impact to discord emojis
IMPACT_MAP = {
    'High': '🟥',
    'Medium': '🟧',
    'Low': '🟨',
    'Holiday': '⬜'
}

# Map session key to countries
COUNTRY_MAP = {
    'ASIA': ['CNY', 'JPY', 'AUD'],
    'LONDON': ['GBP', 'EUR', 'CHF'],
    'NY': ['USD', 'CAD']
}

FX_CALENDAR_URL = 'https://nfs.faireconomy.media/ff_calendar_thisweek.json'


async def broadcast_fx_event(bot, event, channel_map):
    channel_keys = event.get("channels", [])
    name = event.get("name", "FX Session")
    message_text = event.get("message", "")
    time_local = event.get("time_local", "??:??")
    timezone_str = event.get("timezone", "UTC")
    session_time = f"{time_local} {timezone_str}"

    volatility = event.get("volatility", "Moderate")
    strategy = event.get("strategy", "Look for clean setups at session opens and closes.")

    for key in channel_keys:
        channel_id = channel_map.get(key)
        if not channel_id:
            log.warning(f"[FX event] No channel mapped for '{key}'")
            continue

        channel = bot.get_channel(channel_id)
        if not channel:
            log.warning(f"[FX event] Channel not found for ID {channel_id}")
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


async def broadcast_fx_news(bot, session_key, channel_map):
    # Normalise session key (e.g. "asia" -> "ASIA")
    session_key = str(session_key).upper()

    if not (channel_id := channel_map.get(session_key)):
        log.warning(f"[FX news] No channel mapped for '{session_key}'")
        return None

    if not (channel := bot.get_channel(channel_id)):
        log.warning(f"[FX news] Channel not found for ID {channel_id}")
        return None

    async with ClientSession() as session:
        async with session.get(FX_CALENDAR_URL) as resp:
            resp.raise_for_status()
            events = await resp.json()

    if not events:
        log.info('[FX news] no news events found for today')
        return None

    dt_now = datetime.now(ZoneInfo('America/New_York')).replace(second=0, microsecond=0)
    dt_start = dt_now - timedelta(minutes = 5)
    dt_end = dt_now + timedelta(hours = 8)
    embed_color = COLOR_MAP.get(session_key, discord.Color.dark_grey())
    countries = COUNTRY_MAP[session_key]

    session_events = []
    for event in events:
        if event['country'] not in countries:
            continue
        dt = datetime.fromisoformat(event['date'])
        if dt_start < dt < dt_end:
            event['dt'] = dt
            session_events.append(event)

    if not session_events:
        log.info(f'[FX news] no news events found for {session_key} session')
        return None

    for idx, batch in enumerate(batched(session_events, 12)):
        if not idx:
            embed = discord.Embed(
                title=f'{session_key} News',
                description='Events for current trading session.',
                colour=embed_color,
            )
        else:
            embed = discord.Embed(
                colour=embed_color,
            )

        value = '```\nTIME      CCY     EVENT\n'

        for event in batch:
            value += f"{event['dt'].strftime('%I:%M %p')}  {event['country']}  {IMPACT_MAP.get(event['impact'], '⬛')} {event['title']}\n"

        embed.add_field(
            name='',
            value=value + '\n```'
        )

        embed.set_footer(text='Bereve | Automated Session Engine')
        embed.timestamp = datetime.now(timezone.utc)

        await channel.send(embed=embed)

