from collections import Counter

import twfilter
from tests.helpers import INTRODUCED_AT, derived
from twfilter import Checks, Evidence, Tables


def charted() -> frozenset[str]:
    return (
        Tables.set("moe_common.txt")
        | Tables.set("moe_secondary.txt")
        | Tables.set("moe_rare.txt")
    )


def test_cantonese_excludes_every_common_character() -> None:
    offenders = [
        char
        for char in Tables.rows("cantonese.txt")
        if char in Tables.set("moe_common.txt")
    ]
    assert offenders == []


def test_converted_orthography_excludes_every_charted_character() -> None:
    assert [
        char for char in Tables.rows("converted_orthography.txt") if char in charted()
    ] == []


def test_two_converted_forms_are_admitted_through_the_exception_chart() -> None:
    assert {"裏", "着"} <= Tables.set("moe_exception.txt")


def test_converted_orthography_excludes_forms_taiwan_uses_in_names() -> None:
    assert not {"峯", "牀"} & set(Tables.rows("converted_orthography.txt"))


def test_variants_used_in_taiwan_holds_only_charted_characters() -> None:
    assert [
        char
        for char in Tables.rows("variants_used_in_taiwan.txt")
        if char not in charted()
    ] == []


def test_mainland_hard_holds_only_pairs_unattested_in_taiwan() -> None:
    offenders = [
        row
        for row in Tables.columns("mainland_hard.tsv")
        if not (int(row[2]) == 0 and int(row[3]) >= 3)
    ]
    assert offenders == []


def test_mainland_hard_carries_no_form_the_script_check_already_rejects() -> None:
    simplified = Tables.set("simplified_only.txt")
    assert [
        term
        for term in Checks.Lexicon.hard_terms
        if any(char in simplified for char in term)
    ] == []


def test_regional_hard_holds_only_forms_unattested_in_taiwan() -> None:
    offenders = [
        row
        for row in Tables.columns("regional_hard.tsv")
        if not (int(row[2]) == 0 and int(row[3]) >= 3)
    ]
    assert offenders == []


def test_regional_hard_restores_the_cantonese_coverage() -> None:
    for term in ["唔該", "唔係", "俾我"]:
        assert twfilter.keep(f"{term}，我哋聽日再講一次") is False
    assert not {"唔", "俾"} & set(Tables.rows("cantonese.txt"))


def test_mainland_soft_names_a_taiwan_form_attested_at_least_3_times() -> None:
    assert [row for row in Tables.columns("mainland_soft.tsv") if int(row[3]) < 3] == []


def test_mainland_exceptions_mask_only_terms_that_are_detectors() -> None:
    detectors = set(Checks.Lexicon.hard_terms) | set(Checks.Lexicon.soft_terms)
    assert set(Checks.Lexicon.exceptions) - detectors == set()


def test_mainland_exceptions_hold_only_masks_that_contain_the_term_they_mask() -> None:
    offenders = [
        mask
        for term, masks in Checks.Lexicon.exceptions.items()
        for mask in masks
        if term not in mask
    ]
    assert offenders == []


def test_admitted_uncharted_holds_only_characters_outside_every_chart() -> None:
    exceptions = Tables.set("moe_exception.txt")
    offenders = [
        char
        for char in Tables.rows("admitted_uncharted.txt")
        if char in charted() or char in exceptions
    ]
    assert offenders == []


def test_erhua_holds_only_suffixed_forms_that_are_not_root_windows() -> None:
    headed = Tables.set("erhua_headed.txt")
    offenders = [
        form
        for form in Tables.rows("erhua.txt")
        if not (len(form) >= 2 and form.endswith("兒") and form not in headed)
    ]
    assert offenders == []


def test_erhua_headed_holds_only_two_character_windows_opened_by_the_suffix() -> None:
    offenders = [
        window
        for window in Tables.rows("erhua_headed.txt")
        if not (len(window) == 2 and window[0] == "兒")
    ]
    assert offenders == []


def test_the_evidence_table_lists_each_curated_term_once() -> None:
    statistics = Evidence.statistics()
    terms = Counter(row[Evidence.TERM] for row in statistics)
    assert {term: count for term, count in terms.items() if count > 1} == {}
    assert Counter(row[Evidence.GROUP] for row in statistics) == {
        "lexicon": 51,
        "particles": 7,
        "markers": 66,
        "grammar": 20,
    }


def test_the_evidence_table_states_ratios_that_follow_from_its_counts() -> None:
    offenders = [row for row in Evidence.statistics() if derived(row[:9]) != row]
    assert offenders == []


def test_the_introduced_flag_is_a_threshold_on_the_converter_ratio() -> None:
    flagged = [float(row[9]) for row in Evidence.statistics() if row[10] == "yes"]
    clean = [float(row[9]) for row in Evidence.statistics() if row[10] == "no"]
    assert len(flagged) == 33
    assert max(clean) < INTRODUCED_AT <= min(flagged)


def test_particles_are_one_character_each() -> None:
    assert [
        row[Evidence.TERM]
        for row in Evidence.statistics()
        if row[Evidence.GROUP] == "particles" and len(row[Evidence.TERM]) != 1
    ] == []


def test_the_perfective_counts_only_when_it_is_not_negated() -> None:
    assert Evidence.count("我昨天有看") == 1
    assert Evidence.count("我昨天沒有看") == 0
    assert Evidence.count("你昨天有沒有看") == 0
