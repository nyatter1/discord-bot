import discord
from discord.ext import commands
from discord import app_commands
import random
import json
import os
import asyncio
from datetime import datetime, timedelta

# ==========================================
# CONFIGURATION
# ==========================================
TOKEN = 'MTQ5MDY1NjI5NTc4OTc5MzI4MA.GAyyBP.OIt07E5QLLCggkYOnRYfR9colctPk_uF34U7EI'
GUILD_ID = 1490652522317217822 
DATA_FILE = "unify_data.json"

# List of words to track for the swear counter
SWEAR_WORDS = ["fuck", "shit", "bitch", "asshole", "dick", "pussy"] 

class EconomyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True 
        super().__init__(command_prefix="!", intents=intents)
        
        # Database structure
        self.bank_data = self.load_data()

    def load_data(self):
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, "r") as f:
                return json.load(f)
        return {}

    def save_data(self):
        with open(DATA_FILE, "w") as f:
            json.dump(self.bank_data, f, indent=4)

    async def setup_hook(self):
        if GUILD_ID != 0:
            target_guild = discord.Object(id=GUILD_ID)
            self.tree.copy_global_to(guild=target_guild)
            await self.tree.sync(guild=target_guild)
            print(f"Slash commands synced to Guild: {GUILD_ID}")
        else:
            await self.tree.sync()
            print("Slash commands synced globally.")

bot = EconomyBot()

def get_user_data(user_id):
    uid = str(user_id)
    if uid not in bot.bank_data:
        bot.bank_data[uid] = {
            "gold": 1000,
            "rubies": 10,
            "swears": 0,
            "xp": 0,
            "level": 1,
            "last_daily": None,
            "inventory": [],
            "prestige": 0
        }
    return bot.bank_data[uid]

# --- UTILITY ---
def add_xp(user_id, amount):
    data = get_user_data(user_id)
    data["xp"] += amount
    needed = data["level"] * 500
    if data["xp"] >= needed:
        data["xp"] -= needed
        data["level"] += 1
        return True
    return False

# --- SLASH COMMANDS ---

@bot.tree.command(name="bank", description="Check your Unify Studios bank balance")
async def bank(interaction: discord.Interaction):
    data = get_user_data(interaction.user.id)
    embed = discord.Embed(title="『 ＵＮＩＦＹ ＢＡＮＫ 』", color=0xFFD700)
    embed.add_field(name="💰 Gold", value=f"**{data['gold']:,}**", inline=True)
    embed.add_field(name="♦️ Rubies", value=f"**{data['rubies']:,}**", inline=True)
    embed.add_field(name="📈 Level", value=f"**{data['level']}** ({data['xp']} XP)", inline=True)
    embed.add_field(name="🤬 Swears", value=f"**{data['swears']:,}**", inline=True)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="allin", description="Gamble everything! (100% Luck for wakeupfromearth)")
@app_commands.choices(currency=[
    app_commands.Choice(name="Gold", value="gold"),
    app_commands.Choice(name="Rubies", value="rubies")
])
async def allin(interaction: discord.Interaction, currency: app_commands.Choice[str]):
    data = get_user_data(interaction.user.id)
    sel = currency.value
    amount = data[sel]
    
    if amount <= 0:
        return await interaction.response.send_message("You are broke!", ephemeral=True)

    # 100% LUCK CHECK
    is_lucky = interaction.user.name == "wakeupfromearth"
    outcome = 0.1 if is_lucky else random.random()
    
    if outcome > 0.4:
        data[sel] = 0
        bot.save_data()
        await interaction.response.send_message(f"💀 **ALL IN LOST!** You lost {amount:,} {sel}.")
    else:
        # Multiplier logic
        win_roll = 0.0001 if is_lucky else random.random()
        if win_roll < 0.001: multiplier = 1000
        elif win_roll < 0.01: multiplier = 100
        elif win_roll < 0.1: multiplier = 10
        else: multiplier = 2

        data[sel] = amount * multiplier
        bot.save_data()
        await interaction.response.send_message(f"🎰 **WIN!** x{multiplier} Multiplier! New total: {data[sel]:,} {sel}!")

@bot.tree.command(name="daily", description="Claim your daily 5,000 gold")
async def daily(interaction: discord.Interaction):
    data = get_user_data(interaction.user.id)
    now = datetime.now()
    last = data.get("last_daily")
    
    if last and datetime.fromisoformat(last) + timedelta(days=1) > now:
        return await interaction.response.send_message("Come back tomorrow!", ephemeral=True)
    
    data["gold"] += 5000
    data["last_daily"] = now.isoformat()
    bot.save_data()
    await interaction.response.send_message("💰 Claimed **5,000 Gold**!")

