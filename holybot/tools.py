"""The CTF tools. Plain functions from text to text, which know nothing about Discord.

A function raises ValueError, with a reason, when the input can't be used.
"""
import base64
import binascii
import codecs
import hashlib
import json
import re
import string
import urllib.parse
from datetime import UTC, datetime

import jwt


def _bytes_to_text(data):
    """As text when it is text, otherwise as hex so that nothing is lost."""
    try:
        text = data.decode("utf-8")
        if all(c.isprintable() or c in "\r\n\t" for c in text):
            return text
    except UnicodeDecodeError:
        pass
    return "hex: " + data.hex()


def _pad(text, size):
    text = "".join(text.split())
    return text + "=" * (-len(text) % size)


def b64_encode(text):
    return base64.b64encode(text.encode()).decode()


def b64_decode(text):
    """Takes the normal and the URL alphabet, with or without the = at the end."""
    text = _pad(text.rstrip("="), 4).replace("-", "+").replace("_", "/")
    return _bytes_to_text(_decode(lambda: base64.b64decode(text, validate=True), "Base64"))


def b32_encode(text):
    return base64.b32encode(text.encode()).decode()


def b32_decode(text):
    return _bytes_to_text(_decode(
        lambda: base64.b32decode(_pad(text.rstrip("="), 8).upper()), "Base32"))


def b85_encode(text):
    return base64.b85encode(text.encode()).decode()


def b85_decode(text):
    return _bytes_to_text(_decode(lambda: base64.b85decode(text.strip()), "Base85"))


def _decode(run, name):
    try:
        return run()
    except (binascii.Error, ValueError) as error:
        raise ValueError(f"That is not {name}.") from error


def hex_encode(text):
    return text.encode().hex()


def hex_decode(text):
    text = re.sub(r"0x|\\x|[\s:,]", "", text)
    return _bytes_to_text(_decode(lambda: bytes.fromhex(text), "hex"))


def url_encode(text):
    return urllib.parse.quote(text, safe="")


def url_decode(text):
    return urllib.parse.unquote(text)


def binary_encode(text):
    return " ".join(f"{byte:08b}" for byte in text.encode())


