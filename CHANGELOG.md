# Changelog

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