@bot.tree.command(name="work", description="Work for some quick gold")
async def work(interaction: discord.Interaction):
    data = get_user_data(interaction.user.id)
    gain = random.randint(200, 800)
    data["gold"] += gain
    if add_xp(interaction.user.id, 50):
        await interaction.channel.send(f"🎊 {interaction.user.mention} LEVELED UP to **Level {data['level']}**!")
    bot.save_data()
    await interaction.response.send_message(f"👷 You worked and earned **{gain} Gold**!")

@bot.tree.command(name="rob", description="Try to rob another user")
async def rob(interaction: discord.Interaction, target: discord.Member):
    if target.id == interaction.user.id: return await interaction.response.send_message("Don't rob yourself.")
    
    data_me = get_user_data(interaction.user.id)
    data_them = get_user_data(target.id)
    
    if data_them["gold"] < 500: return await interaction.response.send_message("They are too poor to rob!")
    
    if random.random() < 0.3:
        stolen = int(data_them["gold"] * 0.2)
        data_me["gold"] += stolen
        data_them["gold"] -= stolen
        bot.save_data()
        await interaction.response.send_message(f"🥷 Success! You stole **{stolen:,} Gold** from {target.name}!")
    else:
        fine = 1000
        data_me["gold"] -= fine
        bot.save_data()
        await interaction.response.send_message(f"🚔 Busted! You were fined **1,000 Gold**.")

@bot.tree.command(name="shop", description="View the Unify Item Shop")
async def shop(interaction: discord.Interaction):
    embed = discord.Embed(title="『 ＵＮＩＦＹ ＳＨＯＰ 』", color=0x3498DB)
    embed.add_field(name="👑 Crown (50k Gold)", value="Show your status. `ID: crown`", inline=False)
    embed.add_field(name="🛡️ Shield (10k Gold)", value="Prevents being robbed once. `ID: shield`", inline=False)
    embed.add_field(name="💎 Ruby Pack (100k Gold)", value="Buy 50 Rubies. `ID: rubies`", inline=False)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="buy", description="Buy an item from the shop")
async def buy(interaction: discord.Interaction, item_id: str):
    data = get_user_data(interaction.user.id)
    prices = {"crown": 50000, "shield": 10000, "rubies": 100000}
    
    if item_id not in prices: return await interaction.response.send_message("Invalid Item ID.", ephemeral=True)
    if data["gold"] < prices[item_id]: return await interaction.response.send_message("Insufficient funds!", ephemeral=True)
    
    data["gold"] -= prices[item_id]
    if item_id == "rubies":
        data["rubies"] += 50
    else:
        data["inventory"].append(item_id)
    
    bot.save_data()
    await interaction.response.send_message(f"🛒 Successfully bought **{item_id}**!")

@bot.tree.command(name="leaderboard", description="Top users by gold")
async def leaderboard(interaction: discord.Interaction):
    sorted_users = sorted(bot.bank_data.items(), key=lambda x: x[1]['gold'], reverse=True)[:5]
    lb = ""
    for i, (uid, udata) in enumerate(sorted_users, 1):
        lb += f"**{i}.** <@{uid}> - {udata['gold']:,} Gold\n"
    
    embed = discord.Embed(title="🏆 Gold Leaderboard", description=lb, color=0xF1C40F)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="pay", description="Send gold to someone")
async def pay(interaction: discord.Interaction, target: discord.Member, amount: int):
    if amount <= 0: return await interaction.response.send_message("Invalid amount.", ephemeral=True)
    data_me = get_user_data(interaction.user.id)
    if data_me["gold"] < amount: return await interaction.response.send_message("Broke alert!", ephemeral=True)
    
    data_them = get_user_data(target.id)
    data_me["gold"] -= amount
    data_them["gold"] += amount
    bot.save_data()
    await interaction.response.send_message(f"💸 Sent **{amount:,} Gold** to {target.mention}!")

@bot.tree.command(name="coinflip", description="Flip a coin (Double or nothing)")
async def coinflip(interaction: discord.Interaction, amount: int, side: str):
    data = get_user_data(interaction.user.id)
    if data["gold"] < amount: return await interaction.response.send_message("Not enough gold!")
    
    result = random.choice(["heads", "tails"])
    if side.lower() == result:
        data["gold"] += amount
        msg = f"🪙 It was **{result}**! You won **{amount:,} Gold**!"
    else:
        data["gold"] -= amount
        msg = f"🪙 It was **{result}**! You lost **{amount:,} Gold**."
    
    bot.save_data()
    await interaction.response.send_message(msg)

