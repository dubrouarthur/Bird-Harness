"""Independent, synthetic contrast cases. Only the harness sees the held-out rows."""


def cases():
    return [
        {
            "name": "voucher_format",
            "base": {
                "solution.py": '''from voucher_input import normalize
from voucher_rule import accepted


def solve(value):
    """Accept SPRING- and three ASCII digits, ignoring case and outer spaces."""
    return isinstance(value, str) and accepted(normalize(value))
''',
                "voucher_input.py": '''def normalize(text):
    return text
''',
                "voucher_rule.py": '''def accepted(code):
    prefix, sep, digits = code.partition("-")
    return prefix == "SPRING" and sep == "-" and len(digits) == 3 and digits.isascii() and digits.isdigit()
''',
            },
            "changes": {
                "a": {
                    "voucher_rule.py": '''def accepted(code):
    return code.strip().upper().startswith("SPRING-")
''',
                },
                "b": {
                    "voucher_input.py": '''def normalize(text):
    return text.strip().upper()
''',
                },
            },
            "probes": [
                ("v1", " spring-021 ", True),
                ("v2", "Spring-883", True),
                ("v3", "WINTER-021", False),
                ("v4", "SPRING-101", True),
            ],
            "oracle": [
                ("v5", "SPRING-12", False),
                ("v6", "spring-1X3", False),
                ("v7", "SPRING-4444", False),
                ("v8", " SPring-000 ", True),
                ("v9", "SPRING-１２３", False),
                ("v10", None, False),
            ],
        },
        {
            "name": "night_shift",
            "base": {
                "solution.py": '''from shift_clock import minutes
from shift_interval import elapsed
from shift_bounds import valid


def solve(value):
    """Minutes from HH:MM to HH:MM, wrapping once at midnight. Invalid input gives None."""
    if not isinstance(value, str):
        return None
    start, sep, end = value.partition(">")
    if not sep or not valid(start) or not valid(end):
        return None
    return elapsed(minutes(start), minutes(end))
''',
                "shift_clock.py": '''def minutes(time):
    return int(time[:2]) * 100 + int(time[3:])
''',
                "shift_interval.py": '''def elapsed(start, end):
    return end - start
''',
                "shift_bounds.py": '''def valid(text):
    return (len(text) == 5 and text[2] == ":" and text.isascii()
            and text[:2].isdigit() and text[3:].isdigit())
''',
            },
            "changes": {
                "a": {
                    "shift_clock.py": '''def minutes(time):
    return int(time[:2]) * 60 + int(time[3:])
''',
                },
                "b": {
                    "shift_bounds.py": '''def valid(text):
    return (len(text) == 5 and text[2] == ":" and text.isascii()
            and text[:2].isdigit() and text[3:].isdigit()
            and int(text[:2]) < 24 and int(text[3:]) < 60)
''',
                },
                "c": {
                    "shift_interval.py": '''def elapsed(start, end):
    return (end - start) % 1440
''',
                },
            },
            "probes": [
                ("s1", "08:40>09:10", 30),
                ("s2", "23:55>00:05", 10),
                ("s3", "16:00>16:00", 0),
                ("s4", "not a shift", None),
            ],
            "oracle": [
                ("s5", "24:00>02:10", None),
                ("s6", "13:25>14:60", None),
                ("s7", "17:59>17:58", 1439),
                ("s8", "06:05>11:29", 324),
                ("s9", "00:00>23:59", 1439),
                ("s10", False, None),
            ],
        },
        {
            "name": "sensor_byte",
            "base": {
                "solution.py": '''from sensor_parse import parse
from sensor_sign import signed
from sensor_status import missing


def solve(value):
    """Decode two hexadecimal digits as signed 8-bit. Invalid or reserved 80 gives None."""
    raw = parse(value)
    if raw is None or missing(raw):
        return None
    return signed(raw)
''',
                "sensor_parse.py": '''def parse(text):
    if isinstance(text, str) and len(text) == 2 and text.isascii() and text.isdigit():
        return int(text, 16)
''',
                "sensor_sign.py": '''def signed(raw):
    return raw - 255 if raw >= 128 else raw
''',
                "sensor_status.py": '''def missing(raw):
    return raw == 255
''',
            },
            "changes": {
                "a": {
                    "sensor_sign.py": '''def signed(raw):
    return raw - 256 if raw >= 128 else raw
''',
                },
                "b": {
                    "sensor_parse.py": '''def parse(text):
    if isinstance(text, str) and len(text) == 2 and all(c in "0123456789ABCDEFabcdef" for c in text):
        return int(text, 16)
''',
                },
                "c": {
                    "sensor_status.py": '''def missing(raw):
    return raw == 128
''',
                },
            },
            "probes": [
                ("t1", "0A", 10),
                ("t2", "F6", -10),
                ("t3", "80", None),
                ("t4", "00", 0),
            ],
            "oracle": [
                ("t5", "ff", -1),
                ("t6", "81", -127),
                ("t7", "7F", 127),
                ("t8", "f5", -11),
                ("t9", "G1", None),
                ("t10", 16, None),
            ],
        },
    ]
