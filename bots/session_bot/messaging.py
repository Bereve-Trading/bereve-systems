import discord

async def send_fx_event_message(bot, event, channel_id, role_id=0):
    channel = bot.get_channel(channel_id)
    if channel is None:
        print(f"[warn] FX channel not found: {channel_id}")
        return

    base_message = event.get("message", "")
    if role_id and role_id != 0:
        description = f"<@&{role_id}>\n\n{base_message}"
    else:
        description = base_message

    embed = discord.Embed(
        title=event["name"],
        description=description,
        colour=0x1ABC9C,
    )

    await channel.send(embed=embed)
    print(f"[FX sent] {event['name']} to channel {channel_id}")