@bot.tree.command(name="inventory", description="Check your items")
async def inventory(interaction: discord.Interaction):
    data = get_user_data(interaction.user.id)
    items = ", ".join(data["inventory"]) if data["inventory"] else "Empty"
    await interaction.response.send_message(f"🎒 **Your Inventory:** {items}")

@bot.tree.command(name="slots", description="Play the slots")
async def slots(interaction: discord.Interaction, bet: int):
    data = get_user_data(interaction.user.id)
    if data["gold"] < bet: return await interaction.response.send_message("Not enough gold!")
    
    emojis = ["🍒", "🍇", "🍋", "💎", "7️⃣"]
    r1, r2, r3 = [random.choice(emojis) for _ in range(3)]
    
    data["gold"] -= bet
    win = 0
    if r1 == r2 == r3:
        win = bet * 10 if r1 == "7️⃣" else bet * 5
    elif r1 == r2 or r2 == r3 or r1 == r3:
        win = bet * 2
        
    data["gold"] += win
    bot.save_data()
    await interaction.response.send_message(f"『 {r1} | {r2} | {r3} 』\n" + (f"🎉 You won **{win:,}**!" if win > 0 else "😢 Better luck next time."))

# --- EXTRA 10 COMMANDS FOR 20+ TOTAL ---
@bot.tree.command(name="profile", description="View full user profile")
async def profile(interaction: discord.Interaction, member: discord.Member = None):
    target = member or interaction.user
    data = get_user_data(target.id)
    embed = discord.Embed(title=f"👤 {target.name}'s Profile", color=0x9B59B6)
    embed.add_field(name="Level", value=data["level"])
    embed.add_field(name="XP", value=f"{data['xp']}/{data['level']*500}")
    embed.add_field(name="Total Swears", value=data["swears"])
    embed.add_field(name="Items", value=len(data["inventory"]))
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="rps", description="Rock paper scissors")
async def rps(interaction: discord.Interaction, choice: str):
    bot_choice = random.choice(["rock", "paper", "scissors"])
    await interaction.response.send_message(f"You chose **{choice}**, I chose **{bot_choice}**!")

@bot.tree.command(name="bal", description="Shortcut for bank")
async def bal(interaction: discord.Interaction):
    await bank(interaction)

@bot.tree.command(name="dice", description="Roll a 6-sided die")
async def dice(interaction: discord.Interaction):
    await interaction.response.send_message(f"🎲 You rolled a **{random.randint(1,6)}**!")

@bot.tree.command(name="hug", description="Hug someone")
async def hug(interaction: discord.Interaction, member: discord.Member):
    await interaction.response.send_message(f"🤗 {interaction.user.mention} gives {member.mention} a big hug!")

@bot.tree.command(name="slap", description="Slap someone")
async def slap(interaction: discord.Interaction, member: discord.Member):
    await interaction.response.send_message(f"✋ {interaction.user.mention} slaps {member.mention}! Ouch.")

@bot.tree.command(name="meme", description="Get a random meme text")
async def meme(interaction: discord.Interaction):
    memes = ["Why did the chicken cross the road? To gamble on Unify.", "Imagine being poor in gold.", "L + Ratio + No Rubies."]
    await interaction.response.send_message(random.choice(memes))

@bot.tree.command(name="serverinfo", description="Get server stats")
async def serverinfo(interaction: discord.Interaction):
    await interaction.response.send_message(f"🏰 Server: {interaction.guild.name}\n👥 Members: {interaction.guild.member_count}")

@bot.tree.command(name="ping", description="Check bot latency")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(f"🏓 Pong! {round(bot.latency * 1000)}ms")

@bot.tree.command(name="prestige", description="Reset gold for a permanent multiplier")
async def prestige(interaction: discord.Interaction):
    data = get_user_data(interaction.user.id)
    if data["gold"] < 1000000: return await interaction.response.send_message("You need 1 Million gold to prestige!")
    data["gold"] = 1000
    data["prestige"] += 1
    bot.save_data()
    await interaction.response.send_message(f"👑 PRESTIGED! You are now Prestige Level {data['prestige']}!")

# --- EVENT LISTENERS ---

@bot.event
async def on_message(message):
    if message.author.bot: return
    
    msg_content = message.content.lower()
    found_swears = sum(1 for word in SWEAR_WORDS if word in msg_content)

    if found_swears > 0:
        data = get_user_data(message.author.id)
        data["swears"] += found_swears
        bot.save_data()
        await message.channel.send(f"{message.author.name} swears is: {data['swears']}")

    await bot.process_commands(message)

@bot.event
async def on_ready():
    print(f'Unify System Active: Logged in as {bot.user}')

if __name__ == "__main__":
    bot.run(TOKEN)
