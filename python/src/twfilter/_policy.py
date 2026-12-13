import dataclasses
import math
from types import MappingProxyType
from typing import TYPE_CHECKING, Final, Literal, Self, TypedDict, Unpack

from ._evidence import DOMINANCE, Evidence

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ._punctuation import Inventory

type Tier = Literal["common", "secondary", "rare"]

TIERS: Final[Mapping[Tier, int]] = MappingProxyType(
    {"common": 0, "secondary": 1, "rare": 2},
)


class PolicyChanges(TypedDict, total=False):
    """Fields of a `Policy`, each optional, for `Policy.with_`."""

    han_range: tuple[int | None, float | None]
    min_han_ratio: float
    max_tier: Tier
    allow_latin: bool
    orthography_rejects: bool
    foreign_topics_reject: bool
    punctuation: Inventory
    soft_lexicon_rejects: bool
    wenyan_min_han: int
    wenyan_min_hits: int
    wenyan_max_density: float
    block_tolerance: float
    evidence_per_100: float
    evidence_dominance: float


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class Policy:
    """Thresholds and severities the checks apply; immutable, derived with `with_`."""

    han_range: tuple[int | None, float | None] = (1, math.inf)
    min_han_ratio: float = 0.0
    max_tier: Tier = "rare"
    allow_latin: bool = True
    orthography_rejects: bool = True
    foreign_topics_reject: bool = False
    punctuation: Inventory = "wide"
    soft_lexicon_rejects: bool = False
    wenyan_min_han: int = 8
    wenyan_min_hits: int = 2
    wenyan_max_density: float = 0.05
    block_tolerance: float = 0.0
    evidence_per_100: float = 1.0
    evidence_dominance: float = DOMINANCE

    def __post_init__(self) -> None:
        Evidence.threshold(self.evidence_dominance)

    def covers(self, han: int) -> bool:
        """Whether a Han count lies in `han_range`; None leaves that end open."""
        low, high = self.han_range
        return (low is None or low <= han) and (high is None or han <= high)

    @property
    def tier_limit(self) -> int:
        """Index of the least common MOE chart admitted."""
        return TIERS[self.max_tier]

    def with_(self, **changes: Unpack[PolicyChanges]) -> Self:
        """Return a copy with the given fields replaced."""
        return dataclasses.replace(self, **changes)

    @classmethod
    def corpus(cls) -> Self:
        """Return 6 to 60 Han characters, Han ratio 0.65 or more, every MOE chart."""
        return cls(han_range=(6, 60), min_han_ratio=0.65)

    @classmethod
    def publishable(cls) -> Self:
        """Return the learner policy: 6 to 40 Han, ratio 0.70, the common chart only."""
        return cls(
            han_range=(6, 40),
            min_han_ratio=0.70,
            max_tier="common",
            soft_lexicon_rejects=True,
            punctuation="strict",
            foreign_topics_reject=True,
        )

    @classmethod
    def permissive(cls) -> Self:
        """Return a policy without shape constraints."""
        return cls()
