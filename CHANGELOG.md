# Changelog

## 1.0.1 — 2026-12-13

The code and tables of 1.0.0, released under a new number because RubyGems does not accept 1.0.0.
1.0.0 is on PyPI only; nothing changes for its users. Changes against 0.2.0 are listed under 1.0.0.

## 1.0.0 — 2026-12-13

Positive Taiwan evidence is now selected by measurement. Of the 144 curated terms, a term counts
only if OpenCC `s2twp` does not introduce it and it is at least `evidence_dominance` times as
frequent in Taiwanese text as its simplified form in mainland text. At the default 3.0, 71 terms
count; at 2.0, 91. Converted mainland text kept by a block-level pipeline falls from 31.52 % to
1.72 %.

Share of sentences kept by twpipeline 1.0.0's stages 01–09, evidence counted sentence by
sentence, no domain gate, HPLT 3.0, on the held-out half of sites (CRC-32 of the site odd; the
thresholds were derived on the even half):

| run                                                         | 0.2.1 (144 terms) | 1.0.0 at 2.0 | 1.0.0 at 3.0 |
| ----------------------------------------------------------- | ----------------: | -----------: | -----------: |
| Taiwan: `cmn_Hant`, `.tw` hosts                             |           22.41 % |      16.87 % |      15.02 % |
| converted China: `cmn_Hans`, `.cn` hosts (1 in 20), `s2twp` |           31.52 % |       3.55 % |       1.72 % |
| converted Taiwan-hosted Simplified: `cmn_Hans`, `.tw` hosts |           33.06 % |      10.60 % |       6.89 % |
| China Traditional: `cmn_Hant`, `.cn` hosts (1 in 10)        |            1.01 % |       0.41 % |       0.36 % |
| Macau: `cmn_Hant`, `.mo` hosts                              |           20.47 % |      13.98 % |      11.96 % |

The 0.2.1 column comes from an earlier run on the same sources, with block evidence counted
over the joined window as 0.2.1 does. Counted that way, the 1.0.0 columns differ from the
per-sentence count by at most 0.01 point (Macau at 2.0: 13.97 %).

- `taiwan_evidence.tsv` replaces `taiwan_lexicon.txt`, `taiwan_particles.txt`,
  `taiwan_markers.txt` and `taiwan_grammar.txt`. One row per curated term: term, group, the
  OpenCC `t2s` form, its count and the sentence total in Taiwanese, original mainland and
  converted mainland text, the converter ratio, the introduced flag (converter ratio ≥ 2.000)
  and the dominance. Rates are per 1 000 sentences with 0.001 added before dividing. Counts
  only, no text
- 33 terms are introduced by the converter: the 31 OpenCC `TWPhrases` outputs among the
  curated lexicon (伺服器, 列印, 軟體, 網路, 資訊, …) and 雷射, 筆記型電腦. None counts at any
  threshold
- `Policy#evidence_dominance` (default 3.0, at least 1.0, otherwise `ArgumentError`; Python
  `ValueError`). `Evidence.count`, `per_100`, `hits`, `terms` and `scanners` take
  `dominance:`; the selection is cached per threshold. `Evidence.statistics` returns the
  table rows, `Evidence.threshold` validates a value. `Evidence.markers` still reports every
  curated institution and place. In Python `Evidence.terms` and `Evidence.scanners` are
  methods
- `Block.judge` counts evidence per sentence and sums the counts. Over the joined window a term
  could span two sentences: 我們明天要去臺 + 南找朋友吃飯。 counted 臺南
- `tools/evidence/count.py` counts the curated terms (`tools/input/evidence/*.txt`) in three
  JSON Lines corpora, half A of sites only, and writes `tools/input/evidence/counts.tsv`;
  `tools/evidence/statistics.rb` holds the converter threshold, the smoothing and the rate unit
  as constants and is run by `tools/build_tables.rb`. The counts reproduce the measurement
  exactly (144 of 144 terms, all three corpora)
- Table validation gains the `:evidence` shape: 12 fields, `yes` or `no`, a decimal dominance
- 18 tables (was 21); table digest `945e46e2c4042173`
- `tools/dataset_tables.py` (pyarrow, through uv) writes the tables into a checkout of the
  dataset, each with a Parquet file of named, typed columns in `data/`, and with `--check`
  fails when a table differs from the gem's or a Parquet file does not reproduce its table
  byte for byte; CI runs it
