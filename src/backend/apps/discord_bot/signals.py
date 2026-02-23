import asyncio
from os import environ
from apps.bereve.utils.output import print_msg
from django.dispatch import receiver
from django_asgi_lifespan.signals import asgi_startup, asgi_shutdown
from apps.discord_bot.session_unlock_bot import bot

bot_task = None

@receiver(asgi_startup)
async def start_discord_bot(sender, **kwargs):
    global bot_task
    TOKEN = environ.get('DISCORD_AUTH_TOKEN')
    
    if TOKEN:
        bot_task = asyncio.create_task(bot.start(TOKEN))
        print_msg('✅ Discord bot task created.')
    else:
        print_msg('⚠️ DISCORD_AUTH_TOKEN not found. Bot will not start.')

@receiver(asgi_shutdown)
async def stop_discord_bot(sender, **kwargs):
    global bot_task
    print_msg('🛑 Shutting down Discord bot...')
    await bot.close()
    if bot_task:
        bot_task.cancel()