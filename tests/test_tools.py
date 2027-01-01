import jwt
import pytest

from holybot import tools


@pytest.mark.parametrize("name", ["b64", "b32", "b85", "hex", "url", "binary"])
@pytest.mark.parametrize("text", ["flag{a b&c=1}", "שלום", "`x`\n?"])
def test_decoding_undoes_encoding(name, text):
    encoded = getattr(tools, f"{name}_encode")(text)
    assert getattr(tools, f"{name}_decode")(encoded) == text


def test_base64_without_padding_and_with_the_url_alphabet():
    assert tools.b64_decode("aGk_") == "hi?"
    assert tools.b64_decode("aGk") == "hi"


def test_bytes_that_are_not_text_come_back_as_hex():
    assert tools.b64_decode("/w==") == "hex: ff"


@pytest.mark.parametrize(("run", "text"), [
    (tools.b64_decode, "***"), (tools.b32_decode, "189"), (tools.hex_decode, "xyz"),
    (tools.binary_decode, "0101"), (tools.convert_number, "12z"), (tools.identify_hash, "abc"),
    (tools.read_jwt, "a.b.c"), (tools.cyclic_find, "ab"), (tools.cyclic_find, "ZZZZ"),
    (tools.magic, "hi"),
])
def test_bad_input_has_a_reason(run, text):
    with pytest.raises(ValueError, match=r"\w"):
        run(text)


def test_numbers():
    assert tools.convert_number("0xFF").split() == [
        "decimal", "255", "hex", "0xff", "binary", "0b11111111", "octal", "0o377"]


def test_cyclic_matches_pwntools():
    assert tools.cyclic(20) == "aaaabaaacaaadaaaeaaa"
    pattern = tools.cyclic(5000)
    assert len({pattern[i:i + 4] for i in range(4997)}) == 4997
    assert tools.cyclic_find("aaac") == pattern.find("aaac") == 5
    # An address reads the letters backwards, because memory is little-endian.
    assert tools.cyclic_find("0x61616162") == 4
    assert tools.cyclic_find("0x6161616261616161") == 0


def test_caesar_puts_english_first():
    first = tools.caesar(tools.rot("meet me at the old bridge", 9)).splitlines()[0]
    assert first == "17  meet me at the old bridge"


def test_xor():
    secret = bytes(b ^ 0x5A for b in b"the flag is hidden here").hex()
    assert tools.xor_brute(secret).splitlines()[0] == "0x5a  the flag is hidden here"


def test_identify_hash():
    assert "MD5" in tools.identify_hash("d41d8cd98f00b204e9800998ecf8427e")
    assert tools.identify_hash("$2b$12$abcdefghijklmnopqrstuv") == "bcrypt"


def test_jwt():
    key = "k" * 64
    token = jwt.encode({"user": "sam", "exp": 1}, key, "HS256")
    assert "expired" in tools.read_jwt(token)
    assert "correct" in tools.read_jwt(token, key)
    assert "wrong" in tools.read_jwt(token, "no")


@pytest.mark.parametrize("layers", [
    ("b64",), ("hex", "b64"), ("b64", "b64", "b32"), ("binary",), ("url",)])
def test_magic_peels_every_layer(layers):
    text = "flag{peel me}"
    for name in layers:
        text = getattr(tools, f"{name}_encode")(text)
    assert tools.magic(text).splitlines()[-1].endswith(": flag{peel me}")


def test_magic_knows_rot13_flags():
    assert tools.magic("synt{uvqqra}") == "rot13: flag{hidden}"
