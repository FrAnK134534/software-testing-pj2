import random
from collections import Counter
from typing import Callable, List, Sequence, Tuple

PRINTABLE_ASCII = "".join(chr(i) for i in range(32, 127))
INTERESTING_CHARS = [
    "0",
    "1",
    "9",
    ".",
    "<",
    ">",
    "/",
    "=",
    "\"",
    "'",
    "F",
    "D",
    "U",
    "L",
    "A",
    "B",
]
INTERESTING_STRINGS = INTERESTING_CHARS + [
    "-1",
    "10",
]

MutationOp = Callable[[str], str]


def _random_printable_char() -> str:
    return random.choice(PRINTABLE_ASCII)


def _random_interesting_string() -> str:
    return random.choice(INTERESTING_STRINGS)


def _random_interesting_char() -> str:
    return random.choice(INTERESTING_CHARS)


def _to_bytes(s: str) -> bytearray:
    return bytearray(s.encode("utf-8", errors="ignore"))


def _from_bytes(data: bytearray, fallback: str) -> str:
    decoded = data.decode("utf-8", errors="ignore")
    if decoded:
        return decoded
    if fallback:
        return fallback
    return _random_interesting_string()


def _choose_span(length: int, max_span: int = 8) -> Tuple[int, int]:
    if length <= 0:
        return 0, 0

    start = random.randint(0, length - 1)
    span = random.randint(1, min(max_span, length - start))
    return start, start + span


def _clamp_length(s: str, max_length: int) -> str:
    if len(s) <= max_length:
        return s
    return s[:max_length]


def mutate_insert_char(s: str) -> str:
    pos = random.randint(0, len(s))
    insert = _random_interesting_string() if random.random() < 0.4 else _random_printable_char()
    return s[:pos] + insert + s[pos:]


def mutate_delete_span(s: str) -> str:
    if not s:
        return mutate_insert_char(s)

    start, end = _choose_span(len(s))
    return s[:start] + s[end:]


def mutate_replace_span(s: str) -> str:
    if not s:
        return mutate_insert_char(s)

    start, end = _choose_span(len(s))
    if random.random() < 0.6:
        replacement = _random_interesting_string()
    else:
        replacement = "".join(_random_printable_char() for _ in range(max(1, end - start)))
    return s[:start] + replacement + s[end:]


def mutate_overwrite_char(s: str) -> str:
    if not s:
        return mutate_insert_char(s)

    pos = random.randint(0, len(s) - 1)
    replacement = _random_interesting_char() if random.random() < 0.5 else _random_printable_char()
    return s[:pos] + replacement + s[pos + 1:]


def mutate_interesting_char(s: str) -> str:
    if not s:
        return mutate_insert_char(s)

    pos = random.randint(0, len(s) - 1)
    replacement = _random_interesting_char()
    return s[:pos] + replacement + s[pos + 1:]


def mutate_flip_bits(s: str) -> str:
    if not s:
        return mutate_insert_char(s)

    data = _to_bytes(s)
    bit_count = len(data) * 8
    flip_width = random.choice([1, 2, 4])

    if bit_count < flip_width:
        return s

    bit_index = random.randint(0, bit_count - flip_width)
    for offset in range(flip_width):
        current_bit = bit_index + offset
        byte_index = current_bit // 8
        bit_offset = current_bit % 8
        data[byte_index] ^= (1 << (7 - bit_offset))

    return _from_bytes(data, s)


def mutate_arithmetic_byte(s: str) -> str:
    if not s:
        return mutate_insert_char(s)

    data = _to_bytes(s)
    pos = random.randint(0, len(data) - 1)
    delta = random.randint(-35, 35)
    data[pos] = (data[pos] + delta) % 256
    return _from_bytes(data, s)


def mutate_copy_substring(s: str) -> str:
    if not s:
        return mutate_insert_char(s)

    start, end = _choose_span(len(s))
    insert_pos = random.randint(0, len(s))
    return s[:insert_pos] + s[start:end] + s[insert_pos:]


def mutate_swap_blocks(s: str) -> str:
    if len(s) < 2:
        return mutate_insert_char(s)

    max_block = min(8, len(s) // 2)
    if max_block == 0:
        return s

    first_len = random.randint(1, max_block)
    second_len = random.randint(1, min(8, len(s) - first_len))
    start = random.randint(0, len(s) - first_len - second_len)

    first = s[start:start + first_len]
    second = s[start + first_len:start + first_len + second_len]
    return s[:start] + second + first + s[start + first_len + second_len:]


def mutate_truncate(s: str) -> str:
    if not s:
        return mutate_insert_char(s)

    new_length = random.randint(0, len(s) - 1)
    return s[:new_length]


class Mutator:

    def __init__(self, max_length: int = 4096) -> None:
        self.max_length = max_length
        self.stats: Counter[str] = Counter()
        self.operations: List[Tuple[MutationOp, int]] = [
            (mutate_overwrite_char, 18),
            (mutate_interesting_char, 18),
            (mutate_insert_char, 15),
            (mutate_delete_span, 12),
            (mutate_replace_span, 12),
            (mutate_copy_substring, 8),
            (mutate_swap_blocks, 6),
            (mutate_flip_bits, 5),
            (mutate_arithmetic_byte, 4),
            (mutate_truncate, 2),
        ]

    def _choose_operation(self) -> MutationOp:
        funcs: Sequence[MutationOp] = [op for op, _ in self.operations]
        weights = [weight for _, weight in self.operations]
        return random.choices(funcs, weights=weights, k=1)[0]

    def mutate(self, inp: str) -> str:
        if inp is None:
            candidate = ""
        elif isinstance(inp, str):
            candidate = inp
        else:
            candidate = str(inp)

        operation = self._choose_operation()
        self.stats[operation.__name__] += 1

        try:
            mutated = operation(candidate)
        except Exception:
            mutated = candidate

        if not isinstance(mutated, str):
            mutated = str(mutated)

        if candidate == "" and mutated == "":
            mutated = mutate_insert_char(candidate)

        return _clamp_length(mutated, self.max_length)

    def get_stats(self) -> dict[str, int]:
        return dict(self.stats)