- Rejected: counting the 33 introduced terms only next to a term the converter cannot produce.
  It kept almost no Taiwanese text and more converted mainland text than the plain rule

Character tables, tests and the Python package, measured on the evaluation set of 0.2.0
(`tools/benchmark/`, all 515 306 rows) and on 349 357 092 sentence records of a Taiwanese web
crawl, accepted and rejected alike:

- The 罕用 chart lists 29 characters at CJK compatibility code points (U+2F800–U+2FA1F).
  Since 0.2.0 the checks see their NFC form, and for 18 of them the unified form was in no
  table, so a text containing one was rejected as `unlisted` although the chart lists the
  character: 徚 尢 㭉 𧃒 㡼 𧙧 𠭣 梎 𤲒 㿼 䪲 𩒖 㬈 𩅅 䵖 𦇚 𪄅 䳸
- `tools/build_tables.rb` adds the NFC form of every chart character to the tier the chart
  assigns, unless that tier or a more common one already holds it. The 18 unified forms are
  appended to `moe_rare.txt` (18 374 rows); the chart rows keep their order and code points.
  Of the other 11, nine unified forms are already in the 罕用 chart, 夆 stays 次常用 and 爨
  stays 常用
- Correction to the 0.2.0 entry: NFC maps the compatibility ideographs of both U+F900–U+FAFF
  and the supplement U+2F800–U+2FA1F to unified characters, not those of the first block only
- A spec checks that the NFC form of every character in every tier table is accepted at its
  tier or a more common one
- Python package `twfilter` in `python/`, for Python 3.14 or later, with the same tables. Over
  all 515 306 rows of the evaluation set its output under
  `corpus`, `publishable` and `permissive`, `normalize`, `sentences` and `tier` is byte for byte
  that of the gem, as is `Block.judge` on all 1 722 windows of 300 rows per source; a fixture of
  cases generated from the specs and the tables by `tools/conformance/cases.rb` keeps the two in
  step
- Every code the gem emits is tested on both sides of each threshold, in Ruby and in Python:
  5/6 and 60/61 Han characters under `corpus`, 40/41 under `publishable`, a Han ratio exactly
  at 0.65 and 0.70 against 0.62 and 0.67, literary density 0.050 against 0.051 at 2 hits, 7/8
  Han characters and 1/2 hits; empty, ASCII-whitespace, ideographic-space and
  punctuation-only input; NFC and NFD spellings; fullwidth digits and letters; kana, Hangul,
  Cyrillic and emoji; Extension B characters inside and outside the 罕用 chart; the 18 罕用
  characters above at both code points. Further specs pin finding details, check names, the
  table digest, cache resets after a table change and row validation. Specs 139 → 262
  examples; 349 Python tests
- Branch coverage of `lib/` 90.1 % (128 of 142) → 98.0 % (146 of 149), lines 100 %. The 3
  branches left cannot be reached: the implicit `else` of two exhaustive `case … in`, and the
  fallback in `Subject.normalize` for text whose NFC per grapheme cluster differs from its
  whole NFC, which no input produces under Unicode 17.0 (all 968² pairs of combining marks
  after 8 bases, and every composition pair with every mark between, were tried). Python
  package: lines 98.7 %, branches 95.8 % (297 of 310)
- Mutation score (mutant 0.17.1, every spec run against every subject): 87.04 % → 97.24 % of
  4 350 mutants killed (4 230, no timeouts)
- The number-formatting cases of the fixture also cover 3 164 values from 5e-324 to the largest
  double, on which the Python port of `format("%.Nf")` matches Ruby
- The README, `CITATION.cff`, `.zenodo.json` and the gemspec state that the checks judge script,
  orthography and lexicon, not the origin of a text. The citation title is now "twfilter:
  Taiwanese Mandarin text filter", the gemspec no longer calls the checks provenance analysis,
  `NOTICES.md` covers the Python package, and both READMEs list the table sources with their
  terms and document the conformance fixture
- `Block.judge` computes its evidence floor in floating point, so `evidence_per_100: 1` and
  `1.0` give the same verdict. Integer division had kept a window of 150 sentences with one
  evidence hit under `1` and dropped it under `1.0`. The default is a float; no default verdict
  changes
