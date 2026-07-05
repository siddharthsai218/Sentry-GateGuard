import discord
import os

from dotenv import load_dotenv
from supabase import create_client, Client
from discord.ext import commands, tasks


load_dotenv()

TOKEN          = os.getenv("DISCORD_TOKEN")
LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID"))
SUPABASE_URL   = os.getenv("SUPABASE_URL")
SUPABASE_KEY   = os.getenv("SUPABASE_SERVICE_KEY")  





supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


intents = discord.Intents.default()
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

processed_users = set()


def normalize_id(val):
    return str(val).strip().replace(".0", "")

async def safe_add_role(member, role):
    if role and role not in member.roles:
        await member.add_roles(role)

async def safe_remove_role(member, role):
    if role and role in member.roles:
        await member.remove_roles(role)

def get_member_from_db(discord_id):
    """Fetch a single member by discord_id. Returns dict or None."""
    result = supabase.table("members") \
        .select("discord_id, semester") \
        .eq("discord_id", normalize_id(discord_id)) \
        .maybe_single() \
        .execute()
    return result.data

def get_all_members_from_db():
    """Fetch all members for sync loop."""
    result = supabase.table("members") \
        .select("discord_id, semester") \
        .execute()
    return result.data or []

def get_next_faction(faction_roles):
    """
    Sequential round-robin using a persistent counter in Supabase.
    Person 1 → faction[0], Person 2 → faction[1] ... Person 9 → faction[0]
    """
    result = supabase.table("bot_state") \
        .select("value") \
        .eq("key", "faction_counter") \
        .single() \
        .execute()

    counter = result.data["value"]
    chosen  = faction_roles[counter % len(faction_roles)]

    supabase.table("bot_state") \
        .update({"value": counter + 1}) \
        .eq("key", "faction_counter") \
        .execute()

    return chosen


@tasks.loop(minutes=2)
async def sync_users():
    await bot.wait_until_ready()

    try:
        data = get_all_members_from_db()
    except Exception as e:
        print("Supabase error:", e)
        return

    db_map = {normalize_id(r["discord_id"]): r["semester"].upper() for r in data}

    for guild in bot.guilds:

        unverified = discord.utils.get(guild.roles, name="Unverified")
        s1_role    = discord.utils.get(guild.roles, name="Worst-Generation")
        s3_role    = discord.utils.get(guild.roles, name="S3-recruits")

        faction_roles = [
            discord.utils.get(guild.roles, name="rock-pirates"),
            discord.utils.get(guild.roles, name="roger-pirates"),
            discord.utils.get(guild.roles, name="whitebeard-pirates"),
            discord.utils.get(guild.roles, name="redhair-pirates"),
            discord.utils.get(guild.roles, name="blackbeard-pirates"),
            discord.utils.get(guild.roles, name="straw_hat-pirates"),
            discord.utils.get(guild.roles, name="heart-pirates"),
            discord.utils.get(guild.roles, name="kid-pirates"),
        ]
        faction_roles = [r for r in faction_roles if r is not None]

        log = guild.get_channel(LOG_CHANNEL_ID)

        for member in guild.members:
            if member.bot:
                continue
            if not unverified or unverified not in member.roles:
                continue  # only process users still waiting

            semester = db_map.get(normalize_id(member.id))
            if not semester:
                continue  # not in DB yet

            await safe_remove_role(member, unverified)

            if semester == "S1":
                await safe_add_role(member, s1_role)

                existing_faction = next(
                    (r for r in member.roles if r in faction_roles), None
                )
                if not existing_faction and faction_roles:
                    chosen = get_next_faction(faction_roles)
                    await safe_add_role(member, chosen)
                    if log:
                        await log.send(f"🔄 Sync verified: {member.name} → {chosen.name}")
                        continue

            elif semester == "S3":
                await safe_add_role(member, s3_role)

            if log:
                await log.send(f"🔄 Sync verified: {member.name}")



@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    sync_users.start()



@bot.event
async def on_member_join(member):
    if member.bot:
        return

    # if member.id in processed_users:
    #     return

    guild = member.guild

    unverified = discord.utils.get(guild.roles, name="Unverified")
    s1_role    = discord.utils.get(guild.roles, name="Worst-Generation")
    s3_role    = discord.utils.get(guild.roles, name="S3-recruits")

    faction_roles = [
        discord.utils.get(guild.roles, name="rock-pirates"),
        discord.utils.get(guild.roles, name="roger-pirates"),
        discord.utils.get(guild.roles, name="whitebeard-pirates"),
        discord.utils.get(guild.roles, name="redhair-pirates"),
        discord.utils.get(guild.roles, name="blackbeard-pirates"),
        discord.utils.get(guild.roles, name="straw_hat-pirates"),
        discord.utils.get(guild.roles, name="heart-pirates"),
        discord.utils.get(guild.roles, name="kid-pirates"),
    ]
    faction_roles = [r for r in faction_roles if r is not None]

    log = guild.get_channel(LOG_CHANNEL_ID)

    
    try:
        row = get_member_from_db(member.id)
    except Exception as e:
        print(f"DB error on join for {member.name}: {e}")
        row = None

    
    if not row:
        await safe_add_role(member, unverified)

        try:
            await member.send(
f"""🏴‍☠️ Ahoy, Wanderer!

We couldn't find your details in the registration form ⚓
Please make sure you have submitted the form first.

After submitting, wait 5–10 minutes while Sentry Guard syncs the registry. You'll be assigned soon.

Still facing issues?
Contact: <@{RUFINE_ID}> / <@{SAHARSH_ID}> / <@{TULASI_ID}>"""
            )
        except:
            pass

        if log:
            await log.send(f"⚠️ Not registered: {member.name} (`{member.id}`)")
        return

    
    await safe_remove_role(member, unverified)

    semester = row["semester"].upper()

    if semester == "S1":
        await safe_add_role(member, s1_role)
        chosen = get_next_faction(faction_roles)
        await safe_add_role(member, chosen)
        faction_name = chosen.name

    elif semester == "S3":
        await safe_add_role(member, s3_role)
        faction_name = "S3-recruits"

    else:
        if log:
            await log.send(f"⚠️ Unknown semester '{semester}' for {member.name}")
        return

    processed_users.add(member.id)

    try:
        await member.send(
f"""🏴‍☠️ Welcome aboard, Crew Member!

Your AMFOSS registration has been successfully verified ⚓

You have been assigned to {faction_name} ⚔️

Head to your crew channels and begin your journey through Praveshan 2026.

For any role or access issues:
<@{RUFINE_ID}> / <@{SAHARSH_ID}> / <@{TULASI_ID}>"""
        )
    except:
        pass

    if log:
        await log.send(f"✅ Verified: {member.name} → {faction_name}")


bot.run(TOKEN)