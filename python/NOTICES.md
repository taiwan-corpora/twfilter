# Notices

The code of the gem and of the Python package is MIT. The reference tables, under
`lib/twfilter/data/` in the gem and `twfilter/data/` in the Python package, are not all mine.
This file records the provenance and terms of each. **Every table may be used in
commercial products**, subject to the attribution stated below.

## Table provenance

| Table                                                 | Source                                                                                                                                                                     | Terms                        |
| ----------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| `moe_common.txt`, `moe_secondary.txt`, `moe_rare.txt` | 全字庫 CNS 11643, field `CNS_source`, entries marked 常用國字標準字體表 / 次常用國字標準字體表 / 罕用字體表; `moe_rare.txt` also lists the NFC form of 18 chart characters | OGDL v1.0                    |
| `moe_exception.txt`                                   | Characters occurring as headwords in the MOE dictionaries but in none of the three charts                                                                                  | Factual inventory; see below |
| `simplified_only.txt`                                 | Computed from OpenCC `STCharacters` ∖ `TSCharacters`                                                                                                                       | Apache-2.0                   |
| `mainland_hard.tsv`, `mainland_soft.tsv`              | Candidate pairs from OpenCC `TWPhrases` and from hand curation; retention and banding computed by me                                                                       | Apache-2.0                   |
| `taiwan_evidence.tsv`                                 | Terms authored by me; counts computed by me over HPLT 3.0 sentences (see below)                                                                                            | MIT                          |
| all other tables                                      | Authored by me                                                                                                                                                             | MIT                          |

## OGDL v1.0 — 政府資料開放授權條款 第1版

Applies to the three character charts, obtained from 全字庫 (數位發展部), which offers its
data under OGDL v1.0 or SIL OFL 1.1 at the user's option. I take OGDL v1.0.

Grants: unrestricted use, reproduction, adaptation, distribution and public transmission,
including for commercial purposes and in derivative products, worldwide and without time
limit.

Requires: attribution (註明出處). **Failure to attribute voids the grant ab initio.**

Attribution string:

```text
數位發展部，CNS11643中文標準交換碼全字庫網站
```

## Apache-2.0 — OpenCC

Applies to `simplified_only.txt` and to the candidate pairs behind `mainland_hard.tsv` and
`mainland_soft.tsv`. Full text in `licenses/APACHE-2.0.txt` (§4(a)). OpenCC ships no NOTICE
file, so §4(d) does not apply.

Per §4(b), the derived files are **modified**:

- `simplified_only.txt` is a set difference over two OpenCC conversion tables, further
  reduced by 16 forms standard in Taiwan. It is not an OpenCC table and does not convert.
- `mainland_hard.tsv` (144 pairs) and `mainland_soft.tsv` (43 pairs) hold a selection of
  candidate pairs, many of them from `TWPhrases`. The selection, the banding and the
  attestation counts are mine; the counts are frozen from the 0.1.0 grading. Most `TWPhrases`
  pairs are left out because it is an orthographic mapping, not a provenance signal.

Attribution string:

```text
OpenCC — https://github.com/BYVoid/OpenCC, Apache License 2.0
```

## MOE dictionaries — CC BY-ND 3.0 TW

`moe_exception.txt` lists 12 characters found as dictionary headwords. A character
inventory states which characters occur; it reproduces no definition, no example and no
expression, and is therefore neither a copy nor an adaptation of the dictionaries. Taiwan
著作權法 art. 9(1)(3) excludes 通用之符號 and 表格 from protection for want of creativity.

Attribution is given regardless:

```text
中華民國教育部《重編國語辭典修訂本》《國語辭典簡編本》
```

The ND term restricts distribution of adaptations. No dictionary text is shipped here, so
the term is not engaged. Consumers who ship dictionary _content_ must satisfy it
themselves.

## My own tables

`variants_used_in_taiwan.txt`, `admitted_uncharted.txt`, `converted_orthography.txt`,
`cantonese.txt`, `wenyan.txt`, `mainland_exceptions.tsv`, `regional_hard.tsv`,
`foreign_topics.txt`, `taiwan_evidence.tsv`, `erhua.txt`, `erhua_headed.txt` — MIT, same as
the code.

These are word lists. Individual words are not copyrightable; the selection and arrangement
are mine and are released under MIT.

The counts in `taiwan_evidence.tsv` are numbers of occurrences of each term, and of sentences,
in three sets of sentences drawn from HPLT 3.0 (`cmn_Hant` on `.tw` hosts, `cmn_Hans` on `.cn`
hosts, and the latter converted by OpenCC 1.4.2 `s2twp`; HPLT packaging CC0 1.0). HPLT is built
from Internet Archive and Common Crawl crawls and states that it owns none of the underlying
text. The table holds 144 terms and their counts: no sentence, document, URL or host name.

## Build inputs in the repository

`tools/input/` holds the inputs from which `tools/build_tables.rb` derives the tables. It is
part of the source repository, not of the packaged gem or the Python package.

- `tools/input/moe/*.json` — the three chart lists, OGDL v1.0, attribution as above, and the 12
  exception characters, a factual inventory as described above.
- `tools/input/opencc/STCharacters.txt`, `TSCharacters.txt` — unmodified OpenCC files,
  Apache-2.0, attribution as above.
- `tools/input/lexicon/*` — the 0.1.0 lexical tables, under the terms of the tables they
  produce.
- `tools/input/evidence/*` — the curated evidence terms and their counts, MIT, as
  `taiwan_evidence.tsv`.

## What a consumer must do

Shipping the gem or the Python package in a commercial product requires reproducing two attribution strings —
全字庫 and OpenCC — somewhere a user can reach, and including `licenses/APACHE-2.0.txt`.
`NOTICES.md` satisfies both if shipped as is.

Nothing here restricts commercial use, field of endeavour, or the license of the work you
build. No table carries a NonCommercial, ShareAlike or copyleft term.

## Downstream output

Verdicts, findings and counts produced by twfilter are yours. They are measurements over
your input, not derivatives of these tables.
