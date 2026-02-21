from apscheduler.schedulers.asyncio import AsyncIOScheduler
from playwright.async_api import async_playwright
from os import getenv
import logging
import json
import io
import re
import urllib.parse

import discord
from discord.ext import commands
from discord import Thread

from fx_messages import broadcast_fx_event, broadcast_fx_news  # keep your existing message logic

log = logging.getLogger('discord')

# ─────────────────────────────────────────────
#   CONFIG (READ FROM ENVIRONMENT)
# ─────────────────────────────────────────────

TOKEN = getenv("DISCORD_AUTH_TOKEN")
GUILD_ID = int(getenv("DISCORD_GUILD_ID"))

ASIA_CHANNEL_ID = int(getenv("DISCORD_ASIA_CHANNEL_ID"))
LONDON_CHANNEL_ID = int(getenv("DISCORD_LONDON_CHANNEL_ID"))
NY_CHANNEL_ID = int(getenv("DISCORD_NY_CHANNEL_ID"))

TREE_BOT_ID = int(getenv("DISCORD_TREE_BOT_ID"))
TREE_CHANNEL_ID = int(getenv("DISCORD_TREE_CHANNEL_ID"))

log.info("Loaded channel IDs:")
log.info(" ASIA   : %s", ASIA_CHANNEL_ID)
log.info(" LONDON : %s", LONDON_CHANNEL_ID)
log.info(" NY     : %s", NY_CHANNEL_ID)

# 🔹 Map logical names to real channel IDs
CHANNEL_MAP = {
    "ASIA": ASIA_CHANNEL_ID,
    "LONDON": LONDON_CHANNEL_ID,
    "NY": NY_CHANNEL_ID,
}

# 🔹 Scheduler for FX events
scheduler = AsyncIOScheduler(timezone="UTC")

# 🔹 Load FX events config (times & names)
with open("fx_events.json", "r", encoding="utf-8") as f:
    FX_EVENTS = json.load(f)["events"]

# ─────────────────────────────────────────────
#   BOT INTENTS
# ─────────────────────────────────────────────

intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.message_content = True  # needed for commands

bot = commands.Bot(command_prefix="!", intents=intents)

# ─────────────────────────────────────────────
#   UTILITY FUNCTIONS
# ─────────────────────────────────────────────

def session_to_channel(session: str):
    session = session.lower()

    if session == "asia":
        return ASIA_CHANNEL_ID, "Asia Desk"
    if session == "london":
        return LONDON_CHANNEL_ID, "London Desk"
    if session == "newyork" or session == "ny":
        return NY_CHANNEL_ID, "New York Desk"

    return None, None


async def set_lock(channel: discord.TextChannel, locked: bool):
    """
    locked = True  → deny send
    locked = False → allow send
    """

    overwrite = channel.overwrites_for(channel.guild.default_role)
    overwrite.send_messages = not locked

    try:
        await channel.set_permissions(channel.guild.default_role, overwrite=overwrite)
        return True
    except discord.Forbidden:
        return False


async def run_fx_event(bot: commands.Bot, event: dict, channel_map: dict):
    """
    Wrapper around broadcast_fx_event:
    - Sends the embed(s)
    - Then locks/unlocks relevant session based on event['name']
    """
    # 1) Send the normal FX message(s)
    await broadcast_fx_event(bot, event, channel_map)

    # 2) Use the event name to decide locks/unlocks
    name = event["name"].lower()

    guild = bot.get_guild(GUILD_ID)
    if guild is None:
        return

    for part in name.split('_'):
        log.info(f'[FX event] Processing part: "{part}" of event name: "{event["name"]}"')
        # Decide which desk this event is about
        target_channel_id = None
        session_key = None
        desk_label = None

        if "asia" in part:
            target_channel_id = ASIA_CHANNEL_ID
            session_key = 'ASIA'
            desk_label = "Asia Desk"
        elif "london" in part:
            target_channel_id = LONDON_CHANNEL_ID
            session_key = 'LONDON'
            desk_label = "London Desk"
        elif next((True for n in ["newyork", "new york", "ny"] if n in part), False):
            target_channel_id = NY_CHANNEL_ID
            session_key = 'NY'
            desk_label = "New York Desk"

        # If we can't match it, just send the message and exit
        if target_channel_id is None:
            log.error(f'[FX error] No matching desk for event name: "{event["name"]}"')
            continue

        channel = guild.get_channel(target_channel_id)
        if channel is None:
            log.error(f'[FX error] No channel found for ID: {target_channel_id}')
            continue

        # Check for Open / Close in the name
        if "open" in part:
            # UNLOCK session
            ok = await set_lock(channel, locked=False)
            if ok:
                await channel.send(f"🔓 **{desk_label} unlocked** — session is now OPEN.")
                log.info(f'[FX event] Unlocked {desk_label}')
                await broadcast_fx_news(bot, session_key, channel_map)
            else:
                log.error(f'[FX error] Failed to unlock {desk_label} (missing permissions)')
            continue

        elif "close" in part:
            # LOCK session
            ok = await set_lock(channel, locked=True)
            if ok:
                await channel.send(f"🔐 **{desk_label} locked** — session is now CLOSED.")
                log.info(f'[FX event] Locked {desk_label}')
            else:
                log.error(f'[FX error] Failed to lock {desk_label} (missing permissions)')
            continue

        # Other event types (e.g. "Pre Open", "Reminder") just send the embed with no lock change.