- `han_range` accepts a beginless or an endless range (`..60`, `6..`; `None` at either end in
  Python). A beginless range raised `RangeError` on a span above its upper bound
- A finding detail quotes each offending grapheme cluster once: `e` followed by two combining
  acutes was quoted twice. In the conformance fixture 20 of 25 633 shared cases change, all of
  them `junk_characters` details on input that is not in NFC; no verdict, code or severity
  changes
- The linear-time specs compare the fastest of 7 runs at 1× and 8× the input against a bound of
  24 (quadratic time gives 64), in place of one run each at 1× and 4× against 12

Evaluation set: 4 verdicts change under `corpus`, all native press releases moving from
rejected to accepted (2 dev, 2 test). None is in the sampled test part, so the acceptance
table of 0.2.0 is unchanged. Each contains 尢其, a misspelling of 尤其, with the unified 尢
(U+5C22), which 0.1.0 rejected as well. Under `publishable` the same 4 stay rejected, with
`above_tier` in place of `unlisted`. No other verdict changes and no sentence is newly
rejected. Native `unlisted` rejections: 1 701 → 1 697. No row contains one of the 18
compatibility code points.

Web crawl: 812 records contain one of the 18 unified characters (尢 797, 徚 14, 䳸 1) and
none a compatibility code point. Under `corpus`, 770 change from rejected to accepted and
none the other way. 329 of them contain 尢其; informal writing also uses 尢 for the zhuyin
letter ㄤ (水尢, ㄎㄧ尢). The 10 with 徚 are garbled text in which it stands for 得.

## 0.2.0 — 2026-12-06

Measured on an evaluation set rebuilt from official public sources (`tools/benchmark/`):
367 929 native Taiwanese sentences, 44 468 mainland sentences converted by OpenCC in three
variants (133 399 rows), 13 978 Hong Kong sentences.

- Checks run on the Unicode NFC form of the input, so CJK compatibility ideographs (U+F900–
  U+FAFF) are judged as the unified characters. `Report#text` is the caller's string
  unchanged, and finding details quote the caller's spelling (`Subject#source`,
  `Subject#original`, `Subject#quote`)
- 〇 (U+3007) is accepted at the 常用 tier (`admitted_uncharted.txt`)
- Erhua is a list of forms, 玩兒 事兒 點兒, suppressed where 兒 opens a root such as 兒童 or
  兒藝 (`erhua.txt`, `erhua_headed.txt`). `erhua_tailed.txt` and `Checks::Erhua.tailed` are
  removed. 這兒, 那兒, 哪兒, 塊兒 and 會兒 are not listed: each occurs in native text
- Five lexical pairs move from the hard to the soft band because Taiwanese writers use them:
  錄像, 複印, 裏頭, 身份證, 初中 (144 hard, 43 soft)
- 22 masks for marker collisions attested in native text, among them 博客來, 內存入, 數字段,
  身份證明, 互聯網大學, 洪水平原 (水平原), 社交互, 交互計算 (`mainland_exceptions.tsv`, 20 rows)
- 蛤 counts as a particle only when no Han character is adjacent; 文蛤 and 蛤蜊 no longer count
  as Taiwan evidence (native pool 68 → 0 sentences, `s2twp` 24 → 0)
- `tools/build_tables.rb` derives every table from `tools/input/` alone and reproduces the
  0.1.0 tables byte for byte (digest `d2594f83346f1e9e`) before applying the changes above.
  A spec checks that the shipped tables equal a fresh build
- `Tables.names` and `TWFilter.provenance` consider only `*.txt` and `*.tsv` files, so a
  checkout of the dataset works as `Tables.dir`; a `.add` or `.remove` suffix counts only
  directly before the extension
- `TWFILTER_OVERLAY_DIR` is read on first use; it was ignored until a table source changed
- README states the limit of sentence-level filtering for converted mainland text
- Requires Ruby 3.4 or later

Acceptance on the test part of the evaluation set, `corpus` policy, provenance checks only,
95 % Wilson intervals:

