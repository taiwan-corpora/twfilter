from ._checks import Checks
from ._evidence import Evidence
from ._tables import Tables, on_reset


def reset() -> None:
    """Drop every cached table and derived pattern."""
    Tables.reset()
    Evidence.reset()
    Checks.Script.reset()
    Checks.Lexicon.reset()
    Checks.Erhua.reset()


on_reset(reset)
