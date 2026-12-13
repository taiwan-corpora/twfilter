# twfilter · 臺灣華語文本篩選

Decides whether a span of Chinese text may enter a corpus of Taiwanese Mandarin (臺灣華語,
`cmn-Hant-TW`) and reports every criterion that fired. The Python edition of the Ruby gem
[twfilter](https://rubygems.org/gems/twfilter): same tables, byte-identical output, no
dependencies.

判斷一段中文能不能收進臺灣華語語料庫，並列出每一條觸發的規則。這是 Ruby gem [twfilter](https://rubygems.org/gems/twfilter) 的 Python 版：表格相同，輸出逐位元組相同，沒有相依套件。

**English** · [中文](#中文)

## English

```bash
pip install twfilter        # Python 3.14 or later
```

```python
import twfilter
from twfilter import Block, Evidence, Policy

twfilter.keep("這個政策有沒有經過完整評估？")  # True
twfilter.keep("行政程序法所定之程序應由主管機關進行")  # True
twfilter.examine("請把這個信息轉發給同事").reasons  # ['mainland: 信息']
twfilter.examine("这个信息很重要").codes  # ['simplified', 'unlisted', 'mainland']
twfilter.examine("他站在門裏面等了很久").reasons  # ['converted_orthography: 裏']
twfilter.examine("這個視頻的畫質很不錯").marks
# [Finding(check='lexicon', code='mainland_soft', severity='mark', detail='視頻')]

twfilter.normalize("他說“好”...")  # '他說「好」……'
twfilter.sentences("他說：「好。」我走了。")  # ['他說：「好。」', '我走了。']
twfilter.tier("散步"), twfilter.tier("饕餮"), twfilter.tier("这个")  # (0, 1, None)
twfilter.examine("饕餮紋飾在青銅器上十分常見。", policy=Policy.publishable()).reasons
# ['above_tier: 饕餮']

window = ["我們搭捷運去高雄的駁二。"] * 9
len(Block.judge(window))  # 9
Block.judge([*window, "这是大陆的政策说明。"])  # []
Evidence.hits("這是臺灣的政策說明。")  # []
Evidence.hits("這是臺灣的政策說明。", dominance=2.0)  # ['臺灣']
twfilter.provenance()["digest"]  # '945e46e2c4042173'
```

The API follows the gem one to one: `keep?` is `keep`, `ok?` is `ok`, `Policy#with` is
`Policy.with_`, `Tables.dir` is `Tables.directory`, symbols are strings. `Report`, `Finding`
and `Policy` are frozen slotted dataclasses. Replacement and overlay tables work as in the gem
(`Tables.directory`, `Tables.overlay`, `TWFILTER_DATA_DIR`, `TWFILTER_OVERLAY_DIR`).

**Scope.** The checks judge script, orthography and lexicon, not the origin of a text:
simplified script, mainland traditional orthography (裏, 着), characters outside the
教育部 charts (obtained via 全字庫 CNS 11643), listed mainland, Hong Kong and Singapore
vocabulary, written Cantonese, erhua and dense literary Chinese. Mainland text converted by
OpenCC `s2twp` passes the `corpus` policy at 99.58 %; origin comes from who published a text
and where. Methods, sources per check, the evaluation and the reference tables are in the
[repository README](https://github.com/taiwan-corpora/twfilter#readme).

**Positive evidence.** `Block.judge` keeps a window only if it holds at least 1 evidence term
per 100 sentences, counted sentence by sentence. Of the 144 curated terms, a term counts only if
OpenCC `s2twp` does not introduce it and it is at least `evidence_dominance` times as frequent
in Taiwanese as in mainland text (HPLT 3.0 counts, shipped in `taiwan_evidence.tsv`). On the
held-out half of sites, the share of sentences kept by twpipeline 1.0.0's stages without a domain
gate: at 3.0, the default, 71 terms, Taiwan 15.02 %, converted China 1.72 %; at 2.0, 91 terms,
Taiwan 16.87 %, converted China 3.55 %; with all 144 terms, 22.41 % and 31.52 %. 3.0 favors
precision, 2.0 recall. Evidence lists cannot replace provenance: topic words such as Taiwanese
place names are as frequent in Hong Kong, Malaysian and Singaporean text about Taiwan.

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

### Verification

| what                         | result                                                                                                                  |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| pytest, Python 3.14 and 3.15 | 349 tests, 0 failures (one compares Unicode tables and is skipped on 3.14); mypy and pyright strict                     |
| coverage                     | lines 98.7 %, branches 95.8 % (297 of 310)                                                                              |
| conformance fixture          | 25 770 cases of gem output, matched byte for byte                                                                       |
| full evaluation set          | 515 306 rows under the three policies, `normalize`, `sentences`, `tier` and 1 722 `Block` windows: identical to the gem |
| tables                       | the gem's 18 tables, digest `945e46e2c4042173`                                                                          |
| distributions                | wheel and sdist build byte for byte the same twice; the wheel passes the suite outside the tree                         |

```bash
uv sync --locked && uv run pytest && uv run mypy && uv run pyright
```

`tests/conformance/cases.jsonl.gz` is generated from the repository root by
`ruby tools/conformance/cases.rb`; the tables and legal files are copied by
`python3 tools/sync_python_package.py`. Both take `--check`.

### Performance

`examine` under `corpus` on all 515 306 sentences of the evaluation set (16.1 M characters,
45.7 MB of UTF-8), one process, tables loaded and 1 000 sentences of warm-up before timing,
median of 5 interleaved runs; Apple M5 Max, macOS 27.2.1, 1-minute load average 1.8–16.6 from
other jobs. Every run keeps the same 447 397 sentences.

| implementation    | sentences/s, median (range) | MB/s |
| ----------------- | --------------------------: | ---: |
| CPython 3.14.10   |      66 397 (63 388–67 177) | 5.88 |
| CPython 3.15.3    |      63 695 (60 476–64 524) | 5.64 |
| Ruby 4.0.10, YJIT |      12 946 (12 596–13 333) | 1.15 |

Cost is linear in input length; the tables add 17.7 MB to the resident set and load once.
Reproduce from the repository root with
`PYTHONPATH=python/src python3 tools/conformance/throughput.py pool_all.jsonl 515306`.

### License

`MIT AND Apache-2.0 AND OGDL-Taiwan-1.0`. The code is MIT; the tables carry the terms of their
sources: 教育部 charts from 全字庫 (OGDL v1.0), OpenCC-derived tables (Apache-2.0), the rest MIT.
All permit commercial use. `NOTICES.md`, shipped in the wheel, gives the terms per table and the
two attribution strings that anything shipping this package must reproduce. Cite with
[CITATION.cff](https://github.com/taiwan-corpora/twfilter/blob/main/CITATION.cff) (concept DOI
[10.5281/zenodo.21761465](https://doi.org/10.5281/zenodo.21761465)).

Developed and maintained in Taipei, Taiwan, by Den Patin 丁丹旭 (<hi@dpat.in>), independent researcher, linguist and software engineer.

## 中文

```bash
pip install twfilter        # Python 3.14 以上
```

```python
import twfilter
from twfilter import Block, Evidence, Policy

twfilter.keep("這個政策有沒有經過完整評估？")  # True
twfilter.keep("行政程序法所定之程序應由主管機關進行")  # True
twfilter.examine("請把這個信息轉發給同事").reasons  # ['mainland: 信息']
twfilter.examine("这个信息很重要").codes  # ['simplified', 'unlisted', 'mainland']
twfilter.examine("他站在門裏面等了很久").reasons  # ['converted_orthography: 裏']
twfilter.examine("這個視頻的畫質很不錯").marks
# [Finding(check='lexicon', code='mainland_soft', severity='mark', detail='視頻')]

twfilter.normalize("他說“好”...")  # '他說「好」……'
twfilter.sentences("他說：「好。」我走了。")  # ['他說：「好。」', '我走了。']
twfilter.tier("散步"), twfilter.tier("饕餮"), twfilter.tier("这个")  # (0, 1, None)
twfilter.examine("饕餮紋飾在青銅器上十分常見。", policy=Policy.publishable()).reasons
# ['above_tier: 饕餮']

window = ["我們搭捷運去高雄的駁二。"] * 9
len(Block.judge(window))  # 9
Block.judge([*window, "这是大陆的政策说明。"])  # []
Evidence.hits("這是臺灣的政策說明。")  # []
Evidence.hits("這是臺灣的政策說明。", dominance=2.0)  # ['臺灣']
twfilter.provenance()["digest"]  # '945e46e2c4042173'
```

API 跟 gem 一一對應：`keep?` 寫成 `keep`，`ok?` 寫成 `ok`，`Policy#with` 寫成 `Policy.with_`，`Tables.dir` 寫成 `Tables.directory`，symbol 都改成字串。`Report`、`Finding` 跟 `Policy` 是凍結的 slotted dataclass。整套替換跟疊加表格的用法跟 gem 一樣（`Tables.directory`、`Tables.overlay`、`TWFILTER_DATA_DIR`、`TWFILTER_OVERLAY_DIR`）。

**範圍。** 這些檢查看的是字體、字形跟詞彙，不是文字的來源：簡體字、中國的繁體字形（裏、着）、教育部字表（取自全字庫 CNS 11643）以外的字、列出的中國、香港跟新加坡用語、粵語書面語、兒化，還有文言比例過高的句子。用 OpenCC `s2twp` 轉換的中國文字在 `corpus` 政策下有 99.58 % 會通過；來源要看是誰發表、在哪裡發表。方法、每項檢查的依據、評估跟參考表格都在[儲存庫的 README](https://github.com/taiwan-corpora/twfilter#readme)。

**正面證據。** `Block.judge` 只收每 100 句至少有 1 個正面證據的區塊，證據逐句計算再加總。144 個整理過的詞語裡，一個詞要 OpenCC `s2twp` 不會轉出來，而且在臺灣文字裡的頻率至少是中國文字的 `evidence_dominance` 倍才算（次數取自 HPLT 3.0，附在 `taiwan_evidence.tsv`）。在保留下來的那一半網站上，經過 twpipeline 1.0.0 各階段、不設網域把關，收下的句子比例：預設的 3.0 用 71 個詞，臺灣 15.02 %、轉換過的中國文字 1.72 %；2.0 用 91 個詞，臺灣 16.87 %、轉換過的中國文字 3.55 %；144 個詞全用則是 22.41 % 跟 31.52 %。3.0 重精確率，2.0 重召回率。詞表沒辦法取代來源判斷：臺灣地名這類主題詞，在香港、馬來西亞跟新加坡談臺灣的文字裡一樣常見。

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

### 驗證

| 項目                        | 結果                                                                                                          |
| --------------------------- | ------------------------------------------------------------------------------------------------------------- |
| pytest，Python 3.14 跟 3.15 | 349 個測試，0 失敗（其中一個比對 Unicode 資料表，在 3.14 上略過）；mypy 跟 pyright 嚴格模式通過               |
| 覆蓋率                      | 行 98.7 %，分支 95.8 %（310 個中的 297 個）                                                                   |
| 一致性測試資料              | 25 770 個 gem 輸出的案例，逐位元組相符                                                                        |
| 整份評估資料                | 515 306 句在三種政策下的結果，加上 `normalize`、`sentences`、`tier` 跟 1 722 個 `Block` 區塊：跟 gem 完全相同 |
| 表格                        | 跟 gem 同樣的 18 個表格，digest `945e46e2c4042173`                                                            |
| 發行檔                      | wheel 跟 sdist 建置兩次，結果逐位元組相同；wheel 在原始碼目錄以外也能通過全部測試                             |

```bash
uv sync --locked && uv run pytest && uv run mypy && uv run pyright
```

`tests/conformance/cases.jsonl.gz` 是在儲存庫根目錄用 `ruby tools/conformance/cases.rb` 產生的；表格跟授權檔案由 `python3 tools/sync_python_package.py` 複製過來。兩個工具都可以加 `--check`。

### 效能

`examine` 在 `corpus` 政策下跑完整份評估資料的 515 306 句（1 610 萬字、45.7 MB UTF-8），單一行程，表格先載入、先跑 1 000 句暖機再計時，交錯執行 5 次取中位數；Apple M5 Max、macOS 27.2.1，執行期間有其他工作在跑，一分鐘負載平均 1.8–16.6。每次執行收下的都是同樣的 447 397 句。

| 實作              | 每秒句數，中位數（範圍） | MB/s |
| ----------------- | -----------------------: | ---: |
| CPython 3.14.10   |  66 397（63 388–67 177） | 5.88 |
| CPython 3.15.3    |  63 695（60 476–64 524） | 5.64 |
| Ruby 4.0.10，YJIT |  12 946（12 596–13 333） | 1.15 |

時間跟輸入長度成正比；表格只載入一次，常駐記憶體多 17.7 MB。在儲存庫根目錄用 `PYTHONPATH=python/src python3 tools/conformance/throughput.py pool_all.jsonl 515306` 重現。

### 授權條款

`MIT AND Apache-2.0 AND OGDL-Taiwan-1.0`。程式碼是 MIT；表格沿用各自來源的條款：教育部字表取自全字庫（OGDL v1.0），從 OpenCC 衍生的表格是 Apache-2.0，其他是 MIT，全部都可以商業使用。wheel 裡附的 `NOTICES.md` 列出每個表格的條款，還有附帶這個套件的產品必須附上的兩段出處。引用請看 [CITATION.cff](https://github.com/taiwan-corpora/twfilter/blob/main/CITATION.cff)（概念 DOI [10.5281/zenodo.21761465](https://doi.org/10.5281/zenodo.21761465)）。

由 Den Patin 丁丹旭（<hi@dpat.in>）在臺灣臺北開發跟維護。獨立研究者，做語言學跟軟體工程。
