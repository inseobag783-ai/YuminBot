
import os
import sqlite3
import random
import discord
import json
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.message_content = True

class YuminBot(commands.Bot):
    async def setup_hook(self):
        await self.tree.sync()

bot = YuminBot(
    command_prefix="!",
    intents=intents,
    help_command=None
)
async def setup_hook():
    await bot.tree.sync()

bot.setup_hook = setup_hook
# 코인 데이터베이스
db = sqlite3.connect("yuminbot.db")
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    coins INTEGER DEFAULT 0
)
""")
db.commit()
cursor.execute("""
CREATE TABLE IF NOT EXISTS fish_inventory (
    user_id INTEGER,
    fish_name TEXT,
    count INTEGER DEFAULT 0,
    PRIMARY KEY (user_id, fish_name)
)
""")
db.commit()
def get_coins(user_id):
    cursor.execute(
        "SELECT coins FROM users WHERE user_id = ?",
        (user_id,)
    )
    result = cursor.fetchone()

    if result is None:
        cursor.execute(
            "INSERT INTO users (user_id, coins) VALUES (?, 0)",
            (user_id,)
        )
        db.commit()
        return 0

    return result[0]

def add_coins(user_id, amount):
    get_coins(user_id)
    cursor.execute(
        "UPDATE users SET coins = coins + ? WHERE user_id = ?",
        (amount, user_id)
    )
    db.commit()

@bot.event
async def on_ready():
    print(f"🍓 {bot.user} 온라인!")
    print("유민봇 코인 시스템 준비 완료!")

# 도움말
@bot.tree.command(name="도움말", description="유민봇 명령어를 확인해요")
async def help_command(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🍓 유민봇 명령어",
        description="유민봇과 함께 즐겨봐!",
        color=0xF4A7C5
    )
    embed.add_field(
        name="🪙 코인",
        value="`/잔액` - 내 코인 확인\n`/출석` - 출석 보상\n`/랭킹` - 코인 순위",
        inline=False
    )
    embed.add_field(
        name="🎮 게임",
        value="`!가위바위보` - 가위바위보 게임\n`!초성퀴즈` - 초성 퀴즈",
        inline=False
    )
    await interaction.response.send_message(embed=embed)

# 잔액
@bot.tree.command(name="잔액", description="내가 보유한 코인을 확인해요")
async def balance(interaction: discord.Interaction):
    coins = get_coins(interaction.user.id)

    await interaction.response.send_message(
        f"🪙 {interaction.user.mention}님의 잔액은 **{coins:,}코인**이야!"
    )
# 출석
@bot.tree.command(name="출석", description="출석하고 100코인을 받아요")
async def attendance(interaction: discord.Interaction):
    reward = 100
    add_coins(interaction.user.id, reward)

    coins = get_coins(interaction.user.id)
    await interaction.response.send_message(
        f"🎁 출석 보상 **{reward}코인** 지급!\n"
        f"현재 잔액: **{coins:,}코인**"
    )


# 가위바위보 버튼
class RPSView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=60)

    async def play(self, interaction, player_choice):
        choices = ["가위", "바위", "보"]
        bot_choice = random.choice(choices)

        if player_choice == bot_choice:
            result = "🤝 비겼어!"
            reward = 0

        elif (
            (player_choice == "가위" and bot_choice == "보")
            or (player_choice == "바위" and bot_choice == "가위")
            or (player_choice == "보" and bot_choice == "바위")
        ):
            result = "🎉 네가 이겼어! 50코인 획득!"
            reward = 50
            add_coins(interaction.user.id, reward)

        else:
            result = "🥲 유민봇이 이겼어!"
            reward = 0

        coins = get_coins(interaction.user.id)

        embed = discord.Embed(
            title="🍓 유민봇 가위바위보",
            description=(
                f"네 선택: **{player_choice}**\n"
                f"유민봇 선택: **{bot_choice}**\n\n"
                f"{result}\n"
                f"🪙 현재 코인: **{coins:,}개**"
            ),
            color=0xF4A7C5
        )

        await interaction.response.edit_message(
            embed=embed,
            view=None
        )

    @discord.ui.button(label="가위", emoji="✌️", style=discord.ButtonStyle.primary)
    async def scissors(self, interaction, button):
        await self.play(interaction, "가위")

    @discord.ui.button(label="바위", emoji="✊", style=discord.ButtonStyle.primary)
    async def rock(self, interaction, button):
        await self.play(interaction, "바위")

    @discord.ui.button(label="보", emoji="✋", style=discord.ButtonStyle.primary)
    async def paper(self, interaction, button):
        await self.play(interaction, "보")


@bot.tree.command(name="가위바위보", description="버튼을 눌러 가위바위보를 해요")
async def rps(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🍓 유민봇 가위바위보",
        description="버튼을 눌러서 패를 선택해 봐!",
        color=0xF4A7C5
    )

    await interaction.response.send_message(
        embed=embed,
        view=RPSView()
    )


# 랭킹
@bot.tree.command(name="랭킹", description="코인 보유량 TOP 10을 확인해요")
async def ranking(interaction: discord.Interaction):
    cursor.execute(
        "SELECT user_id, coins FROM users ORDER BY coins DESC LIMIT 10"
    )
    results = cursor.fetchall()

    if not results:
        await interaction.response.send_message("아직 랭킹 데이터가 없어!")
        return

    lines = []
    for index, (user_id, coins) in enumerate(results, start=1):
        lines.append(f"**{index}위** <@{user_id}> — 🪙 {coins:,}")

    embed = discord.Embed(
        title="🏆 유민봇 코인 랭킹",
        description="\n".join(lines),
        color=0xF4A7C5
    )

    await interaction.response.send_message(embed=embed)
# 인벤토리
@bot.tree.command(name="인벤토리", description="내가 잡은 물고기를 확인해요")
async def inventory(interaction: discord.Interaction):
    cursor.execute(
        "SELECT fish_name, count FROM fish_inventory WHERE user_id = ?",
        (interaction.user.id,)
    )
    fishes = cursor.fetchall()

    if not fishes:
        await interaction.response.send_message("🎣 아직 잡은 물고기가 없어!")
        return

    description = ""
    for fish_name, count in fishes:
        description += f"{fish_name} × **{count}마리**\n"

    embed = discord.Embed(
        title=f"🎒 {interaction.user.display_name}님의 물고기 인벤토리",
        description=description,
        color=0xF4A7C5
    )
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="도감", description="물고기 도감을 확인해요")
async def fish_book(interaction: discord.Interaction):
    description = ""

    for fish_name, min_coin, max_coin, weight in fish_list:
        cursor.execute(
            "SELECT count FROM fish_inventory WHERE user_id = ? AND fish_name = ?",
            (interaction.user.id, fish_name)
        )
        result = cursor.fetchone()
        count = result[0] if result else 0

        status = "✅" if count > 0 else "🔒"
        description += f"{status} {fish_name} × **{count}마리**\n"

    embed = discord.Embed(
        title="📖 유민봇 물고기 도감",
        description=description,
        color=0xF4A7C5
    )
    await interaction.response.send_message(embed=embed)
# 🍓 실시간 초성 퀴즈
quiz_questions = [
    ("ㄱㅅ", "간단하게 먹는 음식", "간식"),
    ("ㅂㄴㄴ", "노란색 과일", "바나나"),
    ("ㅅㄱ", "빨갛거나 초록색인 과일", "사과"),
    ("ㅊㅋㄹ", "달콤한 간식", "초콜릿"),
    ("ㅎㄱ", "학생들이 공부하는 곳", "학교"),
    ("ㅅㅂ", "여름에 먹기 좋은 과일", "수박"),
    ("ㅍㄷ", "작고 동그란 과일", "포도"),
    ("ㅋㅍ", "카페에서 자주 마시는 음료", "커피"),
    ("ㄱㅈ", "바삭바삭한 간식", "과자"),
    ("ㄱㅇ", "야옹 하고 우는 동물", "고양이")
]

active_quiz_channels = set()


class DifficultyButton(discord.ui.Button):
    def __init__(self, difficulty):
        super().__init__(
            label=difficulty,
            style=discord.ButtonStyle.primary
        )
        self.difficulty = difficulty

    async def callback(self, interaction: discord.Interaction):
        view = self.view

        if interaction.user.id != view.ctx.user.id:
            await interaction.response.send_message(
                "명령어를 입력한 사람만 난이도를 선택할 수 있어!",
                ephemeral=True
            )
            return

        if view.started:
            return

        view.started = True
        view.stop()

        await interaction.response.edit_message(
            content=f"🍓 **{self.difficulty} 난이도 선택 완료!**",
            embed=None,
            view=None
        )

        await run_quiz(view.ctx, self.difficulty)
class DifficultyView(discord.ui.View):
    def __init__(self, interaction):
        super().__init__(timeout=30)
        self.ctx = interaction
        self.started = False

        for difficulty in ["쉬움", "보통", "어려움"]:
            self.add_item(DifficultyButton(difficulty))

    async def on_timeout(self):
        if not self.started:
            active_quiz_channels.discard(self.ctx.channel.id)


async def run_quiz(interaction, difficulty):
    try:
        questions = [
            q for q in quiz_questions
            if q["difficulty"] == difficulty
        ]

        if not questions:
            await interaction.followup.send("해당 난이도의 문제가 없어!")
            return

        question = random.choice(questions)

        embed = discord.Embed(
            title="🍓 유민봇 초성 퀴즈",
            description=(
                f"🔤 초성: **{question['consonants']}**\n"
                f"💡 힌트: {question['hint']}\n"
                f"📚 분야: {question['category']}\n\n"
                "가장 먼저 정답을 맞혀 봐!\n"
                "⏰ 제한 시간: 30초\n"
                "🏆 정답 보상: 100코인"
            ),
            color=0xF4A7C5
        )

        await interaction.followup.send(embed=embed)

        def check(message):
            return (
                message.channel.id == interaction.channel.id
                and not message.author.bot
                and not message.content.startswith("!")
            )

        try:
            while True:
                message = await bot.wait_for(
                    "message",
                    check=check,
                    timeout=30
                )

                answer = message.content.strip().replace(" ", "")

                if answer == question["answer"]:
                    add_coins(message.author.id, 100)

                    await interaction.followup.send(
                        f"🎉 {message.author.mention} 정답!\n"
                        f"정답은 **{question['answer']}**!\n"
                        "🪙 100코인을 획득했어!"
                    )
                    break

        except TimeoutError:
            await interaction.followup.send(
                f"⏰ 시간이 끝났어!\n"
                f"정답은 **{question['answer']}**였어!"
            )

    finally:
        active_quiz_channels.discard(interaction.channel.id)
quiz_file = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "quiz_questions.json"
)

with open(quiz_file, "r", encoding="utf-8") as f:
    quiz_questions = json.load(f)

active_quiz_channels = set()

@bot.tree.command(name="초성퀴즈", description="난이도를 선택하고 초성 퀴즈를 시작해요")
async def consonant_quiz(interaction: discord.Interaction):
    channel = interaction.channel

    if channel.id in active_quiz_channels:
        await interaction.response.send_message(
            "🍓 이미 이 채널에서 퀴즈가 진행 중이야!",
            ephemeral=True
        )
        return

    active_quiz_channels.add(channel.id)

    view = DifficultyView(interaction)

    await interaction.response.send_message(
        "🍓 **초성 퀴즈 난이도를 선택해 줘!**",
        view=view
    )
quiz_file = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "quiz_questions.json"
)

with open(quiz_file, "r", encoding="utf-8") as f:
    quiz_questions = json.load(f)

active_quiz_channels = set()
if not TOKEN:
    raise RuntimeError(".env에 DISCORD_TOKEN을 입력해 줘.")

# 낚시 데이터
fish_list = [
    ("🐟 작은 물고기", 10, 30, 50),
    ("🐠 예쁜 열대어", 50, 100, 30),
    ("🦀 귀여운 게", 20, 40, 15),
    ("🐡 복어", 80, 120, 4),
    ("🦈 전설의 상어", 200, 200, 1)
]

# 낚시
@bot.tree.command(name="낚시", description="물고기를 낚고 코인을 받아요")
async def fishing(interaction: discord.Interaction):
    fish = random.choices(
        fish_list,
        weights=[item[3] for item in fish_list],
        k=1
    )[0]

    name, min_coin, max_coin, weight = fish
    reward = random.randint(min_coin, max_coin)

    add_coins(interaction.user.id, reward)

    cursor.execute("""
        INSERT INTO fish_inventory (user_id, fish_name, count)
        VALUES (?, ?, 1)
        ON CONFLICT(user_id, fish_name)
        DO UPDATE SET count = count + 1
    """, (interaction.user.id, name))

    db.commit()

    embed = discord.Embed(
        title="🎣 유민봇 낚시터",
        description=(
            f"물고기를 낚았어!\n\n"
            f"{name}\n"
            f"🪙 획득 코인: **{reward:,}개**\n\n"
            f"현재 잔액: **{get_coins(interaction.user.id):,}개**"
        ),
        color=0xF4A7C5
    )

    await interaction.response.send_message(embed=embed)

bot.run(TOKEN)
