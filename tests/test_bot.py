from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from discord.ext import commands

from holybot import ctftime
from holybot.bot import HolyBot, answer, explain
from holybot.points import Points


class Context:
    """Just enough of a Discord message to run a command."""

    def __init__(self, bot, *roles):
        self.bot = bot
        self.author = SimpleNamespace(roles=[SimpleNamespace(id=r) for r in roles])
        self.replies = []

    async def reply(self, text=None, **extra):
        self.replies.append((text, extra))


@pytest.fixture
async def bot(tmp_path):
    made = HolyBot(Points(tmp_path / "points.db"), supervisor_role=7, team_id=1)
    await made.add_cogs()
    return made


async def test_old_and_new_commands_exist(bot):
    names = {c.name for c in bot.commands}
    assert {"64enc", "32dec", "cyc", "cycfind", "urlenc", "hextobin", "bintostr", "ctfs", "team",
            "jwtdec", "hash", "commands", "addplayer", "ping", "magic"} <= names
    assert len(bot.tree.get_commands()) <= 100


async def test_running_commands(bot):
    ctx = Context(bot)
    await bot.get_command("64enc").callback(bot.get_cog("Encodings"), ctx, text="hi")
    await bot.get_command("dectohex").callback(bot.get_cog("Encodings"), ctx, number="255")
    assert [r[0] for r in ctx.replies] == ["```\naGk=\n```", "```\nFF\n```"]


async def test_help_fits_in_an_embed(bot):
    ctx = Context(bot)
    await bot.get_command("commands").callback(bot.get_cog("Other"), ctx)
    embed = ctx.replies[0][1]["embed"]
    assert len(embed) < 6000
    assert all(len(f.value) <= 1024 for f in embed.fields)


async def test_only_supervisors_change_points(bot):
    (check,) = bot.get_command("addplayer").checks
    assert await check(Context(bot, 7))
    with pytest.raises(commands.CheckFailure):
        await check(Context(bot, 8))


async def test_long_answers_become_a_file():
    ctx = Context(None)
    await answer(ctx, "a" * 3000)
    assert ctx.replies[0][1]["file"].filename == "result.txt"


async def test_backticks_cannot_close_the_block():
    ctx = Context(None)
    await answer(ctx, "```@everyone")
    assert ctx.replies[0][0].count("```") == 2


def test_errors_are_explained():
    ctx = SimpleNamespace(prefix="!", command=SimpleNamespace(name="cyc", signature="<length>"))
    wrapped = commands.CommandInvokeError(ValueError("That is not hex."))
    assert explain(wrapped, ctx) == "That is not hex."
    assert "`!cyc <length>`" in explain(commands.BadArgument(), ctx)
    assert explain(commands.CommandNotFound(), ctx) is None


def test_points(tmp_path):
    points = Points(tmp_path / "points.db")
    assert points.add_player("Sam")
    assert not points.add_player("sam")
    points.add_player("Noa")
    assert points.add("NOA", 50) == 50
    assert points.add("nobody", 1) is None
    assert Points(tmp_path / "points.db").board() == [("Noa", 50), ("Sam", 0)]
    assert points.remove_player("sam")
    assert not points.remove_player("sam")


def test_events_are_the_next_ones_online():
    def event(title, day, onsite=False):
        return {"title": title, "ctftime_url": "", "weight": "25.00", "onsite": onsite,
                "start": f"2030-01-{day:02}T10:00:00+00:00", "finish": "2030-02-01T10:00:00+00:00"}
    events = [event("c", 9), event("past", 1), event("b", 5), event("hall", 6, True)]
    picked = ctftime.pick(events, 5, datetime(2030, 1, 2, tzinfo=UTC))
    assert [e["title"] for e in picked] == ["b", "c"]


def test_team_uses_the_newest_year_with_a_place():
    info = ctftime.summary({"name": "T", "country": "IL", "rating": {
        "2026": {}, "2024": {"country_place": 7, "rating_place": 300}, "2023": {"country_place": 6}}})
    assert (info["year"], info["world"], info["national"]) == ("2024", 300, 7)
