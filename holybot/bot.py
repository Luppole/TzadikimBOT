"""The Discord side: commands, permissions and messages."""
import io
import logging

import discord
from discord import app_commands
from discord.ext import commands

from . import ctftime, tools

log = logging.getLogger("holybot")
COLOR = 0xD4A017
LONGEST = 1900


async def answer(ctx, text, title=None):
    """Put text in a code block, or in a file when it is too long for a message."""
    text = str(text)
    head = f"**{title}**\n" if title else ""
    if len(text) > LONGEST:
        file = discord.File(io.BytesIO(text.encode()), "result.txt")
        await ctx.reply(f"{head}The result is long, so here it is as a file.", file=file)
        return
    # A zero-width space keeps ``` in the text from closing the block.
    await ctx.reply(f"{head}```\n{text.replace('```', '`\u200b``')}\n```")


class Encodings(commands.Cog, name="Encodings"):
    """Encode, decode and convert"""

    @commands.hybrid_command(name="magic")
    async def magic(self, ctx, *, text: str):
        """Guess how text was encoded, and decode it layer by layer"""
        await answer(ctx, tools.magic(text))

    @commands.hybrid_command(name="64enc")
    async def b64enc(self, ctx, *, text: str):
        """Text to Base64"""
        await answer(ctx, tools.b64_encode(text))

    @commands.hybrid_command(name="64dec")
    async def b64dec(self, ctx, *, text: str):
        """Base64 to text"""
        await answer(ctx, tools.b64_decode(text))

    @commands.hybrid_command(name="32enc")
    async def b32enc(self, ctx, *, text: str):
        """Text to Base32"""
        await answer(ctx, tools.b32_encode(text))

    @commands.hybrid_command(name="32dec")
    async def b32dec(self, ctx, *, text: str):
        """Base32 to text"""
        await answer(ctx, tools.b32_decode(text))

    @commands.hybrid_command(name="85enc")
    async def b85enc(self, ctx, *, text: str):
        """Text to Base85"""
        await answer(ctx, tools.b85_encode(text))

    @commands.hybrid_command(name="85dec")
    async def b85dec(self, ctx, *, text: str):
        """Base85 to text"""
        await answer(ctx, tools.b85_decode(text))

    @commands.hybrid_command(name="urlenc")
    async def urlenc(self, ctx, *, text: str):
        """Text to URL encoding"""
        await answer(ctx, tools.url_encode(text))

    @commands.hybrid_command(name="urldec")
    async def urldec(self, ctx, *, text: str):
        """URL encoding to text"""
        await answer(ctx, tools.url_decode(text))

    @commands.hybrid_command(name="strtohex")
    async def strtohex(self, ctx, *, text: str):
        """Text to hex"""
        await answer(ctx, tools.hex_encode(text))

    @commands.hybrid_command(name="hextostr")
    async def hextostr(self, ctx, *, text: str):
        """Hex to text"""
        await answer(ctx, tools.hex_decode(text))

    @commands.hybrid_command(name="strtobin")
    async def strtobin(self, ctx, *, text: str):
        """Text to binary"""
        await answer(ctx, tools.binary_encode(text))

    @commands.hybrid_command(name="bintostr")
    async def bintostr(self, ctx, *, text: str):
        """Binary to text"""
        await answer(ctx, tools.binary_decode(text))

    @commands.hybrid_command(name="num")
    async def num(self, ctx, *, number: str):
        """A number in every base. Send 255, 0xff or 0b11111111"""
        await answer(ctx, tools.convert_number(number))

    @commands.command(name="hextobin", hidden=True)
    async def hextobin(self, ctx, *, number: str):
        """Hex number to binary"""
        await answer(ctx, f"{tools.from_base(number, 16):b}")

    @commands.command(name="bintohex", hidden=True)
    async def bintohex(self, ctx, *, number: str):
        """Binary number to hex"""
        await answer(ctx, f"{tools.from_base(number, 2):x}")

    @commands.command(name="hextodec", hidden=True)
    async def hextodec(self, ctx, *, number: str):
        """Hex number to decimal"""
        await answer(ctx, tools.from_base(number, 16))

    @commands.command(name="dectohex", hidden=True)
    async def dectohex(self, ctx, *, number: str):
        """Decimal number to hex"""
        await answer(ctx, f"{tools.from_base(number, 10):X}")


