
import discord
from discord.ext import commands
from discord import app_commands
import json
import re
from datetime import timedelta

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

with open("config.json") as f:
    config = json.load(f)

def load_warnings():
    try:
        with open("warnings.json") as f:
            return json.load(f)
    except:
        return {}

def save_warnings(data):
    with open("warnings.json", "w") as f:
        json.dump(data, f, indent=4)

warnings_db = load_warnings()
message_cache = {}
bad_words = ["küfür1", "küfür2"]

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Bot aktif: {bot.user}")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if any(word in message.content.lower() for word in bad_words):
        await message.delete()
        await message.channel.send(f"{message.author.mention} küfür yasak!", delete_after=5)

    if config["anti_link"] and re.search(r"https?://", message.content):
        if not any(role.name in config["link_whitelist_roles"] for role in message.author.roles):
            await message.delete()
            await message.channel.send(f"{message.author.mention} link atmak yasak!", delete_after=5)

    user_id = str(message.author.id)
    if user_id not in message_cache:
        message_cache[user_id] = []

    message_cache[user_id].append(message.created_at)

    if len(message_cache[user_id]) > 5:
        diff = (message_cache[user_id][-1] - message_cache[user_id][0]).seconds
        if diff < 5:
            await message.author.timeout(timedelta(minutes=5))
            await message.channel.send(f"{message.author.mention} spam nedeniyle timeout yedi!")
            message_cache[user_id] = []

    await bot.process_commands(message)

@bot.tree.command(name="ban", description="Bir üyeyi banlar.")
@app_commands.checks.has_permissions(ban_members=True)
async def ban(interaction: discord.Interaction, member: discord.Member, reason: str = "Sebep belirtilmedi"):
    await member.ban(reason=reason)
    await interaction.response.send_message(f"{member} banlandı.")

@bot.tree.command(name="kick", description="Bir üyeyi atar.")
@app_commands.checks.has_permissions(kick_members=True)
async def kick(interaction: discord.Interaction, member: discord.Member, reason: str = "Sebep belirtilmedi"):
    await member.kick(reason=reason)
    await interaction.response.send_message(f"{member} atıldı.")

@bot.tree.command(name="warn", description="Bir üyeye uyarı verir.")
@app_commands.checks.has_permissions(manage_messages=True)
async def warn(interaction: discord.Interaction, member: discord.Member, reason: str):
    guild_id = str(interaction.guild.id)
    user_id = str(member.id)

    if guild_id not in warnings_db:
        warnings_db[guild_id] = {}
    if user_id not in warnings_db[guild_id]:
        warnings_db[guild_id][user_id] = []

    warnings_db[guild_id][user_id].append(reason)
    save_warnings(warnings_db)

    await interaction.response.send_message(f"{member} uyarıldı. Toplam uyarı: {len(warnings_db[guild_id][user_id])}")

@bot.tree.command(name="warnings", description="Bir kullanıcının uyarılarını gösterir.")
async def warnings(interaction: discord.Interaction, member: discord.Member):
    guild_id = str(interaction.guild.id)
    user_id = str(member.id)

    if guild_id in warnings_db and user_id in warnings_db[guild_id]:
        warn_list = warnings_db[guild_id][user_id]
        text = "\n".join([f"{i+1}. {w}" for i, w in enumerate(warn_list)])
    else:
        text = "Uyarı yok."

    await interaction.response.send_message(text)

bot.run(config["token"])
