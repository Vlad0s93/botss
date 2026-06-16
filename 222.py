import discord
from discord.ext import commands, tasks
import sqlite3
import datetime
import random

# ----------------- НАЛАШТУВАННЯ СЕРВЕРА -----------------
TOKEN = "MTUxNTcyMzAzNzQyNzg5MjQxNQ.GVKzIa.VzB6sudJwr02zm50doJLLbG_gHZ1KVRnPvW0gA"  # Твій токен бота

# ID каналів
WELCOME_CHANNEL_ID = 1515729485868171297      # Сюди пише, коли людина заходить на сервер
REGISTRATION_CHANNEL_ID = 1515727710708568225 # Канал для реєстрації (!verify)
MAIN_CHAT_CHANNEL_ID = 1515720357234086006    # ОНОВЛЕНО: Твій канал #general (для цитат і привітань)

DB_NAME = "clan.db"

# ----------------- ТЕКСТИ ДЛЯ ТАЙМЕРІВ -----------------
MORNING_MESSAGES = [
    "☀️ **Доброго ранку, клане!** Прокидайтеся, сонце вже високо над чанками! Час перевірити свої ферми, закинути вугілля в пічки та відправитися на пошуки нових пригод. Нехай сьогодні жоден кріпер не підірве ваші плани! Вдалого дня! ⛏️",
    "🌅 **Всім доброго ранку та продуктивного дня!** Кава зварена, мечі нагострені. Бажаю сьогодні знайти повний інвентар алмазів і побудувати те, що давно відкладали. В гру! 🚀"
]

NIGHT_MESSAGES = [
    "🌙 **Надобраніч, друзі!** Сонце зайшло, на поверхні спавняться фантоми, а це означає, що пора лягати в ліжка, щоб пропустити ніч. Дякуємо всім за чудовий день. Відпочивайте, набирайтеся сил, побачимося завтра! 💤",
    "🌌 **Час спатки! Надобраніч, клане.** Закривайте свои скрині, ховайтеся в безпечні хати і лягайте в ліжечка. Нехай вам присняться мирні лами та гори незериту. Добраніч! 🛌"
]

HOURLY_QUOTES = [
    "📜 *«Ніколи не копай прямо під себе.»* — Головне правило кожного шахтаря.",
    "📜 *«Дім — це не просто місце, де стоїть твоє ліжко. Це місце, де запривачена кожна скриня.»*",
    "📜 *«Справжній друг не забере твої алмази, коли ти згориш у лаві. Він забере твої речі і поверне їх на базу.»*",
    "📜 *«Життя — як Майнкрафт: щоб отримати щось цінне, треба довго і наполегливо копати.»*",
    "📜 *«Краще один алмаз у кишені, ніж стак кругляка в руці.»*",
    "📜 *«Блок за блоком будується велич.»*"
]

# ----------------- ІНІЦІАЛІЗАЦІЯ БОТА -----------------
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

morning_sent = False
night_sent = False