class Crypto(commands.Cog, name="Crypto"):
    """Hashes, tokens and old ciphers"""

    @commands.hybrid_command(name="hash")
    async def hash(self, ctx, *, text: str):
        """MD5, SHA-1, SHA-256 and SHA-512 of text"""
        await answer(ctx, tools.hashes(text))

    @commands.hybrid_command(name="hashid")
    async def hashid(self, ctx, *, value: str):
        """Which kind of hash this could be"""
        await answer(ctx, tools.identify_hash(value))

    @commands.hybrid_command(name="caesar")
    async def caesar(self, ctx, *, text: str):
        """All 25 shifts, the most English one first"""
        await answer(ctx, tools.caesar(text))

    @commands.hybrid_command(name="xor")
    async def xor(self, ctx, *, hex: str):
        """Break hex that was XORed with a single byte"""
        await answer(ctx, tools.xor_brute(hex))

    @commands.hybrid_command(name="jwtdec")
    async def jwtdec(self, ctx, token: str, key: str | None = None):
        """Read a JWT, and check whether a key signed it"""
        await answer(ctx, tools.read_jwt(token, key))


class Pwn(commands.Cog, name="Pwn"):
    """Find the offset of a crash"""

    @commands.hybrid_command(name="cyc")
    async def cyc(self, ctx, length: int):
        """A cyclic pattern, the same as in pwntools"""
        await answer(ctx, tools.cyclic(length))

    @commands.hybrid_command(name="cycfind")
    async def cycfind(self, ctx, value: str):
        """Where four letters or an address such as 0x61616162 are in the pattern"""
        await answer(ctx, tools.cyclic_find(value))


class Ctftime(commands.Cog, name="CTFtime"):
    """Events and results"""

    def __init__(self, team_id):
        self.team_id = team_id

    @commands.hybrid_command(name="ctfs")
    async def ctfs(self, ctx, count: commands.Range[int, 1, 10] = 5):
        """The next online CTFs"""
        await ctx.defer()
        embed = discord.Embed(title="Next CTFs", color=COLOR)
        for event in await ctftime.upcoming(count):
            hours = (event["finish"] - event["start"]).total_seconds() / 3600
            start = discord.utils.format_dt(event["start"], "f")
            soon = discord.utils.format_dt(event["start"], "R")
            embed.add_field(name=event["title"][:256], inline=False, value=(
                f"{start}, {soon}\n{event['format']}, {hours:g} hours, weight "
                f"{event['weight']:g}. [CTFtime]({event['url']})"))
        if not embed.fields:
            embed.description = "There are none in the next 60 days."
        await ctx.reply(embed=embed)

    @commands.hybrid_command(name="team")
    async def team(self, ctx, team_id: int | None = None):
        """Our place on CTFtime, or that of another team"""
        await ctx.defer()
        info = await ctftime.team(team_id or self.team_id)
        embed = discord.Embed(title=info["name"], color=COLOR, url=(
            f"https://ctftime.org/team/{team_id or self.team_id}"))
        if info["logo"]:
            embed.set_thumbnail(url=info["logo"])
        if info["year"]:
            embed.description = f"Results of {info['year']}"
            for name, value in (("World", info["world"]), (info["country"], info["national"])):
                if value:
                    embed.add_field(name=name or "Country", value=f"#{value}")
            if info["points"]:
                embed.add_field(name="Points", value=f"{info['points']:.1f}")
        else:
            embed.description = "No results yet."
        await ctx.reply(embed=embed)


def supervisor():
    async def check(ctx):
        role = ctx.bot.supervisor_role
        if any(r.id == role for r in getattr(ctx.author, "roles", ())):
            return True
        raise commands.CheckFailure("Only supervisors can do that.")
    return commands.check(check)