| class                      |      n |                  0.1.0 |                  0.2.0 |
| -------------------------- | -----: | ---------------------: | ---------------------: |
| native, Common Voice zh-TW |  7 454 | 99.72 % [99.57, 99.82] | 99.85 % [99.74, 99.92] |
| native, statutes           |  2 500 | 99.96 % [99.77, 99.99] | 99.96 % [99.77, 99.99] |
| native, press releases     |  2 500 | 98.60 % [98.06, 98.99] | 98.84 % [98.34, 99.19] |
| native, all                | 12 454 | 99.54 % [99.41, 99.65] | 99.67 % [99.55, 99.76] |
| converted, `s2t`           | 10 000 | 76.94 % [76.10, 77.76] | 77.06 % [76.23, 77.87] |
| converted, `s2tw`          | 10 000 | 98.29 % [98.02, 98.53] | 98.53 % [98.27, 98.75] |
| converted, `s2twp`         | 10 000 | 99.36 % [99.18, 99.50] | 99.58 % [99.43, 99.69] |
| Hong Kong                  |  6 853 | 50.68 % [49.49, 51.86] | 50.87 % [49.68, 52.05] |

Native sentences rejected, by code, over all 367 929 native sentences (`corpus`):

| code                    | 0.1.0 | 0.2.0 |
| ----------------------- | ----: | ----: |
| `unlisted`              | 1 818 | 1 701 |
| `erhua`                 |   501 |     1 |
| `simplified`            |   367 |   367 |
| `converted_orthography` |   108 |   108 |
| `mainland`              |    80 |    17 |
| `cantonese`             |     4 |     4 |
| `literary_density`      |     4 |     4 |

The masks, the five moved pairs, the erhua list and 〇 were chosen with the whole set in view,
test part included. The native figures above are therefore in-sample for those changes and
overstate what a fresh sample would show. Converted acceptance rises by 0.1–0.2 points,
mostly because the 0.1.0 erhua rule rejected transliterated names in converted text
(帖木兒, 鹿兒島). The 17 remaining `mainland` rejections are mainland vocabulary in Taiwanese
text (互聯網, 激光, 信息).

## 0.1.0 — 2026-08-01

First release.

- Provenance analysis over five independent checks, each reporting typed findings with a
  severity rather than a boolean (`TWFilter::Report`, `TWFilter::Finding`)
- MOE character-chart tiering: 常用 4 808, 次常用 6 343, 罕用 18 356, plus 12 dictionary
  headword characters outside all three charts. Any Han character outside that inventory is
  rejected unconditionally (`TWFilter::Checks::Script`)
- Simplified-form detection derived from the OpenCC `STCharacters` / `TSCharacters`
  round-trip, minus 16 forms that appear in an MOE chart despite occurring in the
  simplification tables
- Mainland traditional orthography: 裏着衞爲説麽綫墻眞啓衆産囯麪
- Mainland lexical markers graded by attestation against a native reference corpus:
  149 rejecting, 38 marking, 6 exception masks (`TWFilter::Checks::Lexicon`)
- Hong Kong, written-Cantonese and Singapore markers: 17 characters and 19 word forms
- 80 non-Taiwanese toponyms and institutions, tagged rather than rejected, with an address
  guard for the Taipei streets named after mainland cities
- Erhua two-window analysis over 兒 as a root morpheme (`TWFilter::Checks::Erhua`)
- Literary Chinese density over 矣哉汝吾 (`TWFilter::Checks::Wenyan`)
- Positive Taiwan evidence over lexicon, sentence-final particles, ROC institutions and the
  有 + V perfective outside negation (`TWFilter::Evidence`)
- Punctuation normalization to 教育部《重訂標點符號手冊》: quotation brackets, the
  U+2027 separator, six-dot ellipsis, box-drawing dash, width folding, invisible removal
  (`TWFilter::Punctuation`)
- Sentence segmentation over terminator and closer classes, linear in input length
  (`TWFilter::Sentences`)
- Block-level judgment with a contamination tolerance and an evidence floor
  (`TWFilter::Block`)
- Three policies — `corpus`, `publishable`, `permissive` — as immutable value objects
  (`TWFilter::Policy`)
- Reference tables resolvable from an external directory, with a checksum manifest and a
  provenance fingerprint for recording alongside derived measurements (`TWFilter::Tables`)
- A stated membership rule per table, enforced against the shipped data
  (`spec/twfilter/membership_spec.rb`)
