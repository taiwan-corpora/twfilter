# twfilter · 臺灣華語文本篩選

[![Gem](https://img.shields.io/gem/v/twfilter)](https://rubygems.org/gems/twfilter)
[![DOI](https://zenodo.org/badge/1320326341.svg)](https://doi.org/10.5281/zenodo.21761465)

Decides whether a span of Chinese text may enter a corpus of Taiwanese Mandarin\* (臺灣華語,
`cmn-Hant-TW`) and reports every criterion that fired. Character inventory comes from the
Ministry of Education standard charts, simplified-script detection from the OpenCC character
tables, and the lexical, erhua, literary-density and positive-evidence checks from tables
published with the code. Ruby gem and Python package with byte-identical output, no runtime
dependencies, no native extensions, no network, deterministic.

判斷一段中文能不能收進臺灣華語語料庫，並列出每一條觸發的規則。用字範圍依據教育部標準字體表，簡體字偵測依據 OpenCC 字元表，詞彙、兒化、文言比例跟正面證據的檢查則依據跟程式一起發布的表格。Ruby gem 跟 Python 套件的輸出逐位元組相同，沒有相依套件、不用原生擴充、不連網路，同樣的輸入永遠得到同樣的結果。

**English** · [中文](#中文)

## English

```ruby
require "twfilter"

TWFilter.keep?("這個政策有沒有經過完整評估？")          # => true
TWFilter.keep?("他的女兒今年考上大學")                  # => true  (女兒 is not erhua)
TWFilter.keep?("行政程序法所定之程序應由主管機關進行")  # => true  (程序 is Taiwanese legal usage)
TWFilter.keep?("请把这个信息转发给同事")                # => false (simplified script)
TWFilter.keep?("請把這個信息轉發給同事")                # => false (lexicon: 信息, Taiwan writes 資訊)
TWFilter.keep?("他站在門裏面等了很久")                  # => false (orthography: 裏, Taiwan writes 裡)
TWFilter.keep?("佢哋唔知道發生咗咩事")                  # => false (written Cantonese)
TWFilter.keep?("這事兒辦得挺漂亮的")                    # => false (erhua: 事兒)
TWFilter.examine("這個視頻的畫質很不錯").marks.map(&:code)            # => [:mainland_soft]
TWFilter.examine("行政院昨天回應了北京的最新聲明").marks.map(&:code)  # => [:foreign_topic]
```

**Scope.** The checks judge script, orthography and lexicon, not the origin of a text. A
sentence written anywhere passes when it uses Taiwan's standard characters and none of the
listed markers; mainland text converted to traditional characters by OpenCC `s2twp` passes the
`corpus` policy at 99.58 % ([Evaluation](#evaluation)). Origin comes from provenance, which
[twpipeline](https://github.com/taiwan-corpora/twpipeline) enforces through the publishing host
before any sentence reaches these checks. twfilter does not segment words, tag parts of speech,
identify the language (it assumes Han-script input), convert scripts or judge grammaticality.

### Checks and their sources

Checks run in this order on the Unicode NFC form of the input; every finding is reported, none
short-circuits.

| check      | codes                                                                             | what it tests                                                                                                                                                                         | source                                                                                                                                                      | terms                 |
| ---------- | --------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- |
| `Shape`    | `empty` `no_han` `too_short` `too_long` `low_han_ratio` `junk_characters` `latin` | Han count and Han ratio against the policy; characters outside Han, Latin, Bopomofo and the punctuation inventory                                                                     | punctuation inventory of 教育部《重訂標點符號手冊》; thresholds own                                                                                         | MIT                   |
| `Script`   | `simplified` `converted_orthography` `unlisted` `above_tier`                      | simplified-only characters; 14 mainland traditional variants (裏 着 衞 爲 説 …); membership and tier in the three charts                                                              | 教育部《常用國字標準字體表》4 808,《次常用國字標準字體表》6 343,《罕用字體表》18 374, obtained via 全字庫 CNS 11643; OpenCC `STCharacters` ∖ `TSCharacters` | OGDL v1.0; Apache-2.0 |
| `Lexicon`  | `mainland` `mainland_soft` `cantonese` `regional` `foreign_topic`                 | 144 rejecting and 43 marking mainland–Taiwan pairs, 20 collision masks; 17 written-Cantonese characters; 19 Hong Kong and Singapore forms; 80 non-Taiwanese toponyms and institutions | candidate pairs from OpenCC `TWPhrases`, graded by attestation; other tables own                                                                            | Apache-2.0; MIT       |
| `Erhua`    | `erhua`                                                                           | 玩兒 事兒 點兒, unless 兒 opens a root (兒童, 15 such roots)                                                                                                                          | own                                                                                                                                                         | MIT                   |
| `Wenyan`   | `literary_density`                                                                | density of 4 literary particles above 0.05, from 8 Han characters and 2 hits                                                                                                          | own                                                                                                                                                         | MIT                   |
| `Evidence` | (a count, never a finding)                                                        | 144 curated terms, of which 71 count at the default threshold: those that OpenCC `s2twp` does not introduce and that are ≥ 3 times as frequent in Taiwanese as in mainland text       | own; counts over HPLT 3.0                                                                                                                                   | MIT                   |

`normalize` maps punctuation to the inventory of 教育部《重訂標點符號手冊》 (quotation marks to
「」『』, ellipsis to ……, dash to ──, interpunct to ‧, fullwidth Latin and digits to ASCII).
`sentences` splits after a run of 。！？…‼⁉ or ； with its closing brackets; 、 does not split.

A rejecting lexical pair needed an unattested mainland form and a Taiwan form attested at
least three times in a Taiwanese reference corpus; a marking pair needed the Taiwan form to
dominate or the opposition to be ambiguous. The reference corpus is not distributed and was
itself filtered with these markers, so the counts in columns 3 and 4 of the pair tables are not
an independent measurement. Every lexical marker is a substring match; a marker inside a longer
attested string (博客來, 數字段票, 洪水平原) is suppressed by a mask in
`mainland_exceptions.tsv`. A marker of subject matter is not a marker of origin, so
`foreign_topic` marks under `corpus` and rejects only under `publishable`, and an address
suffix suppresses it (臺北市南京東路 is a street).

### Positive evidence

`taiwan_evidence.tsv` lists 144 curated terms: 66 ROC institutions and Taiwanese places, 51
Taiwan forms of lexical oppositions, 7 sentence-final particles and 20 Southern Min substrate
constructions (有 + V counts only outside negation, 蛤 only apart from another Han character).
A term counts as evidence only if both hold:

1. OpenCC `s2twp` does not introduce it: its rate in converted mainland text is below 2 times
   the rate of its simplified form in the original mainland text. 33 terms fail, 31 of them
   OpenCC `TWPhrases` outputs (軟體, 網路, 資訊, …);
2. its rate in Taiwanese text is at least `evidence_dominance` times the rate of its simplified
   form in the original mainland text.

Rates are per 1 000 sentences, with 0.001 added to both before dividing. The counts come from
HPLT 3.0 on the half of sites whose CRC-32 is even, after twpipeline 0.2.0's stages without a
domain gate: Taiwanese `cmn_Hant` on `.tw` hosts (4 004 531 sentences), mainland `cmn_Hans` on
`.cn` hosts (1 052 343) and the same converted by OpenCC 1.4.2 `s2twp` (1 051 879). The table
ships every count and both ratios, so the selection can be checked line by line.

Share of sentences kept by twpipeline 1.0.0's stages 01–09 without a domain gate, evidence
counted sentence by sentence, on the held-out half of sites (CRC-32 odd):

| `evidence_dominance` | terms |  Taiwan | converted China | converted Taiwan-hosted Simplified | China Traditional |   Macau |
| -------------------- | ----: | ------: | --------------: | ---------------------------------: | ----------------: | ------: |
| none (all 144 terms) |   144 | 22.41 % |         31.52 % |                            33.06 % |            1.01 % | 20.47 % |
| 2.0                  |    91 | 16.87 % |          3.55 % |                            10.60 % |            0.41 % | 13.98 % |
| 3.0, the default     |    71 | 15.02 % |          1.72 % |                             6.89 % |            0.36 % | 11.96 % |

3.0 is the precision point: take it when converted text in the corpus costs more than lost
Taiwanese text, as in training data and frequency counts. 2.0 is the recall point: it keeps 12 %
more Taiwanese text and lets through twice as much converted text; take it when a later step
removes converted text. Runs: Taiwan is `cmn_Hant` on `.tw` hosts; converted China is
`cmn_Hans` on the `.cn` hosts of one shard, 1 host in 20, converted by `s2twp`; converted
Taiwan-hosted Simplified is `cmn_Hans` on `.tw` hosts, converted likewise; China Traditional is
`cmn_Hant` on `.cn` hosts, 1 host in 10; Macau is `cmn_Hant` on `.mo` hosts. The all-terms row
comes from a run on the same sources that counted each block over its joined text; on the 2.0 and
3.0 rows, that count and the per-sentence count differ by at most 0.01 percentage point.

Evidence lists cannot replace provenance. Topic words (Taiwanese place names, 機車, 便當, even
喔) are as frequent in Hong Kong, Malaysian and Singaporean text about Taiwan as in Taiwanese
text, and converted mainland text still passes at 1.72 %.

### Install and use

```ruby
gem "twfilter"            # Ruby 3.4 or later
```

```bash
pip install twfilter       # Python 3.14 or later
```

```ruby
require "twfilter"

report = TWFilter.examine("请把这个信息转发给同事")
report.ok?                          # => false
report.reasons                      # => ["simplified: 请这个转", "unlisted: 请这个转", "mainland: 信息"]
TWFilter::Checks::Lexicon.taiwan_form("運行")                                     # => "執行"
TWFilter.keep?("饕餮紋飾在青銅器上十分常見。", policy: TWFilter::Policy.publishable)  # => false
TWFilter.normalize("他說“好”...")                  # => "他說「好」……"
TWFilter.sentences("他說：「好。」我走了。")       # => ["他說：「好。」", "我走了。"]
TWFilter.tier("散步")                               # => 0
window = ["我們搭捷運去高雄的駁二。"] * 9
TWFilter::Block.judge(window).length                         # => 9
TWFilter::Block.judge(window + ["这是大陆的政策说明。"])     # => []
TWFilter::Evidence.hits("這是臺灣的政策說明。")                  # => []
TWFilter::Evidence.hits("這是臺灣的政策說明。", dominance: 2.0)  # => ["臺灣"]
TWFilter.provenance[:digest]                        # => "945e46e2c4042173"
```

```python
import twfilter

twfilter.examine("請把這個信息轉發給同事").reasons  # ['mainland: 信息']
twfilter.keep("這個政策有沒有經過完整評估？")  # True
```

The Python API follows the gem one to one: `keep?` is `keep`, `ok?` is `ok`, `Policy#with` is
`Policy.with_`, `Tables.dir` is `Tables.directory`, and symbols are strings. See
[`python/README.md`](python/README.md).

Order in a pipeline: `normalize` → `sentences` → `examine` → deduplicate → count. The ellipsis
and dash rules change sentence boundaries, and the shape thresholds are defined on sentences.
`Block.judge` judges a window of sentences from one document as a unit (300 per window in
`Block.each_kept`): it returns `[]` unless every member passes and the window holds at least 1
piece of positive evidence per 100 sentences, counted sentence by sentence.

### Report and policies

| `Report` member    | meaning                                                                           |
| ------------------ | --------------------------------------------------------------------------------- |
| `ok?`              | true iff no finding has severity `:reject`                                        |
| `findings`         | every criterion that fired, in check order: `{check, code, severity, detail}`     |
| `rejects`, `marks` | the two severity partitions of `findings`                                         |
| `tier`             | highest chart reached: 0 常用, 1 次常用, 2 罕用, `nil` if a character is unlisted |
| `han`, `evidence`  | Han character count; count of pieces of positive evidence at the policy threshold |
| `reasons`, `to_h`  | `rejects` as `"code: detail"` strings; plain JSON-serializable data               |

Input is any object responding to `to_s`, as UTF-8; another encoding raises
`Encoding::CompatibilityError`. Empty, Latin-only and punctuation-only input is reported as a
finding, not raised. `Report#text` and every detail quote the caller's own spelling. Codes are
stable across releases; severity depends on the policy.

|                       | `corpus` | `publishable` | `permissive` |
| --------------------- | -------- | ------------- | ------------ |
| Han count             | 6–60     | 6–40          | 1–∞          |
| Han ratio             | ≥ 0.65   | ≥ 0.70        | 0            |
| character tier        | ≤ 罕用   | ≤ 常用        | ≤ 罕用       |
| `mainland_soft`       | mark     | reject        | mark         |
| `foreign_topic`       | mark     | reject        | mark         |
| punctuation inventory | wide     | MOE strict    | wide         |
| converted orthography | reject   | reject        | reject       |
| `evidence_dominance`  | 3.0      | 3.0           | 3.0          |

Policies are immutable; derive with
`TWFilter::Policy.corpus.with(max_tier: :secondary, han_range: 4..80)`. `evidence_dominance`
below 1.0 raises `ArgumentError`. The 常用 tier is the 4 808 characters of the chart plus 13
admitted characters (12 dictionary headwords outside every chart, and 〇).

### Verification

| what                                 | result                                                                                                                                                                      |
| ------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RSpec, Ruby 3.4 and 4.0              | 262 examples, 0 failures; no Ruby warning under `-w -W:performance -W:strict_unused_block`                                                                                  |
| pytest, Python 3.14 and 3.15         | 349 tests, 0 failures (one compares Unicode tables and is skipped on 3.14); mypy and pyright strict                                                                         |
| coverage of `lib/` (Ruby `Coverage`) | lines 100 %, branches 98.0 % (146 of 149); the 3 left are unreachable                                                                                                       |
| coverage of the Python package       | lines 98.7 %, branches 95.8 % (297 of 310)                                                                                                                                  |
| mutation score (mutant 0.17.1)       | 97.24 %: 4 230 of 4 350 mutants killed, each subject against the whole suite, no timeouts                                                                                   |
| conformance fixture                  | 25 770 cases (every string literal in `spec/`, every table row in carrier sentences, fuzzed and Unicode edge cases); the Python output equals the gem's byte for byte       |
| full evaluation set                  | 515 306 rows under the three policies, plus `normalize`, `sentences` and `tier`, and 1 722 `Block` windows: Ruby and Python identical byte for byte                         |
| tables                               | `tools/build_tables.rb` rebuilds all 18 tables from `tools/input/` byte for byte (a spec); `MANIFEST.json` holds row count and SHA-256 per table                            |
| evidence counts                      | `tools/evidence/count.py` reproduces the counts behind the operating points for all 144 terms; the selection is 71 terms at 3.0 and 91 at 2.0, the lists that were measured |
| table digest                         | `945e46e2c4042173` for the bundled tables, reported by `provenance` in both languages                                                                                       |
| packages                             | two builds each of the gem, the wheel and the sdist are byte-identical                                                                                                      |

```bash
bundle exec rspec && bundle exec rbs -I sig validate
(cd python && uv sync --locked && uv run pytest && uv run mypy && uv run pyright)
ruby tools/conformance/cases.rb --check            # fixture is current
python3 tools/sync_python_package.py --check       # Python tables equal the gem's
uv run tools/dataset_tables.py --check DATASET_DIR  # dataset checkout: tables and Parquet files agree
ruby -Ilib -rtwfilter -e 'puts TWFilter.provenance[:digest]'
ruby tools/conformance/dump.rb rows pool_all.jsonl rb.jsonl
(cd python && uv run python ../tools/conformance/dump.py rows ../pool_all.jsonl ../py.jsonl)
cmp rb.jsonl py.jsonl                              # likewise with the blocks mode
uv run --with coverage coverage run --branch -m pytest && uv run --with coverage coverage report --include='src/*'   # in python/
mutant run --usage opensource --integration rspec --include lib --require twfilter -- 'TWFilter*'
```

`pool_all.jsonl` is the evaluation set rebuilt by `tools/benchmark/` (below). Ruby coverage is
`Coverage.start(lines: true, branches: true)` loaded before `rspec`. For the mutation score, every
example is selected for every subject: the run adds `mutant_expression` metadata naming all
`TWFilter` modules to each example (mutant and mutant-rspec 0.17.1 in the Gemfile).

### Evaluation

515 306 sentences of 6–60 Han characters, split into dev and test parts by a hash of each
sentence and rebuilt from official releases by the scripts in
[`tools/benchmark/`](tools/benchmark/); `sources_manifest.json` records each file's URL,
terms, retrieval date and SHA-256. The sentences are not distributed.

| class     | sources                                                                                                                     | sentences |
| --------- | --------------------------------------------------------------------------------------------------------------------------- | --------: |
| native    | Common Voice zh-TW sentences (CC0), 全國法規資料庫 statutes, New Taipei City press releases (OGDL v1, Copyright Act art. 9) |   367 929 |
| converted | 44 468 Common Voice zh-CN sentences converted by OpenCC 1.4.2 as `s2t`, `s2tw`, `s2twp`                                     |   133 399 |
| Hong Kong | Common Voice zh-HK sentences                                                                                                |    13 978 |

Acceptance on the test part under `corpus`, shape checks excluded, with 95 % Wilson intervals
(Wilson 1927, [doi:10.1080/01621459.1927.10502953](https://doi.org/10.1080/01621459.1927.10502953)):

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

The converted sentences are mostly Wikipedia text and the native ones mostly statutes and
press releases, so a string that separates the classes may separate topics.

### Comparison

No published library decides membership in Taiwanese Mandarin. Two substitutes are common:
script identification, and checking that OpenCC leaves a text unchanged. On eight sentences
written for this comparison (true = accepted):

| sentence                             | Taiwanese Mandarin | twfilter `corpus` | hanzidentifier `is_traditional` | OpenCC `s2twp` unchanged | OpenCC `t2tw` unchanged |
| ------------------------------------ | :----------------: | :---------------: | :-----------------------------: | :----------------------: | :---------------------: |
| 這個政策有沒有經過完整評估？         |        yes         |       true        |              true               |           true           |          true           |
| 他的女兒今年考上大學                 |        yes         |       true        |              true               |           true           |          true           |
| 行政程序法所定之程序應由主管機關進行 |        yes         |       true        |              true               |   false (程序 → 程式)    |          true           |
| 请把这个信息转发给同事               |         no         |       false       |              false              |          false           |          true           |
| 請把這個信息轉發給同事               |         no         |       false       |              true               |          false           |          true           |
| 他站在門裏面等了很久                 |         no         |       false       |              true               |          false           |          false          |
| 佢哋唔知道發生咗咩事                 |         no         |       false       |              true               |           true           |          true           |
| 這事兒辦得挺漂亮的                   |         no         |       false       |              true               |           true           |          true           |
| agreement with the second column     |                    |      **8/8**      |               4/8               |           5/8            |           4/8           |

Script identification sees only the simplified sentence. OpenCC round trips see what its phrase
tables list, miss written Cantonese and erhua, and reject 程序, which Taiwan's statutes use. The
sentences illustrate what each method examines; they are not a sample. With hanzidentifier 1.3.0
and OpenCC 1.4.2:

```bash
printf '%s\n' 這個政策有沒有經過完整評估？ 他的女兒今年考上大學 行政程序法所定之程序應由主管機關進行 请把这个信息转发给同事 請把這個信息轉發給同事 他站在門裏面等了很久 佢哋唔知道發生咗咩事 這事兒辦得挺漂亮的 > s.txt
ruby -rtwfilter -e 'File.foreach("s.txt", chomp: true) { |s| p TWFilter.keep?(s) }'
uv run --no-project --with hanzidentifier==1.3.0 python -c 'import hanzidentifier as h; [print(h.is_traditional(s.strip())) for s in open("s.txt")]'
for c in s2twp t2tw; do opencc -c $c -i s.txt -o $c.txt; paste s.txt $c.txt | while IFS=$'\t' read -r a b; do [ "$a" = "$b" ] && echo true || echo false; done; done
```

### Performance

`examine` under `corpus` on all 515 306 sentences of the evaluation set (16.1 M characters,
45.7 MB of UTF-8, 31.2 characters per sentence), one process, tables loaded and 1 000
sentences of warm-up before timing, median of 5 interleaved runs. Apple M5 Max (12 performance
cores), 128 GB, macOS 27.2.1; 1-minute load average 1.8–16.6 from other jobs during the runs.

| implementation           | sentences/s, median (range) | MB/s | 10⁷ sentences |
| ------------------------ | --------------------------: | ---: | ------------: |
| Ruby 4.0.10, YJIT        |      12 946 (12 596–13 333) | 1.15 |         772 s |
| Ruby 4.0.10, interpreter |       11 222 (8 646–11 621) | 0.99 |         891 s |
| CPython 3.14.10          |      66 397 (63 388–67 177) | 5.88 |         151 s |
| CPython 3.15.3           |      63 695 (60 476–64 524) | 5.64 |         157 s |

Every run keeps the same 447 397 sentences. CPython 3.14 is 5.1 times as fast as Ruby with
YJIT. Cost is linear in input length: each check is one pass of precompiled union patterns or
set lookups over the span. The tables load once, on first use (resident set 16.5 MB above a
bare interpreter in Ruby, 17.7 MB in Python), and every entry point is a pure function of its
input, so the work parallelizes across processes without coordination.

```bash
ruby --yjit tools/conformance/throughput.rb pool_all.jsonl 515306
PYTHONPATH=python/src python3.15 tools/conformance/throughput.py pool_all.jsonl 515306
```

### Limits

| limit                                                                                                        | measured                                               |
| ------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------ |
| OpenCC-converted mainland text passes `corpus`                                                               | `s2tw` 98.53 %, `s2twp` 99.58 % (native 98.84–99.96 %) |
| Hong Kong text without Cantonese characters passes `corpus`                                                  | 89.57 %                                                |
| native press releases rejected under `corpus`                                                                | 1.16 %                                                 |
| colloquial mainland text (這兒, 那兒, 哪兒) is not in the evaluation set; the erhua list holds 3 forms       | not measured                                           |
| converted mainland text kept by a block pipeline at the default threshold (twpipeline 1.0.0, held-out sites) | 1.72 % (Taiwan 15.02 %)                                |
| Macau traditional text kept likewise                                                                         | 11.96 %                                                |
| evidence terms match as substrings: 台中 fires inside 平台中                                                 | not measured                                           |

### Reference tables

`lib/twfilter/data/`: UTF-8 plain text, one record per line, tab-separated fields, versioned
with the code. The rules marked ✓ are enforced against the shipped rows by
`spec/twfilter/membership_spec.rb`.

| table                           |                   rows | a row is admitted iff                                                                                                                                                                                                                                     |   enforced   |
| ------------------------------- | ---------------------: | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :----------: |
| `moe_common/secondary/rare.txt` | 4 808 / 6 343 / 18 374 | the chart lists the character (`moe_rare.txt` also holds the NFC form of 18 chart characters)                                                                                                                                                             |              |
| `moe_exception.txt`             |                     12 | the character is a dictionary headword outside all three charts                                                                                                                                                                                           |              |
| `admitted_uncharted.txt`        |                      1 | the character is in no chart and Taiwanese writing uses it: 〇                                                                                                                                                                                            | ✓ chart part |
| `simplified_only.txt`           |                  3 785 | OpenCC `STCharacters` maps it and `TSCharacters` does not, less the 16 forms below                                                                                                                                                                        |              |
| `variants_used_in_taiwan.txt`   |                     16 | the form looks simplified but is in a chart                                                                                                                                                                                                               |      ✓       |
| `converted_orthography.txt`     |                     14 | the form is in no chart and Taiwan standardizes another form                                                                                                                                                                                              | ✓ chart part |
| `mainland_hard.tsv`             |                    144 | the mainland form is unattested and the Taiwan form occurs ≥ 3 times                                                                                                                                                                                      |      ✓       |
| `mainland_soft.tsv`             |                     43 | the pair is a real opposition and the Taiwan form occurs ≥ 3 times                                                                                                                                                                                        |      ✓       |
| `mainland_exceptions.tsv`       |                     20 | the head term is a detector and every mask contains it                                                                                                                                                                                                    |      ✓       |
| `regional_hard.tsv`             |                     19 | the form is unattested and its Taiwan counterpart occurs ≥ 3 times                                                                                                                                                                                        |      ✓       |
| `cantonese.txt`                 |                     17 | the character is written Cantonese and not in the 常用 chart                                                                                                                                                                                              | ✓ chart part |
| `foreign_topics.txt`            |                     80 | the name denotes a non-Taiwanese place or institution                                                                                                                                                                                                     |              |
| `erhua.txt`                     |                      3 | the form is erhua and occurs as erhua in at most one native sentence of the evaluation set                                                                                                                                                                | ✓ form shape |
| `erhua_headed.txt`              |                     15 | 兒 opens a word in which it is the root                                                                                                                                                                                                                   | ✓ form shape |
| `wenyan.txt`                    |                      4 | the particle is literary                                                                                                                                                                                                                                  |              |
| `taiwan_evidence.tsv`           |                    144 | an ROC institution or Taiwanese place; a Taiwan form of a lexical opposition; the Taiwan spelling of a particle (✓ one character); a Southern Min substrate construction. The ratios follow from the counts, the introduced flag from the converter ratio |   ✓ ratios   |

Subject matter is not evidence, so Taiwanese food names are not in the evidence table;
A-not-A questions (好不好) are pan-Mandarin and are not evidence either.

### Custom tables

`provenance` reports which tables are in use; record it with any measurement, since two corpora
filtered with different tables are not comparable.

```ruby
require "twfilter"
require "tmpdir"

overlay = Dir.mktmpdir
File.write(File.join(overlay, "mainland_soft.remove.tsv"), "視頻\n")
TWFilter::Tables.overlay = overlay
TWFilter.examine("這個視頻的畫質很不錯").marks   # => []
TWFilter.provenance[:digest]                    # => "5fbb8085a314c23b"
```

`TWFilter::Tables.dir` (or `TWFILTER_DATA_DIR`) replaces the whole set with a directory such as
a checkout of the dataset; `TWFilter::Tables.overlay` (or `TWFILTER_OVERLAY_DIR`) applies
changes to the bundled set. In an overlay, `mainland_hard.add.tsv` appends rows,
`mainland_hard.remove.tsv` removes rows matched on the full row or its first field, and
`mainland_hard.tsv` replaces the table. Rows are validated on load (`:chars` one Han character,
`:pairs` two or more tab-separated fields, `:terms` one term, `:evidence` 12 fields with a
`yes`/`no` flag and a decimal dominance); a violation raises `TWFilter::InvalidTableError`.
The tables are also published as the dataset
[taiwan-corpora/twfilter-tables](https://huggingface.co/datasets/taiwan-corpora/twfilter-tables),
where corrections are proposed; each release ships the tables it was tested with.

### Development

```bash
bundle exec rake          # specs and RBS validation
uv run tools/evidence/count.py --taiwan TW.jsonl --mainland CN.jsonl --converted CN_S2TWP.jsonl
bundle exec rake tables   # regenerate the tables and MANIFEST.json from tools/input/
ruby tools/conformance/cases.rb          # regenerate the Python conformance fixture
python3 tools/sync_python_package.py     # copy the tables and legal files into python/
```

Specs need no data outside the repository, no network and no credentials. `tools/` is not part
of either package.

### Citation

```bibtex
@software{patin_twfilter,
  title     = {twfilter: Taiwanese Mandarin text filter},
  author    = {Patin, Den},
  year      = {2026},
  doi       = {10.5281/zenodo.21761465},
  publisher = {Zenodo},
  url       = {https://github.com/taiwan-corpora/twfilter}
}
```

`10.5281/zenodo.21761465` is the concept DOI and resolves to the latest release; release DOIs
are listed in `CITATION.cff`.

Developed and maintained in Taipei, Taiwan, by Den Patin 丁丹旭 (<hi@dpat.in>), independent
researcher, linguist and software engineer.

### License

`MIT AND Apache-2.0 AND OGDL-Taiwan-1.0`. The code is MIT: it may be used anywhere,
commercially or not, as long as the license, the authorship and a reference are kept. The
tables carry the terms of their sources; [NOTICES.md](NOTICES.md) gives them per table.

| source                                                                 | terms           | tables                                                                                       | redistributed                                                        |
| ---------------------------------------------------------------------- | --------------- | -------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| 教育部 常用 / 次常用 / 罕用 charts, from 全字庫 CNS 11643 (數位發展部) | OGDL v1.0       | `moe_common.txt`, `moe_secondary.txt`, `moe_rare.txt`                                        | yes, adapted                                                         |
| OpenCC `STCharacters`, `TSCharacters`; `TWPhrases` candidate pairs     | Apache-2.0      | `simplified_only.txt` (set difference); `mainland_hard.tsv`, `mainland_soft.tsv` (selection) | modified; the two character tables unmodified in `tools/input/` only |
| headwords of the 教育部 dictionaries                                   | CC BY-ND 3.0 TW | `moe_exception.txt`: an inventory of 12 characters, no dictionary text                       | the inventory only                                                   |
| own work; counts over HPLT 3.0 sentences                               | MIT             | every other table; `taiwan_evidence.tsv` holds terms and counts, no text                     | yes                                                                  |

Anything shipping the gem or the Python package must reproduce two attribution strings:

```text
數位發展部，CNS11643中文標準交換碼全字庫網站
OpenCC — https://github.com/BYVoid/OpenCC, Apache License 2.0
```

No table carries a NonCommercial, ShareAlike or copyleft term. Verdicts and counts produced by
twfilter are the caller's, not derivatives of the tables.

## 中文

```ruby
require "twfilter"

TWFilter.keep?("這個政策有沒有經過完整評估？")          # => true
TWFilter.keep?("他的女兒今年考上大學")                  # => true （女兒不是兒化）
TWFilter.keep?("行政程序法所定之程序應由主管機關進行")  # => true （程序是臺灣的法律用語）
TWFilter.keep?("请把这个信息转发给同事")                # => false（簡體字）
TWFilter.keep?("請把這個信息轉發給同事")                # => false（詞彙：信息，臺灣寫資訊）
TWFilter.keep?("他站在門裏面等了很久")                  # => false（字形：裏，臺灣寫裡）
TWFilter.keep?("佢哋唔知道發生咗咩事")                  # => false（粵語書面語）
TWFilter.keep?("這事兒辦得挺漂亮的")                    # => false（兒化：事兒）
TWFilter.examine("這個視頻的畫質很不錯").marks.map(&:code)            # => [:mainland_soft]
TWFilter.examine("行政院昨天回應了北京的最新聲明").marks.map(&:code)  # => [:foreign_topic]
```

**範圍。** 這些檢查看的是字體、字形跟詞彙，不是文字的來源。不管在哪裡寫的句子，只要用臺灣的標準字形、沒有用到列出的標記，就會通過；用 OpenCC `s2twp` 轉成繁體的中國文字，在 `corpus` 政策下有 99.58 % 會通過（見[評估](#評估)）。來源要看出處：[twpipeline](https://github.com/taiwan-corpora/twpipeline) 在句子進到這些檢查之前，就先依發布的網站把關。twfilter 不做斷詞、詞性標記、語言辨識（假設輸入是漢字文本）、簡繁轉換，也不判斷合不合文法。

### 檢查項目跟依據

檢查依下表的順序，在輸入的 Unicode NFC 形式上執行；每一條觸發的規則都會回報，不會因為前一項不通過就停下來。

| 檢查       | 代碼                                                                              | 檢查內容                                                                                                             | 依據                                                                                                                                                          | 條款                  |
| ---------- | --------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- |
| `Shape`    | `empty` `no_han` `too_short` `too_long` `low_han_ratio` `junk_characters` `latin` | 漢字數跟漢字比例是否符合政策；有沒有漢字、拉丁字母、注音符號跟標點範圍以外的字元                                     | 教育部《重訂標點符號手冊》的標點範圍；門檻自訂                                                                                                                | MIT                   |
| `Script`   | `simplified` `converted_orthography` `unlisted` `above_tier`                      | 只出現在簡體的字；14 個中國的繁體字形（裏 着 衞 爲 説 …）；字是否在三個字表裡、屬於哪一級                            | 教育部《常用國字標準字體表》4 808 字、《次常用國字標準字體表》6 343 字、《罕用字體表》18 374 字，取自全字庫 CNS 11643；OpenCC `STCharacters` ∖ `TSCharacters` | OGDL v1.0；Apache-2.0 |
| `Lexicon`  | `mainland` `mainland_soft` `cantonese` `regional` `foreign_topic`                 | 144 組排除、43 組標記的中國–臺灣詞對，20 條碰撞例外；17 個粵語用字；19 個港星用語；80 個臺灣以外的地名跟機構         | 詞對候選取自 OpenCC `TWPhrases`，依實際出現次數分級；其他表格自訂                                                                                             | Apache-2.0；MIT       |
| `Erhua`    | `erhua`                                                                           | 玩兒、事兒、點兒，兒是詞根開頭時不算（兒童等 15 個）                                                                 | 自訂                                                                                                                                                          | MIT                   |
| `Wenyan`   | `literary_density`                                                                | 4 個文言虛詞的比例超過 0.05，漢字至少 8 個、出現至少 2 次才算                                                        | 自訂                                                                                                                                                          | MIT                   |
| `Evidence` | （只計數，不產生檢查結果）                                                        | 144 個整理過的詞語，預設門檻下其中 71 個算數：OpenCC `s2twp` 不會轉出來，而且在臺灣文字裡的頻率至少是中國文字的 3 倍 | 自訂；次數取自 HPLT 3.0                                                                                                                                       | MIT                   |

`normalize` 把標點統一成教育部《重訂標點符號手冊》的範圍（引號改成「」『』、刪節號改成……、破折號改成──、間隔號改成‧、全形英數字改成 ASCII）。`sentences` 在連續的「。！？…‼⁉」或「；」後面斷句，後面的右括號跟引號留在前一句；「、」不斷句。

排除用的詞對，條件是中國用語在臺灣參考語料庫裡沒有出現，臺灣用語至少出現 3 次；標記用的詞對，條件是臺灣用語佔優勢，或兩者的對立不明確。這個參考語料庫不公開，而且本身就用這些標記篩過，所以詞對表第 3、4 欄的次數不是獨立的測量。詞彙標記都是子字串比對；標記出現在已知的較長詞語裡（博客來、數字段票、洪水平原）時，會被 `mainland_exceptions.tsv` 裡的例外蓋掉。談到什麼主題不等於來源，所以 `foreign_topic` 在 `corpus` 下只標記，只有在 `publishable` 下才排除；後面接地址也不算（臺北市南京東路是一條路）。

### 正面證據

`taiwan_evidence.tsv` 列了 144 個整理過的詞語：66 個中華民國的機構跟臺灣的地名、51 個兩岸對立詞的臺灣說法、7 個句尾語氣詞、20 個閩南語底層的句式（「有 + 動詞」前面沒有否定才算，「蛤」前後沒有接漢字才算）。一個詞要同時符合兩個條件才算正面證據：

1. OpenCC `s2twp` 不會把它轉出來：它在轉換後的中國文字裡的頻率，低於它的簡體寫法在原本中國文字裡頻率的 2 倍。有 33 個詞不符合，其中 31 個是 OpenCC `TWPhrases` 的轉換結果（軟體、網路、資訊……）；
2. 它在臺灣文字裡的頻率，至少是它的簡體寫法在原本中國文字裡頻率的 `evidence_dominance` 倍。

頻率以每 1 000 句計，相除之前兩邊都加 0.001。次數取自 HPLT 3.0 裡網站 CRC-32 為偶數的那一半，經過 twpipeline 0.2.0 各個階段、不設網域把關：臺灣是 `.tw` 主機的 `cmn_Hant`（4 004 531 句），中國是 `.cn` 主機的 `cmn_Hans`（1 052 343 句），轉換是同一批文字用 OpenCC 1.4.2 `s2twp` 轉過（1 051 879 句）。表格附上全部次數跟兩個比值，每個詞選不選都可以逐行核對。

在保留下來的那一半網站（CRC-32 為奇數）上，經過 twpipeline 1.0.0 第 01 到 09 階段、不設網域把關、證據一句一句算，收下的句子比例：144 個詞全用時，臺灣 22.41 %、轉換過的中國文字 31.52 %；2.0 用 91 個詞，16.87 % 跟 3.55 %；預設的 3.0 用 71 個詞，15.02 % 跟 1.72 %（144 個詞全用的那一列取自同一批來源的另一次執行，是把整個區塊接起來算的；2.0 跟 3.0 兩列，兩種算法的差距最多 0.01 個百分點；各類網站的完整數字見 [Positive evidence](#positive-evidence)）。3.0 重精確率：語料裡混進轉換文字的代價比少收臺灣文字高的時候用，像是訓練資料跟詞頻統計。2.0 重召回率：臺灣文字多收 12 %，轉換文字也多一倍；後面還有步驟會濾掉轉換文字的時候用。

詞表沒辦法取代來源判斷。主題詞（臺灣地名、機車、便當，連「喔」也是）在香港、馬來西亞跟新加坡談臺灣的文字裡，跟在臺灣文字裡一樣常見；轉換過的中國文字在預設門檻下還是有 1.72 % 會通過。

### 安裝跟用法

```ruby
gem "twfilter"            # Ruby 3.4 以上
```

```bash
pip install twfilter       # Python 3.14 以上
```

```ruby
require "twfilter"

report = TWFilter.examine("请把这个信息转发给同事")
report.ok?                          # => false
report.reasons                      # => ["simplified: 请这个转", "unlisted: 请这个转", "mainland: 信息"]
TWFilter::Checks::Lexicon.taiwan_form("運行")                                     # => "執行"
TWFilter.keep?("饕餮紋飾在青銅器上十分常見。", policy: TWFilter::Policy.publishable)  # => false
TWFilter.normalize("他說“好”...")                  # => "他說「好」……"
TWFilter.sentences("他說：「好。」我走了。")       # => ["他說：「好。」", "我走了。"]
TWFilter.tier("散步")                               # => 0
window = ["我們搭捷運去高雄的駁二。"] * 9
TWFilter::Block.judge(window).length                         # => 9
TWFilter::Block.judge(window + ["这是大陆的政策说明。"])     # => []
TWFilter::Evidence.hits("這是臺灣的政策說明。")                  # => []
TWFilter::Evidence.hits("這是臺灣的政策說明。", dominance: 2.0)  # => ["臺灣"]
TWFilter.provenance[:digest]                        # => "945e46e2c4042173"
```

```python
import twfilter

twfilter.examine("請把這個信息轉發給同事").reasons  # ['mainland: 信息']
twfilter.keep("這個政策有沒有經過完整評估？")  # True
```

Python 的 API 跟 gem 一一對應：`keep?` 寫成 `keep`，`ok?` 寫成 `ok`，`Policy#with` 寫成 `Policy.with_`，`Tables.dir` 寫成 `Tables.directory`，symbol 都改成字串。詳見 [`python/README.md`](python/README.md)。

放進處理流程的順序：`normalize` → `sentences` → `examine` → 去除重複 → 計數。刪節號跟破折號的規則會影響句子邊界，形狀的門檻又是以句子為單位訂的。`Block.judge` 把同一份文件裡的一組句子當成一個單位判斷（`Block.each_kept` 每組 300 句）：只要有一句不通過，或整組每 100 句不到 1 個臺灣正面證據（逐句計算再加總），就回傳 `[]`。

### 結果跟政策

| `Report` 成員      | 意思                                                               |
| ------------------ | ------------------------------------------------------------------ |
| `ok?`              | 沒有任何 `:reject` 等級的檢查結果時為 true                         |
| `findings`         | 依檢查順序列出每一條觸發的規則：`{check, code, severity, detail}`  |
| `rejects`、`marks` | `findings` 依等級分成的兩部分                                      |
| `tier`             | 用到的最高字表：0 常用、1 次常用、2 罕用，有字不在字表裡時為 `nil` |
| `han`、`evidence`  | 漢字數；在政策門檻下的臺灣正面證據數量                             |
| `reasons`、`to_h`  | 把 `rejects` 寫成 `"code: detail"` 字串；可以直接轉成 JSON 的資料  |

輸入可以是任何有 `to_s` 的物件，字串要是 UTF-8；其他編碼會丟出 `Encoding::CompatibilityError`。空字串、只有拉丁字母、只有標點的輸入會寫在檢查結果裡，不會丟出例外。`Report#text` 跟每一筆 detail 都照使用者原本的寫法引用。代碼在各版本之間不變，等級則看政策。

|                      | `corpus` | `publishable` | `permissive` |
| -------------------- | -------- | ------------- | ------------ |
| 漢字數               | 6–60     | 6–40          | 1–∞          |
| 漢字比例             | ≥ 0.65   | ≥ 0.70        | 0            |
| 用字等級             | ≤ 罕用   | ≤ 常用        | ≤ 罕用       |
| `mainland_soft`      | 標記     | 排除          | 標記         |
| `foreign_topic`      | 標記     | 排除          | 標記         |
| 標點範圍             | 寬       | 教育部標準    | 寬           |
| 中國繁體字形         | 排除     | 排除          | 排除         |
| `evidence_dominance` | 3.0      | 3.0           | 3.0          |

政策是不能修改的值物件，用 `TWFilter::Policy.corpus.with(max_tier: :secondary, han_range: 4..80)` 產生新的；`evidence_dominance` 小於 1.0 會丟出 `ArgumentError`。常用這一級是字表的 4 808 字，再加上 13 個收在這一級的字（12 個三個字表都沒有的辭典字頭，跟〇）。

### 驗證

| 項目                             | 結果                                                                                                                               |
| -------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| RSpec，Ruby 3.4 跟 4.0           | 262 個測試，0 失敗；在 `-w -W:performance -W:strict_unused_block` 下沒有任何 Ruby 警告                                             |
| pytest，Python 3.14 跟 3.15      | 349 個測試，0 失敗（其中一個比對 Unicode 資料表，在 3.14 上略過）；mypy 跟 pyright 嚴格模式通過                                    |
| `lib/` 覆蓋率（Ruby `Coverage`） | 行 100 %，分支 98.0 %（149 個中的 146 個）；剩下 3 個是走不到的分支                                                                |
| Python 套件覆蓋率                | 行 98.7 %，分支 95.8 %（310 個中的 297 個）                                                                                        |
| 變異測試分數（mutant 0.17.1）    | 97.24 %：4 350 個變異體殺掉 4 230 個，每個 subject 都跑整套測試，沒有逾時                                                          |
| 一致性測試資料                   | 25 770 個案例（`spec/` 裡的每個字串、放進例句裡的每一列表格、隨機產生的文字跟 Unicode 邊界案例）；Python 的輸出跟 gem 逐位元組相同 |
| 整份評估資料                     | 515 306 句在三種政策下的結果，加上 `normalize`、`sentences`、`tier`，還有 1 722 個 `Block` 區塊：Ruby 跟 Python 逐位元組相同       |
| 表格                             | `tools/build_tables.rb` 從 `tools/input/` 逐位元組重建全部 18 個表格（有測試把關）；`MANIFEST.json` 記錄每個表格的列數跟 SHA-256   |
| 正面證據的次數                   | `tools/evidence/count.py` 重算出操作點背後全部 144 個詞的次數；3.0 選出 71 個詞、2.0 選出 91 個，就是實際測量用的詞表              |
| 表格雜湊                         | 內建表格的 digest 是 `945e46e2c4042173`，兩種語言的 `provenance` 都會回報                                                          |
| 套件                             | gem、wheel 跟 sdist 建置兩次，結果逐位元組相同                                                                                     |

```bash
bundle exec rspec && bundle exec rbs -I sig validate
(cd python && uv sync --locked && uv run pytest && uv run mypy && uv run pyright)
ruby tools/conformance/cases.rb --check            # 一致性測試資料是最新的
python3 tools/sync_python_package.py --check       # Python 的表格跟 gem 相同
uv run tools/dataset_tables.py --check DATASET_DIR  # 資料集的表格跟 Parquet 檔一致
ruby -Ilib -rtwfilter -e 'puts TWFilter.provenance[:digest]'
ruby tools/conformance/dump.rb rows pool_all.jsonl rb.jsonl
(cd python && uv run python ../tools/conformance/dump.py rows ../pool_all.jsonl ../py.jsonl)
cmp rb.jsonl py.jsonl                              # blocks 模式也一樣比對
uv run --with coverage coverage run --branch -m pytest && uv run --with coverage coverage report --include='src/*'   # 在 python/ 裡執行
mutant run --usage opensource --integration rspec --include lib --require twfilter -- 'TWFilter*'
```

`pool_all.jsonl` 是用 `tools/benchmark/` 重建的評估資料（見下節）。Ruby 的覆蓋率是在 `rspec` 之前先載入 `Coverage.start(lines: true, branches: true)` 量的。變異測試讓每個 subject 都跑全部的測試：執行時在每個測試的 metadata 加上 `mutant_expression`，列出所有 `TWFilter` 模組（Gemfile 裡列了 mutant 跟 mutant-rspec 0.17.1）。

### 評估

評估資料是 515 306 個句子，每句 6–60 個漢字，依每句的雜湊值分成 dev 跟 test 兩部分，用 [`tools/benchmark/`](tools/benchmark/) 裡的程式從官方公開資料重建；`sources_manifest.json` 記錄每個檔案的網址、條款、下載日期跟 SHA-256。句子本身不公開。

| 類別     | 來源                                                                                               |    句數 |
| -------- | -------------------------------------------------------------------------------------------------- | ------: |
| 臺灣原生 | Common Voice zh-TW 句子（CC0）、全國法規資料庫的法規、新北市政府新聞稿（OGDL v1、著作權法第 9 條） | 367 929 |
| 轉換     | 44 468 句 Common Voice zh-CN，用 OpenCC 1.4.2 的 `s2t`、`s2tw`、`s2twp` 轉換                       | 133 399 |
| 香港     | Common Voice zh-HK 句子                                                                            |  13 978 |

test 部分在 `corpus` 政策下的通過率，不含形狀檢查，附 95 % Wilson 信賴區間（Wilson 1927，[doi:10.1080/01621459.1927.10502953](https://doi.org/10.1080/01621459.1927.10502953)）：

| 類別                         |   句數 |                   通過 |
| ---------------------------- | -----: | ---------------------: |
| 臺灣原生，Common Voice zh-TW |  7 454 | 99.85 % [99.74, 99.92] |
| 臺灣原生，法規               |  2 500 | 99.96 % [99.77, 99.99] |
| 臺灣原生，新聞稿             |  2 500 | 98.84 % [98.34, 99.19] |
| 轉換，`s2t`                  | 10 000 | 77.06 % [76.23, 77.87] |
| 轉換，`s2tw`                 | 10 000 | 98.53 % [98.27, 98.75] |
| 轉換，`s2twp`                | 10 000 | 99.58 % [99.43, 99.69] |
| 香港，沒有粵語用字           |  3 596 | 89.57 % [88.53, 90.53] |
| 香港，有粵語用字             |  3 257 |    8.14 % [7.25, 9.13] |

轉換的句子大多是維基百科的文字，臺灣原生的大多是法規跟新聞稿，所以能把兩類分開的字串，分開的可能是主題。

### 比較

目前沒有公開的函式庫在判斷一段文字是不是臺灣華語。常見的替代做法有兩種：判斷簡繁字體，或是檢查 OpenCC 轉換後文字有沒有變。在八個為了這個比較而寫的句子上（true 表示收下）：

| 句子                                 | 臺灣華語 | twfilter `corpus` | hanzidentifier `is_traditional` | OpenCC `s2twp` 沒有改變 | OpenCC `t2tw` 沒有改變 |
| ------------------------------------ | :------: | :---------------: | :-----------------------------: | :---------------------: | :--------------------: |
| 這個政策有沒有經過完整評估？         |    是    |       true        |              true               |          true           |          true          |
| 他的女兒今年考上大學                 |    是    |       true        |              true               |          true           |          true          |
| 行政程序法所定之程序應由主管機關進行 |    是    |       true        |              true               |  false（程序 → 程式）   |          true          |
| 请把这个信息转发给同事               |    否    |       false       |              false              |          false          |          true          |
| 請把這個信息轉發給同事               |    否    |       false       |              true               |          false          |          true          |
| 他站在門裏面等了很久                 |    否    |       false       |              true               |          false          |         false          |
| 佢哋唔知道發生咗咩事                 |    否    |       false       |              true               |          true           |          true          |
| 這事兒辦得挺漂亮的                   |    否    |       false       |              true               |          true           |          true          |
| 跟第二欄一致                         |          |      **8/8**      |               4/8               |           5/8           |          4/8           |

判斷字體只看得出簡體那一句。OpenCC 來回轉換只看得到它詞組表裡列的東西，抓不到粵語書面語跟兒化，還會把臺灣法規在用的「程序」當成中國用語。這些句子是用來說明每種方法看的是什麼，不是抽樣。版本：hanzidentifier 1.3.0、OpenCC 1.4.2。

```bash
printf '%s\n' 這個政策有沒有經過完整評估？ 他的女兒今年考上大學 行政程序法所定之程序應由主管機關進行 请把这个信息转发给同事 請把這個信息轉發給同事 他站在門裏面等了很久 佢哋唔知道發生咗咩事 這事兒辦得挺漂亮的 > s.txt
ruby -rtwfilter -e 'File.foreach("s.txt", chomp: true) { |s| p TWFilter.keep?(s) }'
uv run --no-project --with hanzidentifier==1.3.0 python -c 'import hanzidentifier as h; [print(h.is_traditional(s.strip())) for s in open("s.txt")]'
for c in s2twp t2tw; do opencc -c $c -i s.txt -o $c.txt; paste s.txt $c.txt | while IFS=$'\t' read -r a b; do [ "$a" = "$b" ] && echo true || echo false; done; done
```

### 效能

`examine` 在 `corpus` 政策下跑完整份評估資料的 515 306 句（1 610 萬字、45.7 MB UTF-8，平均每句 31.2 字），單一行程，表格先載入、先跑 1 000 句暖機再計時，交錯執行 5 次取中位數。Apple M5 Max（12 個效能核心）、128 GB、macOS 27.2.1；執行期間有其他工作在跑，一分鐘負載平均 1.8–16.6。

| 實作                | 每秒句數，中位數（範圍） | MB/s | 10⁷ 句 |
| ------------------- | -----------------------: | ---: | -----: |
| Ruby 4.0.10，YJIT   |  12 946（12 596–13 333） | 1.15 |  772 s |
| Ruby 4.0.10，直譯器 |   11 222（8 646–11 621） | 0.99 |  891 s |
| CPython 3.14.10     |  66 397（63 388–67 177） | 5.88 |  151 s |
| CPython 3.15.3      |  63 695（60 476–64 524） | 5.64 |  157 s |

每次執行收下的都是同樣的 447 397 句。CPython 3.14 的速度是 Ruby 開 YJIT 的 5.1 倍。時間跟輸入長度成正比：每項檢查都是對整段文字跑一次預先編譯好的聯集正規表示式，或做集合查詢。表格在第一次用到時載入一次（常駐記憶體比空的直譯器多：Ruby 16.5 MB、Python 17.7 MB），每個進入點都是只看輸入的純函式，所以可以直接分給多個行程平行處理，不需要協調。

```bash
ruby --yjit tools/conformance/throughput.rb pool_all.jsonl 515306
PYTHONPATH=python/src python3.15 tools/conformance/throughput.py pool_all.jsonl 515306
```

### 限制

| 限制                                                                                         | 測量值                                                    |
| -------------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| 用 OpenCC 轉換的中國文字會通過 `corpus`                                                      | `s2tw` 98.53 %、`s2twp` 99.58 %（臺灣原生 98.84–99.96 %） |
| 沒有粵語用字的香港文字會通過 `corpus`                                                        | 89.57 %                                                   |
| 臺灣原生的新聞稿在 `corpus` 下被排除                                                         | 1.16 %                                                    |
| 評估資料裡沒有中國的口語文字（這兒、那兒、哪兒）；兒化詞表只有 3 個詞                        | 沒有測量                                                  |
| 預設門檻下，以區塊篩選的流程還是會收下轉換過的中國文字（twpipeline 1.0.0，保留的那一半網站） | 1.72 %（臺灣 15.02 %）                                    |
| 澳門的繁體文字同樣會被收下                                                                   | 11.96 %                                                   |
| 正面證據是子字串比對：「平台中」裡會比對到「台中」                                           | 沒有測量                                                  |

### 參考表格

表格放在 `lib/twfilter/data/`，都是 UTF-8 純文字，一行一筆，欄位用 tab 分隔，跟程式一起做版本管理。標 ✓ 的規則由 `spec/twfilter/membership_spec.rb` 對實際的表格內容檢查。

| 表格                            |                   列數 | 收錄條件                                                                                                                                     |  測試把關  |
| ------------------------------- | ---------------------: | -------------------------------------------------------------------------------------------------------------------------------------------- | :--------: |
| `moe_common/secondary/rare.txt` | 4 808 / 6 343 / 18 374 | 字表有列這個字（`moe_rare.txt` 另外收了 18 個字表字的 NFC 形式）                                                                             |            |
| `moe_exception.txt`             |                     12 | 辭典字頭，但三個字表都沒有                                                                                                                   |            |
| `admitted_uncharted.txt`        |                      1 | 字表沒有、臺灣文字有在用的字：〇                                                                                                             | ✓ 字表部分 |
| `simplified_only.txt`           |                  3 785 | OpenCC `STCharacters` 有轉換、`TSCharacters` 沒有的字，扣掉下面 16 個字形                                                                    |            |
| `variants_used_in_taiwan.txt`   |                     16 | 看起來像簡體，但在字表裡的字形                                                                                                               |     ✓      |
| `converted_orthography.txt`     |                     14 | 字表沒有、臺灣標準用另一個字形的字                                                                                                           | ✓ 字表部分 |
| `mainland_hard.tsv`             |                    144 | 中國用語沒有出現，臺灣用語出現至少 3 次                                                                                                      |     ✓      |
| `mainland_soft.tsv`             |                     43 | 兩者確實對立，臺灣用語出現至少 3 次                                                                                                          |     ✓      |
| `mainland_exceptions.tsv`       |                     20 | 開頭的詞是偵測用的標記，每條例外都包含這個詞                                                                                                 |     ✓      |
| `regional_hard.tsv`             |                     19 | 這個說法沒有出現，對應的臺灣說法有出現至少 3 次                                                                                              |     ✓      |
| `cantonese.txt`                 |                     17 | 粵語書面語用字，而且不在常用字表裡                                                                                                           | ✓ 字表部分 |
| `foreign_topics.txt`            |                     80 | 臺灣以外的地名或機構                                                                                                                         |            |
| `erhua.txt`                     |                      3 | 兒化詞，在評估資料的臺灣原生句子裡當兒化用的最多 1 句                                                                                        |   ✓ 詞形   |
| `erhua_headed.txt`              |                     15 | 兒是詞根、出現在詞首的詞                                                                                                                     |   ✓ 詞形   |
| `wenyan.txt`                    |                      4 | 文言虛詞                                                                                                                                     |            |
| `taiwan_evidence.tsv`           |                    144 | 中華民國的機構或臺灣的地名；兩岸對立詞的臺灣說法；語氣詞在臺灣的寫法（✓ 單一字元）；閩南語底層的句式。比值由次數算出，轉換旗標由轉換比值決定 |   ✓ 比值   |

主題不算證據，所以臺灣小吃的名稱不在正面證據的表格裡；正反問句（好不好）各地華語都有，也不算證據。

### 自訂表格

`provenance` 會回報正在用哪一套表格；量出任何數字時請一起記下來，用不同表格篩出來的語料庫不能直接比較。

```ruby
require "twfilter"
require "tmpdir"

overlay = Dir.mktmpdir
File.write(File.join(overlay, "mainland_soft.remove.tsv"), "視頻\n")
TWFilter::Tables.overlay = overlay
TWFilter.examine("這個視頻的畫質很不錯").marks   # => []
TWFilter.provenance[:digest]                    # => "5fbb8085a314c23b"
```

`TWFilter::Tables.dir`（或環境變數 `TWFILTER_DATA_DIR`）用一個資料夾整套替換表格，像是資料集的 checkout；`TWFilter::Tables.overlay`（或 `TWFILTER_OVERLAY_DIR`）在內建表格上加上自己的修改。疊加的資料夾裡，`mainland_hard.add.tsv` 會加列，`mainland_hard.remove.tsv` 依整列或第一欄刪列，`mainland_hard.tsv` 則整個取代原本的表格。載入的時候會檢查每一列的格式（`:chars` 一個漢字，`:pairs` 兩個以上用 tab 分隔的欄位，`:terms` 一個詞，`:evidence` 12 個欄位、旗標是 `yes` 或 `no`、優勢比是十進位數字），不合格會丟出 `TWFilter::InvalidTableError`。表格也以資料集 [taiwan-corpora/twfilter-tables](https://huggingface.co/datasets/taiwan-corpora/twfilter-tables) 發布，修正請在那裡提出；每個版本都帶著它測試過的那一套表格。

### 開發

```bash
bundle exec rake          # 跑測試跟 RBS 驗證
uv run tools/evidence/count.py --taiwan TW.jsonl --mainland CN.jsonl --converted CN_S2TWP.jsonl
bundle exec rake tables   # 從 tools/input/ 重新產生表格跟 MANIFEST.json
ruby tools/conformance/cases.rb          # 重新產生 Python 的一致性測試資料
python3 tools/sync_python_package.py     # 把表格跟授權檔案複製到 python/
```

跑測試不需要儲存庫以外的資料，不用連網路，也不用任何帳號。`tools/` 不會打包進任何一個套件。

### 引用

```bibtex
@software{patin_twfilter,
  title     = {twfilter: Taiwanese Mandarin text filter},
  author    = {Patin, Den},
  year      = {2026},
  doi       = {10.5281/zenodo.21761465},
  publisher = {Zenodo},
  url       = {https://github.com/taiwan-corpora/twfilter}
}
```

`10.5281/zenodo.21761465` 是概念 DOI，永遠指向最新版；各版本的 DOI 列在 `CITATION.cff`。

由 Den Patin 丁丹旭（<hi@dpat.in>）在臺灣臺北開發跟維護。獨立研究者，做語言學跟軟體工程。

### 授權條款

`MIT AND Apache-2.0 AND OGDL-Taiwan-1.0`。程式碼是 MIT：不管是不是商業用途，在哪裡都可以用，只要保留授權條款、作者，並註明出處。表格沿用各自來源的條款，每個表格的條款列在 [NOTICES.md](NOTICES.md)。

| 來源                                                             | 條款            | 表格                                                                            | 是否散布                                            |
| ---------------------------------------------------------------- | --------------- | ------------------------------------------------------------------------------- | --------------------------------------------------- |
| 教育部常用、次常用、罕用字表，取自全字庫 CNS 11643（數位發展部） | OGDL v1.0       | `moe_common.txt`、`moe_secondary.txt`、`moe_rare.txt`                           | 是，經過改作                                        |
| OpenCC `STCharacters`、`TSCharacters`；`TWPhrases` 的候選詞對    | Apache-2.0      | `simplified_only.txt`（差集）；`mainland_hard.tsv`、`mainland_soft.tsv`（篩選） | 經過修改；兩個字元表原封不動，只放在 `tools/input/` |
| 教育部辭典的字頭                                                 | CC BY-ND 3.0 TW | `moe_exception.txt`：12 個字的清單，不含辭典內容                                | 只有字的清單                                        |
| 自己的作品；次數取自 HPLT 3.0 的句子                             | MIT             | 其他所有表格；`taiwan_evidence.tsv` 只有詞跟次數，沒有任何文字                  | 是                                                  |

任何附帶這個 gem 或 Python 套件的產品，都要附上這兩段出處：

```text
數位發展部，CNS11643中文標準交換碼全字庫網站
OpenCC — https://github.com/BYVoid/OpenCC, Apache License 2.0
```

沒有任何表格帶有非商業、相同方式分享或 copyleft 的條件。用 twfilter 得到的判斷跟計數屬於使用者，不是表格的衍生著作。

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