class Team(commands.Cog, name="Team"):
    """Points for solving challenges"""

    def __init__(self, points):
        self.points = points

    @commands.hybrid_command(name="board")
    async def board(self, ctx):
        """Who has the most points"""
        rows = self.points.board()
        if not rows:
            await ctx.reply("There are no players yet. A supervisor can add them with addplayer.")
            return
        width = max(len(name) for name, _ in rows)
        await answer(ctx, "\n".join(f"{i:>2}  {name:<{width}}  {points}"
                                    for i, (name, points) in enumerate(rows, 1)), "Points")

    @commands.hybrid_command(name="addplayer")
    @supervisor()
    async def addplayer(self, ctx, *, name: commands.Range[str, 1, 32]):
        """Add someone to the board (supervisors)"""
        added = self.points.add_player(name)
        await ctx.reply(f"Added **{clean(name)}**." if added
                        else f"**{clean(name)}** is already there.")

    @commands.hybrid_command(name="removeplayer")
    @supervisor()
    async def removeplayer(self, ctx, *, name: str):
        """Take someone off the board (supervisors)"""
        removed = self.points.remove_player(name)
        await ctx.reply(f"Removed **{clean(name)}**." if removed else no_player(name))

    @commands.hybrid_command(name="addpoints")
    @supervisor()
    async def addpoints(self, ctx, points: commands.Range[int, -100000, 100000], *, name: str):
        """Give someone points, or take some with a minus (supervisors)"""
        total = self.points.add(name, points)
        await ctx.reply(no_player(name) if total is None
                        else f"**{clean(name)}** now has {total} points.")


def clean(name):
    return discord.utils.escape_markdown(name)


def no_player(name):
    return f"There is no player called **{clean(name)}**."


class Help(commands.Cog, name="Other"):
    """About the bot"""

    @commands.hybrid_command(name="commands")
    async def show_commands(self, ctx):
        """Everything the bot can do"""
        embed = discord.Embed(title="The Holy Bot", color=COLOR, description=(
            f"Type `{ctx.bot.command_prefix}` or `/` before a command."))
        for name, cog in ctx.bot.cogs.items():
            lines = [f"`{c.name}` {c.short_doc}" for c in cog.get_commands() if not c.hidden]
            # A field holds 1024 characters at most.
            while lines:
                part = []
                while lines and len("\n".join([*part, lines[0]])) <= 1024:
                    part.append(lines.pop(0))
                embed.add_field(name=name, value="\n".join(part), inline=False)
                name = "\u200b"
        await ctx.reply(embed=embed)

    @commands.hybrid_command(name="ping")
    async def ping(self, ctx):
        """Check that the bot is awake"""
        await ctx.reply(f"Pong! {ctx.bot.latency * 1000:.0f} ms")


class HolyBot(commands.Bot):
    def __init__(self, points, supervisor_role, team_id, prefix="!"):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(prefix, intents=intents, help_command=None,
                         allowed_mentions=discord.AllowedMentions.none())
        self.supervisor_role = supervisor_role
        self.cogs_to_add = [Encodings(), Crypto(), Pwn(), Ctftime(team_id), Team(points), Help()]

    async def setup_hook(self):
        await self.add_cogs()
        await self.tree.sync()

    async def add_cogs(self):
        for cog in self.cogs_to_add:
            await self.add_cog(cog)

    async def on_ready(self):
        log.info("Signed in as %s", self.user)

    async def on_command_error(self, ctx, error):
        reason = explain(error, ctx)
        if reason:
            await ctx.reply(reason, ephemeral=True)


def explain(error, ctx):
    """What to tell the person, or None to stay quiet."""
    while isinstance(error, (commands.CommandInvokeError, commands.HybridCommandError,
                             app_commands.CommandInvokeError)):
        error = error.original
    if isinstance(error, commands.CommandNotFound):
        return None
    if isinstance(error, (ValueError, ctftime.CtftimeError, commands.CheckFailure)):
        return str(error)
    if isinstance(error, commands.UserInputError):
        return f"Use it like this: `{ctx.prefix}{ctx.command.name} {ctx.command.signature}`"
    log.error("The command %s failed", ctx.command, exc_info=error)
    return "Something went wrong on my side."
