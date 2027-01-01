# The Holy Bot

A Discord bot for CTF teams, made for [Tzadikim](https://ctftime.org/team/266864). It decodes, cracks small ciphers, finds crash offsets, lists the next CTFs and keeps the team's points.

```text
you   !magic NjY2YzYxNjc3YjcwNjU2NTZjNjU2NDdk
bot   base64: 666c61677b7065656c65647d
      hex: flag{peeled}
```

## Commands

Every command works with `!` and as a slash command.

| Encodings | |
| --- | --- |
| `magic` | Guess how text was encoded, and decode it layer by layer |
| `64enc` `64dec` `32enc` `32dec` `85enc` `85dec` | Base64, Base32 and Base85 |
| `urlenc` `urldec` | URL encoding |
| `strtohex` `hextostr` `strtobin` `bintostr` | Hex and binary |
| `num` | A number in every base |

| Crypto and pwn | |
| --- | --- |
| `hash` | MD5, SHA-1, SHA-256 and SHA-512 of text |
| `hashid` | Which kind of hash something could be |
| `caesar` | All 25 shifts, the most English one first |
| `xor` | Break hex that was XORed with a single byte |
| `jwtdec` | Read a JWT, and check whether a key signed it |
| `cyc` `cycfind` | The cyclic pattern of pwntools, and where a value is in it |

| Team | |
| --- | --- |
| `ctfs` | The next online CTFs, in everyone's own time zone |
| `team` | Our place on CTFtime, or that of another team |
| `board` | Who has the most points |
| `addplayer` `removeplayer` `addpoints` | Manage the board, for supervisors |

`commands` shows this list in Discord.

## Run your own

You need Python 3.11 or newer.

1. Make an application in the [Discord developer portal](https://discord.com/developers/applications). Under **Bot**, copy the token and turn on **Message Content Intent**.
2. Invite it with the scopes `bot` and `applications.commands`.
3. Then:

```bash
git clone https://github.com/Luppole/TzadikimBOT.git
cd TzadikimBOT
pip install -r requirements.txt
cp .env.example .env    # put the token in here
python main.py
```

| Setting | What it is |
| --- | --- |
| `DISCORD_TOKEN` | The token of your bot |
| `SUPERVISOR_ROLE_ID` | The role that may change the board |
| `CTFTIME_TEAM_ID` | The number at the end of your team's address on CTFtime |
| `PREFIX` | What to type before a command, `!` by default |
| `DATABASE` | The file for the points |

## Development

The tools in `holybot/tools.py` are plain functions that know nothing about Discord, so they are easy to test and to add to.

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
```

Thanks to [Thomy-G](https://github.com/Thomy-G) for the local times.
