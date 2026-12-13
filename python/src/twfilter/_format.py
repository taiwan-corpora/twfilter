import math
import struct
from typing import Final, NamedTuple

_TENS: Final = tuple(10.0**exponent for exponent in range(23))
_BIGTENS: Final = (1e16, 1e32, 1e64, 1e128, 1e256)
_BIAS: Final = 1023
_PRECISION: Final = 53
_QUICK_MAX: Final = 14
_INT_MAX: Final = 14
_TEN_PMAX: Final = 22
_BLETCH: Final = 0x10
_WORD: Final = 32
_NINE: Final = 9


class _Digits(NamedTuple):
    digits: str
    exponent: int


class _Binary(NamedTuple):
    mantissa: int
    exponent: int
    bits: int
    log2: int
    fraction: float


def _binary(value: float) -> _Binary:
    bits = struct.unpack(">Q", struct.pack(">d", value))[0]
    field = (bits >> 52) & 0x7FF
    fraction = bits & ((1 << 52) - 1)
    mantissa = fraction | (1 << 52) if field else fraction
    exponent = (field or 1) - _BIAS - (_PRECISION - 1)
    trailing = (mantissa & -mantissa).bit_length() - 1
    mantissa >>= trailing
    exponent += trailing
    width = mantissa.bit_length()
    if field:
        unit = struct.unpack(">d", struct.pack(">Q", fraction | (0x3FF << 52)))[0]
        return _Binary(mantissa, exponent, width, field - _BIAS, unit)
    shift = width + exponent + (_BIAS + (_PRECISION - 1) - 1)
    high, low = bits >> _WORD, bits & 0xFFFFFFFF
    if shift > _WORD:
        word = (high << (64 - shift)) | (low >> (shift - _WORD))
    else:
        word = low << (_WORD - shift)
    unit = math.ldexp(float(word & 0xFFFFFFFF), -31)
    return _Binary(mantissa, exponent, width, shift - (_BIAS + (_PRECISION - 1)), unit)


def _decimal_exponent(value: float, binary: _Binary) -> tuple[int, bool]:
    estimate = (
        (binary.fraction - 1.5) * 0.289529654602168
        + 0.1760912590558
        + binary.log2 * 0.301029995663981
    )
    k = math.floor(estimate)
    if 0 <= k <= _TEN_PMAX:
        return (k - 1 if value < _TENS[k] else k), False
    return k, True


def _scaled(value: float, k: int) -> tuple[float, int]:
    d = value
    epsilon_units = 2
    step = abs(k) >> 4
    if k > 0:
        divisor = _TENS[k & 0xF]
        if step & _BLETCH:
            step &= _BLETCH - 1
            d /= _BIGTENS[-1]
            epsilon_units += 1
        for index, power in enumerate(_BIGTENS):
            if step >> index & 1:
                epsilon_units += 1
                divisor *= power
        return d / divisor, epsilon_units
    if k < 0:
        d *= _TENS[-k & 0xF]
        for index, power in enumerate(_BIGTENS):
            if step >> index & 1:
                epsilon_units += 1
                d *= power
    return d, epsilon_units


def _bump(digits: list[int], k: int) -> _Digits:
    while digits and digits[-1] == _NINE:
        digits.pop()
    if not digits:
        return _Digits("1", k + 1)
    digits[-1] += 1
    return _Digits("".join(map(str, digits)), k)


def _trimmed(digits: list[int], k: int) -> _Digits:
    while digits and digits[-1] == 0:
        digits.pop()
    return _Digits("".join(map(str, digits)), k)


def _quick_digits(d: float, epsilon: float, limit: int, k: int) -> _Digits | bool:
    epsilon *= _TENS[limit - 1]
    digits: list[int] = []
    position = 1
    while True:
        whole = int(d)
        d -= whole
        if not d:
            limit = position
        digits.append(whole)
        if position == limit:
            if d > 0.5 + epsilon:
                return _bump(digits, k)
            if d < 0.5 - epsilon:
                return _trimmed(digits, k)
            return _bump(digits, k) if digits[-1] & 1 else True
        position += 1
        d *= 10.0