# ─────────────────────────────────────────────
#   COMMANDS
# ─────────────────────────────────────────────

@bot.command(name="open")
@commands.has_permissions(administrator=True)
async def open_session(ctx, session: str):
    await handle_manual(ctx, session, unlock=True)

@bot.command(name="close")
@commands.has_permissions(administrator=True)
async def close_session(ctx, session: str):
    await handle_manual(ctx, session, unlock=False)


async def handle_manual(ctx, session: str, unlock: bool):
    session = session.lower()

    channel_map = {
        "asia": ASIA_CHANNEL_ID,
        "london": LONDON_CHANNEL_ID,
        "ny": NY_CHANNEL_ID,
        "newyork": NY_CHANNEL_ID,
    }

    if session not in channel_map:
        return await ctx.send("Use: asia / london / ny")

    channel = ctx.guild.get_channel(channel_map[session])

    await set_lock(channel, locked=not unlock)

    action = "opened" if unlock else "closed"
    await ctx.send(f"✔️ {session.title()} desk {action}.")

@bot.command(name="fx_schedule")
async def fx_schedule(ctx):
    """Show all configured FX session times."""
    lines = []
    for event in FX_EVENTS:
        lines.append(f"**{event['name']}** – `{event['time_utc']} UTC` → {', '.join(event['channels'])}")

    text = "\n".join(lines)
    await ctx.send(f"📅 **FX Session Schedule (UTC)**\n{text}")


@bot.command(name="fx_all_now")
async def fx_all_now(ctx):
    """Send ALL FX events now for testing (including locks/unlocks)."""
    for event in FX_EVENTS:
        await run_fx_event(bot, event, CHANNEL_MAP)

    await ctx.send("✅ Sent all FX session events for testing.")


@bot.command()
async def fx_test(ctx, event_name: str):
    """Test sending a specific FX event (including locks/unlocks)."""
    for event in FX_EVENTS:
        if event["name"].lower() == event_name.lower():
            await run_fx_event(bot, event, CHANNEL_MAP)
            await ctx.send(f"Sent test event: {event['name']}")
            return

    await ctx.send(f"No event found with name '{event_name}'.")


@bot.command(name="unlock")
@commands.has_permissions(administrator=True)
async def unlock(ctx, session: str):
    """Manually unlock a session desk."""
    channel_id, label = session_to_channel(session)

    if channel_id is None:
        return await ctx.send("Unknown session. Use: Asia, London, or NewYork.")

    channel = bot.get_channel(channel_id)

    ok = await set_lock(channel, locked=False)

    if not ok:
        return await ctx.send(f"❌ Missing permission to unlock {label}.")

    await ctx.send(f"🔓 **{label} unlocked** — traders can now speak.")


@bot.command(name="lock")
@commands.has_permissions(administrator=True)
async def lock(ctx, session: str):
    """Manually lock a session desk."""
    channel_id, label = session_to_channel(session)

    if channel_id is None:
        return await ctx.send("Unknown session. Use: Asia, London, or NewYork.")

    channel = bot.get_channel(channel_id)

    ok = await set_lock(channel, locked=True)

    if not ok:
        return await ctx.send(f"❌ Missing permission to lock {label}.")

    await ctx.send(f"🔐 **{label} locked** — chat closed.")


@bot.command(name="reset_sessions")
@commands.has_permissions(administrator=True)
async def reset_sessions(ctx):
    """Hard reset: lock all desks."""
    guild = ctx.guild
    if guild is None:
        return

    for session_name in ["asia", "london", "newyork"]:
        channel_id, label = session_to_channel(session_name)
        channel = guild.get_channel(channel_id)
        if channel:
            await set_lock(channel, locked=True)
            await channel.send(f"🔐 **{label} locked** — reset by admin.")

    await ctx.send("🔁 All FX desks have been **locked** (reset).")