def binary_decode(text):
    digits = "".join(text.split())
    if not digits or set(digits) - {"0", "1"} or len(digits) % 8:
        raise ValueError("Send groups of 8 ones and zeros.")
    return _bytes_to_text(int(digits, 2).to_bytes(len(digits) // 8, "big"))


def convert_number(text):
    """A number in any base: 255, 0xff, 0b1111 and 0o377 all work."""
    text = text.strip().lower().replace("_", "")
    try:
        number = int(text, 0) if re.match(r"-?0[xbo]", text) else int(text)
    except ValueError:
        raise ValueError("Send a number such as 255, 0xff or 0b1111.") from None
    if number.bit_length() > 2048:
        raise ValueError("That number is too long.")
    return (f"decimal  {number}\nhex      {number:#x}\nbinary   {number:#b}\noctal    {number:#o}")


def from_base(text, base):
    """A number whose base you already know."""
    name = {2: "binary", 10: "decimal", 16: "hexadecimal"}[base]
    try:
        return int(text.replace(" ", ""), base)
    except ValueError:
        raise ValueError(f"That is not a {name} number.") from None


def rot(text, shift):
    def turn(c):
        for letters in (string.ascii_lowercase, string.ascii_uppercase):
            if c in letters:
                return letters[(letters.index(c) + shift) % 26]
        return c
    return "".join(map(turn, text))


ENGLISH = dict(zip(
    "etaoinshrdlcumwfgypbvkjxqz",
    (12.7, 9.1, 8.2, 7.5, 7.0, 6.7, 6.3, 6.1, 6.0, 4.3, 4.0, 2.8, 2.8, 2.4, 2.4, 2.2, 2.0, 2.0,
     1.9, 1.5, 1.0, 0.8, 0.15, 0.15, 0.1, 0.07)))


def english_score(text):
    """How much text looks like English. Higher is better."""
    if not text:
        return 0
    score = sum(ENGLISH.get(c, 0) for c in text.lower())
    score += sum(6 for c in text if c == " ")
    score -= sum(8 for c in text if not (c.isalnum() or c in " .,'\"!?-_{}():;\n"))
    return score / len(text)


def caesar(text):
    """All 25 shifts, the most English one first."""
    shifts = sorted(((n, rot(text, n)) for n in range(1, 26)),
                    key=lambda s: -english_score(s[1]))
    return "\n".join(f"{n:>2}  {shifted}" for n, shifted in shifts)


def xor_brute(text):
    """Hex that was XORed with one byte: the five most English results."""
    data = _decode(lambda: bytes.fromhex(re.sub(r"0x|[\s:]", "", text)), "hex")
    if not data:
        raise ValueError("Send some hex.")
    results = []
    for key in range(256):
        plain = bytes(b ^ key for b in data)
        if all(32 <= b < 127 or b in (9, 10, 13) for b in plain):
            results.append((english_score(plain.decode()), key, plain.decode()))
    if not results:
        raise ValueError("No single byte gives readable text.")
    best = sorted(results, reverse=True)[:5]
    return "\n".join(f"0x{key:02x}  {plain}" for _, key, plain in best)


def hashes(text):
    data = text.encode()
    names = ("md5", "sha1", "sha256", "sha512")
    return "\n".join(f"{name:<7} {hashlib.new(name, data).hexdigest()}" for name in names)


HASH_LENGTHS = {32: "MD5, NTLM or MD4", 40: "SHA-1 or RIPEMD-160", 56: "SHA-224 or SHA3-224",
                64: "SHA-256, SHA3-256 or BLAKE2s", 96: "SHA-384 or SHA3-384",
                128: "SHA-512, SHA3-512 or BLAKE2b"}
HASH_FORMATS = {r"\$2[abxy]\$\d\d\$": "bcrypt", r"\$1\$": "MD5 crypt", r"\$5\$": "SHA-256 crypt",
                r"\$6\$": "SHA-512 crypt", r"\$y\$": "yescrypt", r"\$argon2(id|i|d)\$": "Argon2",
                r"\*[0-9A-Fa-f]{40}$": "MySQL 4.1 or newer"}


def identify_hash(text):
    text = text.strip()
    for pattern, name in HASH_FORMATS.items():
        if re.match(pattern, text):
            return name
    if re.fullmatch(r"[0-9a-fA-F]+", text) and len(text) in HASH_LENGTHS:
        return HASH_LENGTHS[len(text)]
    raise ValueError("I don't recognise that hash.")


def read_jwt(token, key=None):
    """The contents of a token. With a key it also checks an HMAC signature."""
    try:
        header = jwt.get_unverified_header(token)
        payload = jwt.decode(token, options={"verify_signature": False})
    except jwt.InvalidTokenError:
        raise ValueError("That is not a JWT.") from None
    lines = ["header   " + json.dumps(header), "payload  " + json.dumps(payload, ensure_ascii=False)]
    if isinstance(payload.get("exp"), (int, float)):
        try:
            expires = datetime.fromtimestamp(payload["exp"], UTC)
            state = "expired" if expires < datetime.now(UTC) else "expires"
            lines.append(f"{state}  {expires:%Y-%m-%d %H:%M} UTC")
        except (OverflowError, ValueError, OSError):
            pass
    if key is not None:
        try:
            jwt.decode(token, key, algorithms=["HS256", "HS384", "HS512"],
                       options={"verify_exp": False, "verify_aud": False, "verify_nbf": False,
                                "verify_iat": False})
            lines.append("key      correct")
        except jwt.InvalidTokenError:
            lines.append("key      wrong")
    return "\n".join(lines)


def cyclic(length):
    """A pattern in which every four letters in a row appear only once (a De Bruijn sequence).

    The same one as `cyclic` in pwntools, so offsets agree.
    """
    if not 1 <= length <= 20000:
        raise ValueError("The length can be 1 to 20000.")
    return "".join(_take(_de_bruijn(string.ascii_lowercase, 4), length))


def cyclic_find(part):
    """Where four letters, or an address such as 0x61616162, are in the pattern."""
    part = part.strip()
    if re.fullmatch(r"0x[0-9a-fA-F]{1,16}", part):
        number = int(part, 16)
        data = number.to_bytes(8, "little").rstrip(b"\0")
        part = data.decode("latin-1")
    if len(part) < 4:
        raise ValueError("Send at least four letters, or an address such as 0x61616162.")
    at = "".join(_take(_de_bruijn(string.ascii_lowercase, 4), 20000)).find(part[:4])
    if at < 0:
        raise ValueError("That is not in the first 20000 letters of the pattern.")
    return at


def _take(source, count):
    for _, item in zip(range(count), source):
        yield item


def _de_bruijn(alphabet, n):
    size = len(alphabet)
    a = [0] * size * n

    def build(t, p):
        if t > n:
            if n % p == 0:
                for j in range(1, p + 1):
                    yield alphabet[a[j]]
        else:
            a[t] = a[t - p]
            yield from build(t + 1, p)
            for j in range(a[t - p] + 1, size):
                a[t] = j
                yield from build(t + 1, t)

    return build(1, 1)


def magic(text, depth=5):
    """Guess how text was encoded, and undo one layer after another."""
    steps, seen = [], {text}
    for _ in range(depth):
        for name, pattern, decode in GUESSES:
            if not re.fullmatch(pattern, text.strip()):
                continue
            try:
                result = decode(text.strip())
            except ValueError:
                continue
            if result not in seen and not result.startswith("hex: ") and result.strip():
                break
        else:
            break
        seen.add(result)
        steps.append(f"{name}: {result}")
        text = result
        if re.search(r"\w+\{.+\}", text):  # looks like a flag
            break
    if not steps:
        raise ValueError("I can't tell how that is encoded.")
    return "\n".join(steps)


GUESSES = [
    ("binary", r"(?:[01]{8}\s*)+", binary_decode),
    ("hex", r"(?:0x)?(?:[0-9a-fA-F]{2}[\s:]?){3,}", hex_decode),
    ("url", r".*%[0-9a-fA-F]{2}.*", url_decode),
    ("base32", r"[A-Z2-7\s]{8,}=*", b32_decode),
    ("base64", r"[A-Za-z0-9+/_\-\s]{6,}=*", b64_decode),
    ("rot13", r"(?is)[a-z]{2,}\{.+\}", lambda text: _rot13_flag(text)),
    ("base85", r"[!-~]{10,}", b85_decode),
]


def _rot13_flag(text):
    turned = codecs.encode(text, "rot13")
    if re.match(r"(?i)(flag|ctf|picoctf|htb)", turned):
        return turned
    raise ValueError("Not ROT13.")
