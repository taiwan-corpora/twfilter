from ._unicode import check_scalar_values

_BYTES_MESSAGE = "twfilter reads str, not bytes; decode the input as UTF-8 first"


def coerce(value: object) -> str:
    match value:
        case str():
            text = value
        case None:
            text = ""
        case bytes() | bytearray() | memoryview():
            raise TypeError(_BYTES_MESSAGE)
        case _:
            text = str(value)
    check_scalar_values(text)
    return text