@bot.command(name='chart2')
async def chart2(ctx, symbol: str, timeframe: str, *indicators):
    base_url = 'http://frontend-dev:3000/'
    
    # 1. Format the base positional arguments
    # Automatically append '_USDT' if the user just types 'BTC'
    formatted_symbol = symbol.upper()
    if '_' not in formatted_symbol:
        formatted_symbol += '_USDT'
        
    # 2. Use a list of tuples for parameters (instead of a dict)
    # This is crucial because a dict will overwrite 'sma=21' with 'sma=200'
    query_params = [
        ('symbol', formatted_symbol),
        ('timeframe', timeframe.lower()),
        ('download', 'true') # Always force the download flag
    ]
    
    # 3. Parse the dynamic indicators (e.g., 'sma21', 'kc20')
    # This Regex matches letters first, then numbers: group(1)='sma', group(2)='21'
    pattern = re.compile(r"^([a-zA-Z]+)(\d*)$")
    
    for item in indicators:
        match = pattern.match(item.lower())
        if match:
            indicator_name = match.group(1)
            indicator_value = match.group(2)
            
            # 2. THE FIX: If the regex didn't find any numbers, default to 'true'
            if not indicator_value:
                indicator_value = 'true'
                
            query_params.append((indicator_name, indicator_value))
            
    query_string = urllib.parse.urlencode(query_params)
    final_url = f"{base_url}?{query_string}"
    
    print(f"Generated URL: {final_url}")
    # You would then pass 'final_url' into your Playwright function here
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        async with page.expect_download() as download_info:
            await page.goto(final_url)
            
        download = await download_info.value        
        temp_path = await download.path()
        
        with open(temp_path, 'rb') as f:
            binary_content = f.read()
            
        await browser.close()

    file_name = 'chart_image.png'
    image_stream = io.BytesIO(binary_content)
    image_file = discord.File(image_stream, filename=file_name)

    embed = discord.Embed(
        title='Here is the requested chart', 
        color=discord.Color.teal()
    )

    embed.set_image(url=f'attachment://{file_name}')

    await ctx.send(embed=embed, file=image_file)


# ─────────────────────────────────────────────
#   SCHEDULING
# ─────────────────────────────────────────────

def schedule_fx_events(bot: commands.Bot):
    """
    Schedule all FX events (from fx_events.json) using APScheduler.
    Each event will call run_fx_event which:
    - sends the embed(s)
    - handles any lock/unlock logic
    """
    for event in FX_EVENTS:
        name = event["name"]
        time_utc = event["time_utc"]
        hour, minute = map(int, time_utc.split(":"))

        scheduler.add_job(
            run_fx_event,
            "cron",
            hour=hour,
            minute=minute,
            args=[bot, event, CHANNEL_MAP],
            id=name,
            replace_existing=True,
        )

        log.info(f"[FX scheduled] {name} at {time_utc} UTC")

    scheduler.start()


# ─────────────────────────────────────────────
#   ON READY
# ─────────────────────────────────────────────

@bot.event
async def on_ready():
    log.info(f"Logged in as {bot.user} (ID: {bot.user.id})")
    log.info("Bot is running.")
    schedule_fx_events(bot)


@bot.event
async def on_message(message):
    is_tree_thread = isinstance(message.channel, Thread) and message.channel.parent.id == TREE_CHANNEL_ID

    if message.author.id == TREE_BOT_ID and not is_tree_thread:
        if message.mentions:
            await message.mentions[0].send(f'Please run "fc" commands inside a thread in https://discord.com/channels/{GUILD_ID}/{TREE_CHANNEL_ID}')
        await message.delete()
        return

    await bot.process_commands(message)

    # msg = message.content

    # if msg.startswith('!chart'):

    #     url = msg.split(' ')[1]

    #     async with async_playwright() as p:
    #         browser = await p.chromium.launch(headless=True)
    #         page = await browser.new_page()

    #         async with page.expect_download() as download_info:
    #             await page.goto(url)
                
    #         download = await download_info.value        
    #         temp_path = await download.path()
            
    #         with open(temp_path, 'rb') as f:
    #             binary_content = f.read()
                
    #         await browser.close()

    #     file_name = 'chart_image.png'
    #     image_stream = io.BytesIO(binary_content)
    #     image_file = discord.File(image_stream, filename=file_name)

    #     embed = discord.Embed(
    #         title='Here is the requested chart', 
    #         color=discord.Color.teal()
    #     )
    
    #     embed.set_image(url=f'attachment://{file_name}')
    
    #     await message.channel.send(embed=embed, file=image_file)

    #     return


bot.run(TOKEN)
