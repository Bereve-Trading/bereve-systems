from apscheduler.schedulers.asyncio import AsyncIOScheduler
from playwright.async_api import async_playwright
from os import getenv
import logging
import json
import io
import re
import urllib.parse
import aiohttp

import discord
from discord.ext import commands
from discord import Thread

from apps.discord_bot.fx_messages import broadcast_fx_event, broadcast_fx_news  # keep your existing message logic

log = logging.getLogger('django')

# ─────────────────────────────────────────────
#   CONFIG (READ FROM ENVIRONMENT)
# ─────────────────────────────────────────────

GUILD_ID = int(getenv("DISCORD_GUILD_ID"))

ASIA_CHANNEL_ID = int(getenv("DISCORD_ASIA_CHANNEL_ID"))
LONDON_CHANNEL_ID = int(getenv("DISCORD_LONDON_CHANNEL_ID"))
NY_CHANNEL_ID = int(getenv("DISCORD_NY_CHANNEL_ID"))

TREE_BOT_ID = int(getenv("DISCORD_TREE_BOT_ID"))
TREE_CHANNEL_ID = int(getenv("DISCORD_TREE_CHANNEL_ID"))

ENVIRON = getenv("ENVIRON")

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
with open("apps/discord_bot/fx_events.json", "r", encoding="utf-8") as f:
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
        lines.append(f"**{event['name']}** – `{event['time_local']} {event['timezone']}` → {', '.join(event['channels'])}")

    text = "\n".join(lines)
    await ctx.send(f"📅 **FX Session Schedule**\n{text}")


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


_cached_schema = None


@bot.command(name='chart2')
async def chart2(ctx, symbol: str = None, timeframe: str = None, *indicators):
    global _cached_schema
    base_url = f'http://frontend-{ENVIRON}:3000/'
    schema_url = 'http://localhost:8000/api/openapi.json'
    
    # --- 1. Fetch & Parse the OpenAPI Schema (Needed for both help and validation) ---
    if not _cached_schema:
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(schema_url) as resp:
                    if resp.status == 200:
                        _cached_schema = await resp.json()
                    else:
                        await ctx.send("❌ Error: Could not fetch API schema.")
                        return
            except Exception as e:
                await ctx.send(f"❌ Error connecting to API docs: {e}")
                return

    try:
        api_params = _cached_schema['paths']['/api/charts']['get']['parameters']
    except KeyError:
        await ctx.send("❌ Error: `/api/charts` endpoint not found in the OpenAPI schema.")
        return

    valid_params = {}
    for param in api_params:
        name = param['name']
        schema_info = param.get('schema', {})
        
        param_type = schema_info.get('type')
        if not param_type and 'anyOf' in schema_info:
            types = [t.get('type') for t in schema_info['anyOf'] if t.get('type') != 'null']
            param_type = types[0] if types else 'string'
            
        is_array = param_type == 'array'
        item_type = schema_info.get('items', {}).get('type') if is_array else None
        
        valid_params[name] = {
            'type': param_type,
            'is_array': is_array,
            'item_type': item_type,
            'description': param.get('description', 'No description available.')
        }

    # --- 2. THE HELP MENU INTERCEPT ---
    if symbol is None or symbol.lower() == 'help':
        embed = discord.Embed(
            title="📈 Chart Command Help",
            description="**Usage:** `!chart2 <symbol> <timeframe> [indicators...]`\n**Example:** `!chart2 BTC/USDT 1h sma21 rsi14 vwap`",
            color=discord.Color.blue()
        )
        
        base_args_text = ""
        indicators_text = ""
        
        for name, info in valid_params.items():
            desc = info['description']
            expected_type = info['item_type'] if info['is_array'] else info['type']
            
            # Create friendly hints based on the expected data type
            type_hint = ""
            if expected_type == 'integer':
                type_hint = f"*(Expects number, e.g., `{name}20`)*"
            elif expected_type == 'boolean':
                type_hint = f"*(Toggle, just type `{name}`)*"

            if name in ['symbol', 'timeframe', 'limit']:
                base_args_text += f"**`{name}`**\n└ {desc}\n"
            else:
                indicators_text += f"**`{name}`** {type_hint}\n└ {desc}\n"
        
        embed.add_field(name="Base Arguments", value=base_args_text, inline=False)
        embed.add_field(name="Available Indicators", value=indicators_text, inline=False)
        
        await ctx.send(embed=embed)
        return

    # --- 3. Enforce Required Arguments for normal execution ---
    if timeframe is None:
        await ctx.send("❌ **Missing Timeframe!**\nCorrect Usage: `!chart2 <symbol> <timeframe> [indicators...]`\nType `!chart2 help` for more info.")
        return

    # --- 4. Format the base positional arguments ---
    formatted_symbol = symbol.upper()
    if not formatted_symbol.endswith('USDT'):
        formatted_symbol += '/USDT'
        
    query_params = [
        ('symbol', formatted_symbol),
        ('timeframe', timeframe.lower()),
        ('download', 'true')
    ]
    
    # --- 5. Parse and Validate Dynamic Indicators ---
    pattern = re.compile(r"^([a-zA-Z]+)(\d*)$")
    errors = []
    
    for item in indicators:
        match = pattern.match(item.lower())
        if not match:
            errors.append(f"• `{item}` is improperly formatted. Expected letters followed by optional numbers (e.g., `sma21`).")
            continue
            
        indicator_name = match.group(1)
        indicator_value = match.group(2)
        
        if not indicator_value:
            indicator_value = 'true'
            
        if indicator_name not in valid_params:
            errors.append(f"• `{indicator_name}` is not a recognized parameter.")
            continue
            
        param_info = valid_params[indicator_name]
        expected_type = param_info['item_type'] if param_info['is_array'] else param_info['type']
        
        if expected_type == 'integer' and not indicator_value.isdigit():
            errors.append(f"• `{indicator_name}` requires a number (e.g. `{indicator_name}20`).")
            continue
        elif expected_type == 'boolean' and indicator_value.lower() not in ['true', 'false', '1', '0']:
            errors.append(f"• `{indicator_name}` is a toggle but received an invalid value.")
            continue

        query_params.append((indicator_name, indicator_value))
        
    if errors:
        error_msg = "**Validation Errors:**\n" + "\n".join(errors) + "\n*Type `!chart2 help` for a list of valid indicators.*"
        await ctx.send(error_msg)
        return

    query_string = urllib.parse.urlencode(query_params)
    final_url = f"{base_url}?{query_string}"
    
    print(f"Generated URL: {final_url}")
    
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
        title=f"{symbol.upper()} {timeframe.upper()} Chart", 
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
        time_local = event.get("time_local", "00:00")
        tz = event.get("timezone", "UTC")
        hour, minute = map(int, time_local.split(":"))

        scheduler.add_job(
            run_fx_event,
            "cron",
            hour=hour,
            minute=minute,
            timezone=tz,
            args=[bot, event, CHANNEL_MAP],
            id=name,
            replace_existing=True,
        )

        log.info(f"[FX scheduled] {name} at {time_local} {tz}")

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
