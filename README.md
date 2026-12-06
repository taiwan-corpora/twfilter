# twfilter · 臺灣華語文本篩選

[![Gem](https://img.shields.io/gem/v/twfilter)](https://rubygems.org/gems/twfilter)
[![DOI](https://zenodo.org/badge/1320326341.svg)](https://doi.org/10.5281/zenodo.21761465)

Decides whether a span of Chinese text may enter a corpus of Taiwanese Mandarin\* (臺灣華語,
`cmn-Hant-TW`) and reports the evidence for every rejection. Pure Ruby, no runtime
dependencies, no native extensions, no network, deterministic output.

判斷一段中文能不能收進臺灣華語語料庫，每個不收的理由都會列出來。純 Ruby，沒有相依套件，不用原生擴充，
不連網路，同樣的輸入永遠得到同樣的結果。

**English** · [中文](#中文)

## English

Traditional characters are written in Taiwan, Hong Kong and Macau, and by publishers in China
who convert from simplified. Script alone does not identify origin. Of the strings below, only
the first and the last are Taiwanese Mandarin:

```ruby
TWFilter.keep?("這個政策有沒有經過完整評估？")    # => true
TWFilter.keep?("请把这个信息转发给同事")         # => false (simplified script)
TWFilter.keep?("請把這個信息轉發給同事")         # => false (lexicon: 信息, Taiwan writes 資訊)
TWFilter.keep?("他站在門裏面等了很久")           # => false (orthography: 裏, Taiwan writes 裡)
TWFilter.keep?("佢哋唔知道發生咗咩事")           # => false (Cantonese particles)
TWFilter.keep?("這事兒辦得挺漂亮的")             # => false (erhua: 事兒)
TWFilter.keep?("他的女兒今年考上大學")           # => true (女兒 is not an erhua form)
```

Conversion tables are not provenance signals, and subject matter is not provenance either:

```ruby
# 程序 is ordinary Taiwanese legal vocabulary, not a mainland form
TWFilter.keep?("行政程序法所定之程序應由主管機關進行")    # => true

# 了嗎 is ordinary in Taiwanese prose; it is not a marker
TWFilter.keep?("你吃飯了嗎？我們等一下再出發。")    # => true

# Ambiguous vocabulary is flagged for review, not discarded
TWFilter.examine("這個視頻的畫質很不錯").marks.map(&:code)    # => [:mainland_soft]

# Taiwanese reporting about China is Taiwanese Mandarin; the topic is tagged, not rejected
TWFilter.examine("行政院昨天回應了北京的最新聲明").marks.map(&:code)    # => [:foreign_topic]

# 南京 is also a Taipei street; an address suffix suppresses the topic tag
TWFilter.examine("臺北市南京東路五段的捷運站出口").findings    # => []
```

The checks cover orthography, character inventory, lexical choice and morphology, and a
positive-evidence count; every criterion that fired is reported. Passing them is not proof of
Taiwanese origin; see [Limits](#limits).

### Install

```ruby
gem "twfilter", "~> 0.2"
```

Ruby 3.4 or later.

### What it does and does not do

**Does:** decide whether a span shows signs of a variety other than Taiwanese Mandarin;
normalize punctuation to the Taiwan standard; split text into sentences; report a
character-difficulty tier; report every reason for every decision.

**Does not:** segment words, tag parts of speech, identify the language (it assumes Han-script
input), translate, convert between simplified and traditional, or judge grammaticality. A
rejected span is not ungrammatical; it is _not Taiwanese_.

### Limits

Mainland text converted to traditional characters by OpenCC passes the `corpus` policy at
98.5 % (`s2tw`) and 99.6 % (`s2twp`), against 99.7 % for native Taiwanese text (provenance
checks only, test part of the [evaluation set](#evaluation)). Conversion leaves almost no
trace at the sentence level: `s2tw` maps characters to Taiwan's standard forms, `s2twp` also
replaces mainland vocabulary with Taiwan vocabulary, and only 0.5–1.6 % of converted sentences
contain a reviewed conversion artefact that never occurs in native text. Passing the filter
therefore does not establish Taiwanese origin. Origin has to come from the provenance of the
source: who published the text, and where.

The erhua list (玩兒, 事兒, 點兒) was sized on encyclopedic and official text. Colloquial
mainland text, where 這兒, 那兒 and 哪兒 are frequent, is not in the evaluation set.

### Applications

1. **Learner-facing corpora.** Extracted from [TaiwanCards](https://taiwancards.com), where
   it gates every sentence, gloss and collocation before it reaches a card. The
   `publishable` policy encodes the pedagogical inventory: the 4 808 characters of the MOE
   常用 chart plus the 13 characters admitted at that tier, no ambiguous vocabulary, MOE
   punctuation only.
2. **Web corpus construction.** Filtering crawl output where the language identifier reports
   `zho_Hant` but the provenance is unknown. Traditional-script crawls conflate four written
   standards; this removes simplified and mainland-orthography text, written Cantonese and
   listed mainland vocabulary. It does not remove mainland text converted by OpenCC
   ([Limits](#limits)); host-level provenance has to do that part.
3. **Training-set curation.** Building or auditing a monolingual set for a model meant to
   produce Taiwanese Mandarin. `Report#findings` is machine-readable, so every exclusion
   stays attributable.
4. **Editorial and localization QA.** Finding mainland vocabulary, orthography and
   punctuation in copy meant to be Taiwanese. The `mainland_soft` band is designed for review
   queues rather than automatic rejection.

### Decision procedure

```mermaid
flowchart TD
  T["input span<br/>(punctuation already normalized by the caller)"] --> U["Unicode NFC<br/>compatibility ideographs → unified characters"]
  U --> SH

  subgraph SH["Checks::Shape"]
    A1["han count ∈ policy.han_range"]
    A2["han ratio ≥ policy.min_han_ratio"]
    A3["inventory ⊆ Han ∪ Latin ∪ Bopomofo ∪ punctuation"]
  end

  SH --> SC
  subgraph SC["Checks::Script — character inventory"]
    B1["simplified-only set<br/>OpenCC STCharacters ∖ TSCharacters ∖ Taiwan variants"]
    B2["converted orthography 裏着衞爲説麽綫墻眞啓衆産囯麪"]
    B3["MOE tier ≤ policy.max_tier; 〇 admitted at 常用"]
  end

  SC --> LX
  subgraph LX["Checks::Lexicon, Erhua, Wenyan"]
    C1["mainland hard ×144 → reject"]
    C2["mainland soft ×43 → mark"]
    C3["Cantonese characters ×17, HK/SEA lexis ×19 → reject"]
    C4["foreign topics ×80 → mark"]
    C5["erhua: 玩兒 事兒 點兒, unless 兒 opens a root such as 兒童 → reject"]
    C6["literary density > 0.05 → reject"]
  end

  LX --> EV["Evidence — Taiwan lexicon, particles, institutions,<br/>有 + V perfective outside negation"]
  EV --> R["Report{ok?, findings[], tier, han, evidence}"]
```

`examine` does not normalize punctuation; call `normalize` first (see
[Placement in a pipeline](#placement-in-a-pipeline)). Every lexical marker is a substring
match. A marker inside a longer attested string is suppressed by a mask listed in
`mainland_exceptions.tsv` (博客來, 數字段票, 洪水平原); no mask is generated.

Positive evidence never rejects. `了嗎` occurs in 141 New Taipei City press-release sentences
and 24 Common Voice zh-TW sentences of the evaluation set, so it is not a marker. `有` as a
perfective marker counts in favor, never against, and only outside negation: `沒有看` and
`有沒有看` are pan-Mandarin and carry no Taiwan signal.

### Input and output

**Input:** anything that responds to `to_s`, as a UTF-8 string; another encoding raises
`Encoding::CompatibilityError`, and invalid byte sequences must be scrubbed by the caller.
Empty, whitespace-only, Latin-only and supplementary-plane input is reported, not raised on.
There is no length limit; segmentation and normalization are linear in input length. The
checks run on the Unicode NFC form of the input, so a CJK compatibility ideograph such as
U+F934 is judged as the unified character U+8001. `Report#text` returns the caller's string
unchanged, and every finding detail quotes the caller's own spelling.

**Output:** `TWFilter::Report`:

| member             | meaning                                                                      |
| ------------------ | ---------------------------------------------------------------------------- |
| `ok?`              | true iff no finding has severity `:reject`                                   |
| `findings`         | every criterion that fired, in check order                                   |
| `rejects`, `marks` | the two severity partitions; their union is `findings`                       |
| `tier`             | highest MOE chart index reached: 0 常用, 1 次常用, 2 罕用, `nil` if unlisted |
| `han`              | Han character count                                                          |
| `evidence`         | count of positive Taiwan signals                                             |
| `reasons`          | `rejects` rendered as `"code: detail"` strings                               |
| `to_h`             | plain data, JSON-serializable                                                |

A `Finding` is `{check, code, severity, detail}`. Codes are stable across releases; severity
depends on the policy. Nothing is discarded silently: `keep?` is a shorthand for
`examine(...).ok?`, not a separate path.

### Policies

Immutable value objects. Derive with `#with`.

|                       | `corpus` | `publishable` | `permissive` |
| --------------------- | -------- | ------------- | ------------ |
| han count             | 6–60     | 6–40          | 1–∞          |
| han ratio             | ≥ 0.65   | ≥ 0.70        | 0            |
| character tier        | ≤ 罕用   | ≤ 常用 4 808  | ≤ 罕用       |
| soft lexical markers  | mark     | reject        | mark         |
| foreign topics        | mark     | reject        | mark         |
| punctuation inventory | wide     | MOE strict    | wide         |
| converted orthography | reject   | reject        | reject       |

```ruby
TWFilter::Policy.corpus.with(max_tier: :secondary, han_range: (4..80))
```

### Usage

```ruby
require "twfilter"

# Provenance, with reasons
report = TWFilter.examine("请把这个信息转发给同事")
report.ok?                    # => false
report.reasons                # => ["simplified: 请这个转", "unlisted: 请这个转", "mainland: 信息"]
report.findings.map(&:code)   # => [:simplified, :unlisted, :mainland]

# Editorial review rather than rejection
report = TWFilter.examine("這個程式的運行狀況非常穩定")
report.ok?                    # => true
report.marks.map(&:detail)    # => ["運行"]
TWFilter::Checks::Lexicon.taiwan_form("運行")   # => "執行"

# Pedagogical gate
TWFilter.keep?("他每天都會去公園散步運動。", policy: TWFilter::Policy.publishable)  # => true
TWFilter.keep?("饕餮紋飾在青銅器上十分常見。", policy: TWFilter::Policy.publishable)  # => false

# Punctuation to the Taiwan standard
TWFilter.normalize("他說“好”...")        # => "他說「好」……"
TWFilter.normalize("馬丁·路德ＰＤＦ")     # => "馬丁‧路德PDF"

# Segmentation: 。！？…； terminate, closers stay attached, 、 does not break
TWFilter.sentences("他說：「好。」我走了。")   # => ["他說：「好。」", "我走了。"]

# Character difficulty
TWFilter.tier("散步")   # => 0
TWFilter.tier("饕餮")   # => 1

# Block judgment: a paragraph is accepted as a unit or not at all
TWFilter::Block.judge(paragraph_sentences)

# Table fingerprint, to record beside derived measurements
TWFilter.provenance
# => {version: "0.2.0", dir: "…/lib/twfilter/data", overlay: nil, tables: 21, digest: "c2d3ca4229d644fb"}
```

### Placement in a pipeline

Normalize before segmenting: the ellipsis and dash rules change sentence boundaries. Segment
before examining: the shape thresholds are defined on sentences. Examine before deduplicating
and counting, so rejected material never reaches the statistics.

```text
acquire → normalize → segment → examine → deduplicate → tokenize → count
             │           │         │
       Punctuation   Sentences   Report
```

`Block.judge` is an optional stage between segmentation and examination for sources whose
documents are topically coherent: it rejects a whole window when any member fails, and
requires a minimum density of positive evidence across the window. Use it on crawls, not on
dictionaries.

### Relation to existing corpora

Existing Taiwanese Mandarin resources control provenance at acquisition time:
[TaiwanWaC](https://www.sketchengine.eu/taiwanwac-chinese-corpus/) (260 M words) by
collecting traditional-script web text, the
[Sinica TMC](https://tmc.ling.sinica.edu.tw/corpus_list_en/) and
[NCCU](https://spokentaiwanmandarin.nccu.edu.tw/) spoken corpora by recording speakers in
Taiwan. None of them publishes "is this span Taiwanese Mandarin" as a reusable decision, and
acquisition-time control does not transfer to new text.

The gap is measurable. Over 37.8 M sentences that had **already** passed a `.tw`-host /
`html_lang: zh-TW` admission gate (the
[twngrams](https://huggingface.co/datasets/taiwan-corpora/twngrams) build), the 0.1.0 checks
removed 1.72 % on character inventory, a further 1.80 % on lexicon (mainland pairs, written
Cantonese, Hong Kong and Singapore forms) and the block-evidence policy another 20.20 %: 23 %
of what URL metadata alone would have admitted. Mainland text converted by a phrase-aware
converter is not part of that residue: it passes ([Limits](#limits)).

### Evaluation

Measured on an evaluation set of 515 306 sentences with 6–60 Han characters, split into dev
and test parts by a hash of each sentence. The method, sources and scripts are in
[`tools/benchmark/`](tools/benchmark/). The sentences are not distributed: the set is rebuilt
from the official releases listed in `tools/benchmark/sources_manifest.json`.

| class     | sources                                                                                                                     | sentences |
| --------- | --------------------------------------------------------------------------------------------------------------------------- | --------: |
| native    | Common Voice zh-TW sentences (CC0), 全國法規資料庫 statutes, New Taipei City press releases (OGDL v1, Copyright Act art. 9) |   367 929 |
| converted | 44 468 Common Voice zh-CN sentences converted by OpenCC 1.4.2 as `s2t`, `s2tw`, `s2twp`                                     |   133 399 |
| Hong Kong | Common Voice zh-HK sentences                                                                                                |    13 978 |

Acceptance on the test part under the `corpus` policy, provenance checks only (shape checks
excluded), 0.2.0, with 95 % Wilson intervals:

| class                              | sentences |               accepted |
| ---------------------------------- | --------: | ---------------------: |
| native, Common Voice zh-TW         |     7 454 | 99.85 % [99.74, 99.92] |
| native, statutes                   |     2 500 | 99.96 % [99.77, 99.99] |
| native, press releases             |     2 500 | 98.84 % [98.34, 99.19] |
| converted, `s2t`                   |    10 000 | 77.06 % [76.23, 77.87] |
| converted, `s2tw`                  |    10 000 | 98.53 % [98.27, 98.75] |
| converted, `s2twp`                 |    10 000 | 99.58 % [99.43, 99.69] |
| Hong Kong, no Cantonese characters |     3 596 | 89.57 % [88.53, 90.53] |
| Hong Kong, Cantonese characters    |     3 257 |    8.14 % [7.25, 9.13] |

The classes differ in topic and register as well as in variety: the converted sentences are
mostly Wikipedia text, the native ones mostly statutes and press releases. A figure that
separates the classes may separate topics. The converted class is simulated with OpenCC
rather than collected from the web.

### Performance

Single core, Apple M5 Max, on 199 936 sentences of Taiwanese web text (6.2 M characters),
measured with 0.1.0:

| operation                   |               throughput | per 10⁷ sentences |
| --------------------------- | -----------------------: | ----------------: |
| `Sentences.split`           |     741 000 /s · 68 MB/s |              13 s |
| `Punctuation.normalize`     |     67 000 /s · 6.1 MB/s |             149 s |
| `tier`                      |     134 000 /s · 12 MB/s |              75 s |
| `examine` (all five checks) | **10 700 /s · 1.0 MB/s** |             934 s |

0.2.0 adds an NFC test per span; the table has not been re-measured. Cost is linear in input
length. `Checks::Lexicon`, which scans five union-compiled patterns over 303 terms per span,
takes about half of `examine`, and the positive-evidence count about a quarter. Memory is
constant: the tables load once, on first use (about 15 MB resident with Ruby 4.0), and every
entry point is a pure function over a string, so the work parallelizes by `fork` or by thread
without coordination.

In the twngrams build, the script and lexicon stages over 37.8 M sentences took 536 s of wall
time and 4 347 CPU seconds, including I/O and JSON parsing.

### Reference tables

`lib/twfilter/data/`: plain text, one record per line, tab-separated where a record has
fields. Diffable, reviewable and versioned with the gem.

| table                                          |                   rows | content                                                                 |
| ---------------------------------------------- | ---------------------: | ----------------------------------------------------------------------- |
| `moe_common/secondary/rare.txt`                | 4 808 / 6 343 / 18 356 | 教育部標準字體表                                                        |
| `moe_exception.txt`                            |                     12 | dictionary headword characters outside all three charts                 |
| `admitted_uncharted.txt`                       |                      1 | characters outside every chart admitted at the 常用 tier: 〇            |
| `simplified_only.txt`                          |                  3 785 | derived from the OpenCC round-trip                                      |
| `variants_used_in_taiwan.txt`                  |                     16 | simplified-looking forms standard in Taiwan                             |
| `converted_orthography.txt`                    |                     14 | mainland traditional variants                                           |
| `mainland_hard.tsv`                            |                    144 | rejecting pairs, with attestation counts                                |
| `mainland_soft.tsv`                            |                     43 | marking pairs: ambiguous, dominated, or Taiwanese in some registers     |
| `mainland_exceptions.tsv`                      |                     20 | superstrings in which a marker is legitimate                            |
| `cantonese.txt`                                |                     17 | written-Cantonese characters outside the 常用 chart                     |
| `regional_hard.tsv`                            |                     19 | Hong Kong, Cantonese-sequence and Singapore forms                       |
| `foreign_topics.txt`                           |                     80 | non-Taiwanese toponyms and institutions: subject matter, not provenance |
| `taiwan_markers/lexicon/particles/grammar.txt` |       66 / 51 / 7 / 20 | positive evidence                                                       |
| `erhua.txt`                                    |                      3 | erhua forms that reject: 玩兒 事兒 點兒                                 |
| `erhua_headed.txt`                             |                     15 | 兒 opening a root (兒童, 兒藝), which suppresses an erhua match         |
| `wenyan.txt`                                   |                      4 | literary particles for density estimation                               |
| `MANIFEST.json`                                |                      — | row count and SHA-256 per table                                         |

**Grading.** Candidate pairs were graded by attestation against a reference corpus of
Taiwanese sources: _hard_ when the mainland form was unattested and the Taiwan form occurred
at least three times; _soft_ when the Taiwan form dominated or the pair was hand-graded
ambiguous; excluded otherwise. Columns 3 and 4 of the pair tables hold those counts. The
reference corpus is not distributed, and it had itself been filtered by earlier versions of
these markers, so the counts are not an independent measurement. The grading is frozen in
`tools/input/lexicon/`; `tools/build_tables.rb` derives every shipped table from
`tools/input/` alone, and every later change is an explicit, measured edit in that script.

**Membership.** Each table states the rule that admits a row. The rules marked ✓ are enforced
against the shipped data by `spec/twfilter/membership_spec.rb`; the others are editorial.

| table                         | a row is admitted iff                                                                                                    |    enforced     |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------ | :-------------: |
| `cantonese.txt`               | the character is used in written Cantonese and is not in 常用國字標準字體表                                              |  ✓ chart part   |
| `regional_hard.tsv`           | the form is unattested in the reference corpus and its Taiwan counterpart occurs ≥ 3 times                               |        ✓        |
| `converted_orthography.txt`   | the form is in no MOE chart and Taiwan standardizes another form                                                         |  ✓ chart part   |
| `variants_used_in_taiwan.txt` | the form looks simplified but is in an MOE chart                                                                         |        ✓        |
| `admitted_uncharted.txt`      | the character is in no MOE chart and Taiwanese writing uses it                                                           |  ✓ chart part   |
| `mainland_hard.tsv`           | the mainland form is unattested in the reference corpus and the Taiwan form occurs ≥ 3 times                             |        ✓        |
| `mainland_soft.tsv`           | the pair is a real opposition and the Taiwan form occurs ≥ 3 times                                                       |        ✓        |
| `mainland_exceptions.tsv`     | the head term is a detector, and every mask contains it                                                                  |        ✓        |
| `erhua.txt`                   | the form is erhua and almost never occurs as erhua in native text (one native sentence of the evaluation set, with 事兒) |  ✓ form shape   |
| `erhua_headed.txt`            | 兒 opens a word in which it is the root                                                                                  |  ✓ form shape   |
| `taiwan_lexicon.txt`          | a mainland writer would not use this string for this referent                                                            |                 |
| `taiwan_markers.txt`          | the name denotes an ROC institution or a Taiwanese place                                                                 |                 |
| `taiwan_particles.txt`        | the graph is the Taiwan-preferred spelling of the particle                                                               | ✓ one character |
| `taiwan_grammar.txt`          | the construction is a Southern Min substrate feature                                                                     |                 |

The rules exclude more than they admit. Subject matter is not provenance, so Taiwanese food
names are not evidence; A-not-A interrogatives are pan-Mandarin, so `好不好` is not evidence;
and a character in everyday Taiwanese use cannot mark another variety, however
characteristic of it that character may be.

**Topics are not provenance.** `foreign_topics.txt` is a subject-matter tag. Taiwanese media
covers China constantly, several entries are ordinary ROC administrative vocabulary, and
Taipei streets are named after cities in China. The table marks under `corpus` and rejects
only under `publishable`, where excluding foreign subject matter is an editorial decision.

### Influencing the criteria

Preferred: contribute to the published dataset,
[huggingface.co/datasets/taiwan-corpora/twfilter-tables](https://huggingface.co/datasets/taiwan-corpora/twfilter-tables).
Each gem release ships the tables it was tested with, so a correction accepted there reaches
every consumer at the next release, with a record of what changed and why.

Three table sources are supported, and `provenance` reports all three.

**Bundled:** the default, versioned with the gem, and the only configuration whose results
are comparable with anyone else's.

**Replacement:** a directory holding the full set, such as a checkout of the dataset newer
than the gem. Only `*.txt` and `*.tsv` files are read.

```ruby
TWFilter::Tables.dir = "path/to/twfilter-tables"   # or TWFILTER_DATA_DIR
```

**Overlay:** the bundled set plus your changes. Filename suffixes select the operation:

| file in the overlay directory | effect on `mainland_hard.tsv`                            |
| ----------------------------- | -------------------------------------------------------- |
| `mainland_hard.add.tsv`       | rows appended                                            |
| `mainland_hard.remove.tsv`    | rows removed, matched on the full row or its first field |
| `mainland_hard.tsv`           | table replaced                                           |

```ruby
TWFilter::Tables.overlay = "path/to/house-style"    # or TWFILTER_OVERLAY_DIR
```

Row format is validated on load, and a violation raises `TWFilter::InvalidTableError`:

| shape    | tables                                                                                                                             | row                                               |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| `:chars` | the MOE charts, `admitted_uncharted`, `simplified_only`, `variants_used_in_taiwan`, `converted_orthography`, `cantonese`, `wenyan` | one Han character                                 |
| `:pairs` | `mainland_hard`, `mainland_soft`, `mainland_exceptions`, `regional_hard`                                                           | two or more tab-separated fields, first non-empty |
| `:terms` | everything else, including tables you invent                                                                                       | one term, no tabs                                 |

Files named `*.remove.*` carry keys only and are not shape-checked. UTF-8, one record per
line, no header, no comments; blank lines are ignored.

Record `provenance` alongside any measurement derived this way. Two corpora filtered with
different tables are not comparable, and the digest is what makes that detectable.

Policy thresholds are the supported knob and need no table changes:

```ruby
lenient = TWFilter::Policy.corpus.with(soft_lexicon_rejects: false, foreign_topics_reject: false)
```

### Development

```bash
bundle install
bundle exec rake          # specs and RBS validation
bundle exec rake tables   # regenerate the tables and their manifest from tools/input/
```

`tools/build_tables.rb` reads only `tools/input/`: the MOE chart lists, two OpenCC character
tables and the frozen lexical grading. A spec rebuilds the tables into a temporary directory
and compares them with `lib/twfilter/data/` byte for byte. Specs need no data beyond the
repository, no network and no credentials. `tools/` is not part of the packaged gem.

### Citation

```bibtex
@software{patin_twfilter,
  title     = {twfilter: Taiwanese Mandarin variety identification},
  author    = {Patin, Den},
  year      = {2026},
  version   = {0.2.0},
  doi       = {10.5281/zenodo.21761465},
  publisher = {Zenodo},
  url       = {https://github.com/taiwan-corpora/twfilter}
}
```

`10.5281/zenodo.21761465` is the concept DOI and always resolves to the latest release;
`10.5281/zenodo.24895654` identifies release 0.2.0 and `10.5281/zenodo.21761466` release 0.1.0.
The reference tables are published separately as
[taiwan-corpora/twfilter-tables](https://huggingface.co/datasets/taiwan-corpora/twfilter-tables).

Developed and maintained in Taipei, Taiwan by Den Patin 丁丹旭 (<hi@dpat.in>), independent researcher, linguist and software engineer.

### License

Code: MIT. Tables: mixed, all permitting commercial use. See [NOTICES.md](NOTICES.md) for
per-table provenance and terms.

Two attribution strings must be reproduced by anything shipping this gem:

```text
數位發展部，CNS11643中文標準交換碼全字庫網站
OpenCC — https://github.com/BYVoid/OpenCC, Apache License 2.0
```

No table carries a NonCommercial, ShareAlike or copyleft term. Verdicts and counts produced
by the gem are the caller's, not derivatives of the tables.

## 中文

臺灣、香港、澳門都寫繁體字，中國也有不少文字是從簡體轉成繁體的。光看字體，看不出一段文字從哪裡來。
下面這幾句，只有第一句跟最後一句是臺灣華語：

```ruby
TWFilter.keep?("這個政策有沒有經過完整評估？")    # => true
TWFilter.keep?("请把这个信息转发给同事")         # => false（簡體字）
TWFilter.keep?("請把這個信息轉發給同事")         # => false（詞彙：信息，臺灣說資訊）
TWFilter.keep?("他站在門裏面等了很久")           # => false（字形：裏，臺灣寫裡）
TWFilter.keep?("佢哋唔知道發生咗咩事")           # => false（粵語用字）
TWFilter.keep?("這事兒辦得挺漂亮的")             # => false（兒化：事兒）
TWFilter.keep?("他的女兒今年考上大學")           # => true（女兒不是兒化）
```

轉換表裡的對應詞不等於來源證據，談到什麼主題也不等於來源：

```ruby
# 程序在臺灣的法律用語裡很常見，不是中國用語
TWFilter.keep?("行政程序法所定之程序應由主管機關進行")    # => true

# 「了嗎」在臺灣的文章裡也很普通，不當作標記
TWFilter.keep?("你吃飯了嗎？我們等一下再出發。")    # => true

# 有爭議的詞只標記、留給人看，不直接丟掉
TWFilter.examine("這個視頻的畫質很不錯").marks.map(&:code)    # => [:mainland_soft]

# 臺灣報導中國的新聞還是臺灣華語：主題只會被標記，不會被排除
TWFilter.examine("行政院昨天回應了北京的最新聲明").marks.map(&:code)    # => [:foreign_topic]

# 南京也是臺北的路名；後面接地址就不算主題
TWFilter.examine("臺北市南京東路五段的捷運站出口").findings    # => []
```

檢查的範圍有字形、用字、詞彙、構詞，再加上臺灣特有說法的正面證據；每一條觸發的規則都會回報。通過檢查不代表
一定是臺灣寫的，請看[限制](#限制)。

### 安裝

```ruby
gem "twfilter", "~> 0.2"
```

需要 Ruby 3.4 以上。

### 做什麼、不做什麼

**會做：** 判斷一段文字有沒有臺灣華語以外的跡象；把標點符號統一成臺灣的標準；斷句；給出用字的難度等級；
每個判斷都附上全部的理由。

**不做：** 斷詞、詞性標記、語言辨識（輸入預設就是漢字文本）、翻譯、簡繁轉換，也不判斷合不合文法。被排除的
句子不是寫錯了，只是*不是臺灣華語*。

### 限制

用 OpenCC 從簡體轉成繁體的中國文字，在 `corpus` 政策下幾乎都會通過：`s2tw` 跟 `s2twp` 的通過率跟臺灣原生
文字差不多，數字在 [Evaluation](#evaluation)。`s2tw` 會把字換成臺灣的標準字形，`s2twp` 還會把中國用語換成
臺灣用語，轉完以後在單句裡幾乎看不出痕跡。所以通過篩選不能證明文字來自臺灣，來源要看是誰發表、在哪裡發表。

兒化詞表（玩兒、事兒、點兒）是用百科跟公部門文字訂出來的。評估資料裡沒有中國的口語文字，而這種文字裡「這兒」、
「那兒」、「哪兒」很常見。

### 用途

1. **給學習者用的語料。** 這個套件是從 [TaiwanCards](https://taiwancards.com) 拆出來的，每個例句、釋義跟
   搭配詞上字卡前都要先通過它。`publishable` 政策就是教學用的範圍：教育部常用字 4 808 字，加上在這一級收的
   13 個字，不收有爭議的詞，標點只用教育部的標準。
2. **建網路語料庫。** 語言辨識只會告訴你是 `zho_Hant`，不會告訴你來源。這個套件可以把簡體、中國的繁體字形、
   粵語書面語跟列出的中國用語篩掉，但篩不掉用 OpenCC 轉換的中國文字（見[限制](#限制)），那部分要靠網站來源
   判斷。
3. **整理訓練資料。** 要讓模型產出臺灣華語，可以用它建立或檢查訓練資料。`Report#findings` 是機器可讀的，
   每一筆被排除的資料都查得到原因。
4. **編輯跟在地化校對。** 找出應該是臺灣用語的文案裡混進的中國用語、字形跟標點。`mainland_soft` 這一級就是
   設計給人工校對的，不直接排除。

### 判斷流程

完整流程圖在 [Decision procedure](#decision-procedure)。順序是：先轉成 Unicode NFC，再檢查句子形狀
（`Checks::Shape`）、用字（`Checks::Script`），然後是詞彙、兒化跟文言比例（`Checks::Lexicon`、`Erhua`、
`Wenyan`），最後計算臺灣特有說法的正面證據。

`examine` 不會整理標點，要先呼叫 `normalize`（見[放進處理流程](#放進處理流程)）。詞彙標記都是子字串比對；
標記出現在已知的較長詞語裡（博客來、數字段票、洪水平原）時，會被 `mainland_exceptions.tsv` 裡列出的例外
蓋掉。這些例外都是人工列的，不是自動產生的。

正面證據只加分，不會讓句子被排除。表示完成的「有 + 動詞」只有在沒有否定的時候才算，因為「沒有看」跟「有沒有看」
是各地華語都有的說法，不是臺灣的特徵。

### 輸入跟輸出

**輸入：** 任何有 `to_s` 的物件，字串要是 UTF-8；其他編碼會丟出 `Encoding::CompatibilityError`，無效的位元組
要先自己清掉（`scrub`）。空字串、只有空白、只有拉丁字母、擴充平面的字，都會寫在檢查結果（finding）裡，不會丟出例外。
長度沒有限制，斷句跟標點整理的時間跟長度成正比。檢查用的是 Unicode NFC 形式，所以相容表意字（像 U+F934）會
當成對應的統一表意字（U+8001）來判斷。`Report#text` 回傳的是原本傳進來的字串，檢查結果引用的內容也照原本的
寫法。

**輸出：** `TWFilter::Report`，各欄位的說明在 [Input and output](#input-and-output)。`ok?` 只要沒有
`:reject` 等級的檢查結果就是 true；`marks` 是只標記、不排除的部分；`reasons` 把排除理由寫成
`"code: detail"` 字串；`to_h` 可以直接轉成 JSON。`keep?` 只是 `examine(...).ok?` 的簡寫，不是另一條判斷路徑。

### 政策

政策是不能修改的值物件，用 `#with` 產生新的。

|                    | `corpus` | `publishable` | `permissive` |
| ------------------ | -------- | ------------- | ------------ |
| 漢字數             | 6–60     | 6–40          | 1–∞          |
| 漢字比例           | ≥ 0.65   | ≥ 0.70        | 0            |
| 用字等級           | ≤ 罕用   | ≤ 常用 4 808  | ≤ 罕用       |
| 有爭議的詞（soft） | 標記     | 排除          | 標記         |
| 外地主題           | 標記     | 排除          | 標記         |
| 標點範圍           | 寬       | 教育部標準    | 寬           |
| 中國繁體字形       | 排除     | 排除          | 排除         |

```ruby
TWFilter::Policy.corpus.with(max_tier: :secondary, han_range: (4..80))
```

### 用法

```ruby
require "twfilter"

# 判斷來源，附上理由
report = TWFilter.examine("请把这个信息转发给同事")
report.ok?                    # => false
report.reasons                # => ["simplified: 请这个转", "unlisted: 请这个转", "mainland: 信息"]
report.findings.map(&:code)   # => [:simplified, :unlisted, :mainland]

# 只標記，留給編輯看
report = TWFilter.examine("這個程式的運行狀況非常穩定")
report.ok?                    # => true
report.marks.map(&:detail)    # => ["運行"]
TWFilter::Checks::Lexicon.taiwan_form("運行")   # => "執行"

# 教學用的門檻
TWFilter.keep?("他每天都會去公園散步運動。", policy: TWFilter::Policy.publishable)  # => true
TWFilter.keep?("饕餮紋飾在青銅器上十分常見。", policy: TWFilter::Policy.publishable)  # => false

# 標點統一成臺灣的標準
TWFilter.normalize("他說“好”...")        # => "他說「好」……"
TWFilter.normalize("馬丁·路德ＰＤＦ")     # => "馬丁‧路德PDF"

# 斷句：。！？…； 會斷句，後面的引號括號跟著前一句，、不斷
TWFilter.sentences("他說：「好。」我走了。")   # => ["他說：「好。」", "我走了。"]

# 用字難度
TWFilter.tier("散步")   # => 0
TWFilter.tier("饕餮")   # => 1

# 整段判斷：一段話要嘛整段收，要嘛整段不收
TWFilter::Block.judge(paragraph_sentences)

# 表格指紋，跟從它算出來的數字一起記下來
TWFilter.provenance
# => {version: "0.2.0", dir: "…/lib/twfilter/data", overlay: nil, tables: 21, digest: "c2d3ca4229d644fb"}
```

### 放進處理流程

先整理標點再斷句，因為刪節號跟破折號的規則會影響句子邊界。先斷句再檢查，因為形狀的門檻是以句子為單位訂的。
先檢查，再去除重複、計數，被排除的資料才不會跑進統計裡。

```text
acquire → normalize → segment → examine → deduplicate → tokenize → count
             │           │         │
       Punctuation   Sentences   Report
```

`Block.judge` 是可以放在斷句跟檢查之間的一步，適合主題前後一致的來源：一個區塊裡只要有一句不通過就整塊不收，
而且整塊要有足夠的臺灣正面證據。網路爬下來的資料適合用，字典不適合。

### 跟現有語料庫的關係

現有的臺灣華語資源都是在收集的時候控制來源，像 TaiwanWaC 收繁體網頁，中研院跟政大的口語語料庫錄臺灣的
說話者。它們都沒有把「這段是不是臺灣華語」做成可以重複使用的判斷，收集時的控制也沒辦法套用到新的文字上。
在已經用 `.tw` 網域跟 `html_lang: zh-TW` 篩過一次的 twngrams 資料上，0.1.0 版還是篩掉了大約 23 %，數字跟
說明在 [Relation to existing corpora](#relation-to-existing-corpora)。

### 評估

評估資料是從官方公開資料重建的，有臺灣原生文字、用 OpenCC 轉換的中國文字，還有香港文字，句子本身不公開，
重建的方法跟程式在 [`tools/benchmark/`](tools/benchmark/)。結論：臺灣原生文字幾乎都會通過；只做字元轉換的
`s2t` 大約有四分之一會被擋下；換成臺灣標準字形的 `s2tw`、連詞彙也一起換的 `s2twp` 幾乎都會通過；沒有粵語
用字的香港文字大多會通過，有粵語用字的幾乎都會被擋下。
各類的句數、通過率跟信賴區間只列在 [Evaluation](#evaluation)，效能數字在 [Performance](#performance)。

### 參考表格

表格放在 `lib/twfilter/data/`，都是純文字，一行一筆，有欄位的用 tab 分隔，跟 gem 一起做版本管理。每個表格
收什麼、不收什麼的規則，還有哪些規則有測試把關，都在 [Reference tables](#reference-tables)。詞彙對照表裡的
出現次數來自一個不公開的臺灣參考語料庫，而那個語料庫本身也被早期版本的標記篩過，所以這些次數不是獨立的
測量。

主題不等於來源。`foreign_topics.txt` 只是主題標籤：臺灣的媒體天天報導中國，裡面有些詞是中華民國的行政用語，
臺北也有很多以中國城市命名的路。所以它在 `corpus` 下只標記，只有在 `publishable` 下才排除，那是編輯上的
決定。

### 調整判斷標準

最好的方式是到公開的資料集提出修正：
[huggingface.co/datasets/taiwan-corpora/twfilter-tables](https://huggingface.co/datasets/taiwan-corpora/twfilter-tables)。
每個 gem 版本都會帶著測試過的那一版表格，修正被接受以後，下一版就會到每個使用者手上，也留得下改了什麼、
為什麼改的紀錄。

表格來源有三種，`provenance` 都會回報。

**內建：** 預設值，跟 gem 一起做版本管理，也是唯一能跟別人的結果直接比較的設定。

**整套替換：** 指定一個放著完整表格的資料夾，像是比 gem 新的資料集。只會讀 `*.txt` 跟 `*.tsv` 檔案。

```ruby
TWFilter::Tables.dir = "path/to/twfilter-tables"   # 或用環境變數 TWFILTER_DATA_DIR
```

**疊加：** 在內建表格上加上自己的修改，用檔名後綴決定動作：`mainland_hard.add.tsv` 加列，
`mainland_hard.remove.tsv` 依整列或第一欄刪列，`mainland_hard.tsv` 整個取代。

```ruby
TWFilter::Tables.overlay = "path/to/house-style"    # 或用環境變數 TWFILTER_OVERLAY_DIR
```

載入的時候會檢查每一列的格式，不合格會丟出 `TWFilter::InvalidTableError`；各表格的格式在
[Influencing the criteria](#influencing-the-criteria)。用自訂表格算出來的數字，請把 `provenance` 一起記下來：
用不同表格篩出來的語料庫不能直接比較，digest 就是用來發現這件事的。

只想放寬或收緊，調政策的門檻就好，不用改表格：

```ruby
lenient = TWFilter::Policy.corpus.with(soft_lexicon_rejects: false, foreign_topics_reject: false)
```

### 開發

```bash
bundle install
bundle exec rake          # 跑測試跟 RBS 驗證
bundle exec rake tables   # 從 tools/input/ 重新產生表格跟 manifest
```

`tools/build_tables.rb` 只讀 `tools/input/`：教育部字表、兩個 OpenCC 字元表，還有凍結的詞彙分級結果。有一個
測試會把表格重建到暫存資料夾，再跟 `lib/twfilter/data/` 逐位元組比對。跑測試不需要 repository 以外的資料，
不用連網路，也不用任何帳號。`tools/` 不會打包進 gem。

### 引用

```bibtex
@software{patin_twfilter,
  title     = {twfilter: Taiwanese Mandarin variety identification},
  author    = {Patin, Den},
  year      = {2026},
  version   = {0.2.0},
  doi       = {10.5281/zenodo.21761465},
  publisher = {Zenodo},
  url       = {https://github.com/taiwan-corpora/twfilter}
}
```

`10.5281/zenodo.21761465` 是概念 DOI，永遠指向最新版；`10.5281/zenodo.24895654` 是 0.2.0 版，`10.5281/zenodo.21761466` 是 0.1.0 版。參考表格另外以
[taiwan-corpora/twfilter-tables](https://huggingface.co/datasets/taiwan-corpora/twfilter-tables) 發布。

由 Den Patin 丁丹旭（<hi@dpat.in>）在臺灣臺北開發與維護。獨立研究者，做語言學跟軟體工程。

### 授權條款

程式碼是 MIT。表格的授權條款依檔案不同，但都可以商業使用，每個表格的來源跟條款在 [NOTICES.md](NOTICES.md)。

任何附帶這個 gem 的產品，都要附上這兩段出處：

```text
數位發展部，CNS11643中文標準交換碼全字庫網站
OpenCC — https://github.com/BYVoid/OpenCC, Apache License 2.0
```

沒有任何表格帶有非商業、相同方式分享或 copyleft 的條件。用這個 gem 得到的判斷跟計數屬於使用者，不是表格的
衍生著作。

\* _Taiwanese Mandarin_ (臺灣華語; BCP 47 `cmn-Hant-TW`) denotes the variety of
Mandarin in general use in Taiwan, as produced by its native and near-native
speakers, together with the lexical, phonological and morphosyntactic properties
that distinguish it from the codified standard of the ROC Ministry of Education
(標準國語, Standard Guoyu) and from PRC Putonghua (普通話). The term follows Her
(2009) and the naming of the Corpus of Contemporary Taiwanese Mandarin
(臺灣華語文語料庫, National Academy for Educational Research); much of the phonetic
literature calls the same variety _Taiwan Mandarin_. It is not 臺灣國語, the
Hokkien-accented sociolect of that variety, nor Taiwanese Hokkien (臺語).
Her, One-Soon 何萬順 (2009). 語言與族群認同：從台灣外省族群的母語與台灣華語談起
[Language and group identity: On Taiwan Mainlanders' mother tongues and Taiwan
Mandarin]. _Language and Linguistics_ 10(2), 375–419.