# ----------------- БАЗА ДАНИХ -----------------
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            discord_id INTEGER PRIMARY KEY,
            minecraft_nickname TEXT,
            registration_date TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS missions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            creator_id INTEGER,
            creator_name TEXT,
            description TEXT,
            max_slots INTEGER,
            status TEXT DEFAULT 'ACTIVE'
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mission_members (
            mission_id INTEGER,
            user_id INTEGER,
            user_name TEXT,
            PRIMARY KEY (mission_id, user_id),
            FOREIGN KEY (mission_id) REFERENCES missions(id) ON DELETE CASCADE
        )
    """)
    
    conn.commit()
    conn.close()

# ----------------- ФОНОВЕ ЗАВДАННЯ (ТАЙМЕРИ) -----------------
@tasks.loop(minutes=1)
async def scheduled_messages():
    global morning_sent, night_sent
    
    channel = bot.get_channel(MAIN_CHAT_CHANNEL_ID)
    if not channel:
        return

    now = datetime.datetime.now()
    current_hour = now.hour
    current_minute = now.minute

    # 1. Ранок о 08:00
    if current_hour == 8 and current_minute == 0:
        if not morning_sent:
            msg = random.choice(MORNING_MESSAGES)
            await channel.send(msg)
            morning_sent = True
    else:
        morning_sent = False

    # 2. Ніч о 22:00
    if current_hour == 22 and current_minute == 0:
        if not night_sent:
            msg = random.choice(NIGHT_MESSAGES)
            await channel.send(msg)
            night_sent = True
    else:
        night_sent = False

    # 3. Щодінні цитати на початку кожної години (крім 8:00 та 22:00)
    if current_minute == 0 and current_hour != 8 and current_hour != 22:
        quote = random.choice(HOURLY_QUOTES)
        await channel.send(quote)

# ----------------- ПОДІЇ БОТА -----------------
@bot.event
async def on_ready():
    init_db()
    if not scheduled_messages.is_running():
        scheduled_messages.start()
    print(f"[{bot.user.name}] успішно запущений та патрулює чат!")

@bot.event
async def on_member_join(member):
    channel = bot.get_channel(WELCOME_CHANNEL_ID)
    if channel:
        embed = discord.Embed(
            title="👋 Новий гравець!",
            description=f"Ласкаво просимо на сервер, {member.mention}!\n\nЩоб отримати доступ до ігрових каналів, перейдіть у канал <#{REGISTRATION_CHANNEL_ID}> та пройдіть верифікацію за допомогою команди:\n`!verify ТвійНікВГрі`",
            color=discord.Color.blue()
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        await channel.send(embed=embed)

# ----------------- КОМАНДИ РЕЄСТРАЦІЇ -----------------
@bot.command()
async def verify(ctx, mc_nick: str = None):
    if ctx.channel.id != REGISTRATION_CHANNEL_ID:
        await ctx.message.delete()
        return

    if not mc_nick:
        await ctx.send(f"{ctx.author.mention}, вкажи свій нікнейм! Приклад: `!verify Mine_Pro`")
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT minecraft_nickname FROM users WHERE discord_id = ?", (ctx.author.id,))
    user = cursor.fetchone()

    if user:
        await ctx.send(f"❌ {ctx.author.mention}, ви вже зареєстровані під ніком **{user[0]}**!")
        conn.close()
        return

    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("INSERT INTO users VALUES (?, ?, ?)", (ctx.author.id, mc_nick, now))
    conn.commit()
    conn.close()

    role = discord.utils.get(ctx.guild.roles, name="Verified")
    if role:
        await ctx.author.add_roles(role)
        await ctx.send(f"✅ Успіх! {ctx.author.mention}, ви верифіковані як **{mc_nick}**. Роль **Verified** видано!")
    else:
        await ctx.send(f"✅ Дані збережено! Але роль з назвою `Verified` не знайдена на сервері. Зверніться до адміна.")

# ----------------- КОМАНДИ ДОВІДНИКА МІСІЙ -----------------
@bot.command()
async def mission_create(ctx, description: str = None, max_slots: int = None):
    if not description or not max_slots or max_slots <= 0:
        await ctx.send("⚠️ Використовуй: `!mission_create \"Опис місії в лапках\" [Кількість напарників]`\nПриклад: `!mission_create \"Треба допомогти з залізом\" 2`")
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO missions (creator_id, creator_name, description, max_slots) VALUES (?, ?, ?, ?)",
                   (ctx.author.id, ctx.author.display_name, description, max_slots))
    mission_id = cursor.lastrowid
    conn.commit()
    conn.close()

    await ctx.send(f"✅ **Місію #{mission_id} успішно додано!** Напарники можуть приєднатися командою `!join {mission_id}`")

@bot.command()
async def missions(ctx):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id, creator_name, description, max_slots FROM missions WHERE status = 'ACTIVE'")
    active_missions = cursor.fetchall()

    if not active_missions:
        await ctx.send("📭 Зараз немає жодної активної місії. Створи свою через `!mission_create`!")
        conn.close()
        return

    embed = discord.Embed(title="📜 Довідник активних місій сервера", color=discord.Color.green())

    for m_id, creator, desc, max_slots in active_missions:
        cursor.execute("SELECT user_name FROM mission_members WHERE mission_id = ?", (m_id,))
        members = [row[0] for row in cursor.fetchall()]
        
        slots_left = max_slots - len(members)
        team_str = ", ".join(members) if members else "Поки нікого немає"

        # ВИПРАВЛЕНО: Змінено помилкове операторне порівняння (==) на присвоєння (=)
        embed.add_field(
            name=f"📌 Місія #{m_id} від {creator}",
            value=f"**Що треба зробити:** {desc}\n**Команда:** {team_str}\n**Вільних місць:** {slots_left} з {max_slots}\n`!join {m_id}` — приєднатися",
            inline=False
        )

    conn.close()
    await ctx.send(embed=embed)

@bot.command()
async def join(ctx, mission_id: int = None):
    if not mission_id:
        await ctx.send("⚠️ Вкажи номер місії! Приклад: `!join 1`")
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT creator_id, max_slots, status FROM missions WHERE id = ?", (mission_id,))
    mission = cursor.fetchone()

    if not mission:
        await ctx.send("❌ Місії з таким номером не існує.")
        conn.close()
        return

    creator_id, max_slots, status = mission

    if status != 'ACTIVE':
        await ctx.send("🛑 Ця місія вже завершена або неактивна.")
        conn.close()
        return

    if creator_id == ctx.author.id:
        await ctx.send("🤠 Ви є автором цієї місії, ви вже автоматично лідер команди!")
        conn.close()
        return

    cursor.execute("SELECT COUNT(*) FROM mission_members WHERE mission_id = ?", (mission_id,))
    current_members_count = cursor.fetchone()[0]

    if current_members_count >= max_slots:
        await ctx.send("🚫 На жаль, у цій місії вже немає вільних місць!")
        conn.close()
        return

    try:
        cursor.execute("INSERT INTO mission_members VALUES (?, ?, ?)", (mission_id, ctx.author.id, ctx.author.display_name))
        conn.commit()
        await ctx.send(f"🎉 {ctx.author.mention} успішно записався в команду місії #{mission_id}!")
    except sqlite3.IntegrityError:
        await ctx.send("⚠️ Ви вже приєдналися до цієї місії раніше.")
    
    conn.close()

@bot.command()
async def leave(ctx, mission_id: int = None):
    if not mission_id:
        await ctx.send("⚠️ Вкажи номер місії! Приклад: `!leave 1`")
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT user_id FROM mission_members WHERE mission_id = ? AND user_id = ?", (mission_id, ctx.author.id))
    member = cursor.fetchone()

    if not member:
        await ctx.send("❌ Вас немає в списку учасників цієї місії.")
        conn.close()
        return

    cursor.execute("DELETE FROM mission_members WHERE mission_id = ? AND user_id = ?", (mission_id, ctx.author.id))
    conn.commit()
    conn.close()

    await ctx.send(f"🏃 {ctx.author.mention} залишив команду місії #{mission_id}.")

@bot.command()
async def mission_done(ctx, mission_id: int = None):
    if not mission_id:
        await ctx.send("⚠️ Вкажи номер місії, яку хочеш закрити! Приклад: `!mission_done 1`")
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT creator_id FROM missions WHERE id = ?", (mission_id,))
    mission = cursor.fetchone()

    if not mission:
        await ctx.send("❌ Завдання з таким ID не знайдено.")
        conn.close()
        return

    if mission[0] != ctx.author.id:
        await ctx.send("🔒 Тільки автор місії може позначити її як виконану!")
        conn.close()
        return

    cursor.execute("UPDATE missions SET status = 'DONE' WHERE id = ?", (mission_id,))
    conn.commit()
    conn.close()

    await ctx.send(f"🏁 **Місія #{mission_id} офіційно виконана!** Дякуємо команді за роботу! Гідна праця! 🎉")

# ----------------- ЗАПУСК БОТА -----------------
bot.run(TOKEN)