def _quick(
    value: float,
    k: int,
    limits: tuple[int, int],
    ndigits: int,
    *,
    k_check: bool,
) -> _Digits | bool:
    limit, shorter = limits
    d, epsilon_units = _scaled(value, k)
    if k_check and d < 1.0 and limit > 0:
        if shorter <= 0:
            return False
        limit, k, d = shorter, k - 1, d * 10.0
        epsilon_units += 1
    epsilon = math.ldexp(epsilon_units * d + 7.0, -(_PRECISION - 1))
    if limit:
        return _quick_digits(d, epsilon, limit, k)
    d -= 5.0
    if d > epsilon:
        return _Digits("1", k + 1)
    if d < -epsilon:
        return _Digits("", -1 - ndigits)
    return False


def _small_integer(value: float, k: int, limit: int) -> _Digits:
    divisor = _TENS[k]
    d = value
    digits: list[int] = []
    position = 1
    while True:
        whole = int(d / divisor)
        d -= whole * divisor
        digits.append(whole)
        if not d:
            break
        if position == limit:
            d += d
            if d > divisor or (d == divisor and whole & 1):
                return _bump(digits, k)
            break
        position += 1
        d *= 10.0
    return _Digits("".join(map(str, digits)), k)


def _exact(
    binary: _Binary,
    k: int,
    limits: tuple[int, int],
    *,
    k_check: bool,
    half: bool,
) -> _Digits:
    numerator, denominator = _ratio(binary, k)
    limit, shorter = limits
    if k_check and numerator < denominator:
        k -= 1
        numerator *= 10
        limit = shorter
    if limit <= 0:
        if limit < 0 or numerator <= denominator * 5:
            return _Digits("", k - limit)
        return _Digits("1", k + 1)
    digits: list[int] = []
    for _ in range(limit):
        digit, numerator = divmod(numerator, denominator)
        digits.append(digit)
        if not numerator:
            return _Digits("".join(map(str, digits)), k)
        numerator *= 10
    return _round_last(digits, numerator // 10 << 1, denominator, k, half=half)


def _ratio(binary: _Binary, k: int) -> tuple[int, int]:
    exponent = binary.bits - binary.log2 - 1
    numerator_twos, denominator_twos = max(-exponent, 0), max(exponent, 0)
    numerator_fives = denominator_fives = 0
    if k >= 0:
        denominator_fives = k
        denominator_twos += k
    else:
        numerator_twos -= k
        numerator_fives = -k
    numerator = binary.mantissa * 5**numerator_fives << numerator_twos
    return numerator, 5**denominator_fives << denominator_twos


def _round_last(
    digits: list[int],
    twice_remainder: int,
    denominator: int,
    k: int,
    *,
    half: bool,
) -> _Digits:
    if twice_remainder < denominator or (
        twice_remainder == denominator and not digits[-1] & 1
    ):
        return _trimmed(digits, k)
    while digits and digits[-1] == _NINE:
        digits.pop()
    if not digits:
        return _Digits("1", k + 1)
    if not half or digits[-1] & 1:
        digits[-1] += 1
    return _Digits("".join(map(str, digits)), k)


def _digits(value: float, ndigits: int) -> _Digits:
    binary = _binary(value)
    k, k_check = _decimal_exponent(value, binary)
    limits = (ndigits + k + 1, ndigits + k)
    half = False
    if 0 <= limits[0] <= _QUICK_MAX:
        quick = _quick(value, k, limits, ndigits, k_check=k_check)
        if isinstance(quick, _Digits):
            return quick
        half = quick
    if binary.exponent >= 0 and k <= _INT_MAX:
        return _small_integer(value, k, limits[0])
    return _exact(binary, k, limits, k_check=k_check, half=half)


def ruby_fixed(value: float, precision: int) -> str:
    """Format a non-negative float as Ruby's format("%.Nf") does."""
    digits, k = _digits(value, precision) if value else _Digits("0", 0)
    point = k + 1
    if point > 0:
        whole = digits[:point].ljust(point, "0")
        fraction = digits[point:]
    else:
        whole = "0"
        fraction = "0" * -point + digits
    fraction = fraction.ljust(precision, "0")[:precision]
    return f"{whole}.{fraction}" if precision else whole
