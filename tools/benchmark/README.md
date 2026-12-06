# Evaluation set

The figures under "Limits" and "Evaluation" in the gem README and in `CHANGELOG.md` come from
this procedure. The set is not distributed. These scripts rebuild it from official public
releases whose terms permit redistribution and derivatives, and `sources_manifest.json`
records where each file came from, the terms its publisher states, the retrieval date and
its SHA-256.

## What the set is

Sentences of 6–60 Han characters in three classes:

| class                | source                                                                     | sentences |
| -------------------- | -------------------------------------------------------------------------- | --------: |
| `tw_native`          | Common Voice zh-TW sentence collection (CC0)                               |    14 981 |
| `tw_native`          | 全國法規資料庫, statutes (Copyright Act art. 9; OGDL v1)                   |   137 914 |
| `tw_native`          | New Taipei City press releases (OGDL v1; Copyright Act art. 9)             |   215 034 |
| `mainland_converted` | Common Voice zh-CN sentences converted by OpenCC as `s2t`, `s2tw`, `s2twp` |   133 399 |
| `hk`                 | Common Voice zh-HK sentence collection (CC0)                               |    13 978 |

The following are excluded:

- **zh-CN `cn.txt`:** it is the zh-TW `chatlogs.txt` converted to simplified characters.
- **zh-HK `mtr.txt`, `advertise.txt`, `hkgov.txt`:** the contributor's right to release them
  as CC0 is not established.

Counts are after these removals:

- exact duplicates within each class (13 press-release sentences also occur in another
  native source);
- zh-CN sentences that equal the simplified form of a zh-TW sentence (2 of 44 470);
- converted or Hong Kong sentences identical to a native sentence (5 converted rows, 5 Hong
  Kong sentences).

The 133 399 converted rows are 44 468 zh-CN sentences in three variants, less those 5.

A sentence goes to `dev` when the first 32 bits of its SHA-256 are even, and to `test`
otherwise. Converted rows are hashed on their simplified original, so the three variants of
one sentence share a part.

`benchmark.jsonl` keeps the following rows of each part; where a source has more, it keeps
the rows with the lowest hash:

- all Common Voice zh-TW rows, and Common Voice zh-HK rows up to 10 000;
- 2 500 statute and 2 500 press-release rows;
- 10 000 rows per OpenCC variant.

`pool_all.jsonl` keeps every row.

## How to rebuild

Requirements: Ruby, Python 3.12 or later (standard library only), `curl`, and OpenCC 1.4.2 on `PATH`.

```bash
tools/benchmark/fetch_sources.sh work/sources
python3 tools/benchmark/build_pools.py work/sources work/bench
ruby tools/benchmark/run_gem.rb work/bench/benchmark.jsonl work/rows.jsonl
ruby tools/benchmark/acceptance.rb work/rows.jsonl > work/acceptance.json
```

How each step works:

- **`fetch_sources.sh`** verifies every file against the recorded SHA-256.
- **Common Voice** files are pinned to a commit, so they reproduce exactly.
- **Statutes and press releases** are republished daily. A fresh download reports `CHANGED`,
  and the figures then differ slightly from the recorded ones.
- **`run_gem.rb`** uses the gem in this checkout. Set `TWFILTER_LIB` to the `lib` directory of
  another version to measure that version.
- **`acceptance.rb`** accepts several row files and reports each, which gives before-and-after
  tables. Hong Kong rows are also grouped by `cantonese_heuristic` (`hk/cantonese`,
  `hk/no_cantonese`).
- **Rejections by code over all native sentences**, as in `CHANGELOG.md`, come from the same
  two scripts run on `work/bench/pool_all.jsonl` instead of `benchmark.jsonl`.

## What the set can and cannot show

- **Topic and register differ between classes.** The converted class is almost entirely
  Wikipedia text; the native class is mostly statutes and municipal press releases. A string
  that separates the classes may separate topics, not varieties. Informal, literary and
  technical Taiwanese writing is barely represented.
- **The converted class is simulated.** OpenCC with its phrase tables makes few errors. Web
  text converted by other tools contains artefacts (隻是, 頭發) that this set does not
  measure.
- **Common Voice zh-TW is community-submitted.** A hand check of the sentences the gem rejects
  found 3 clear non-Taiwanese sentences among 60. Non-Taiwanese sentences the gem accepts are
  not estimated.
- **The `hk` class has no Cantonese label.** `cantonese_heuristic` marks sentences containing a
  character of written Cantonese. It is a heuristic, not an annotation.
- **One annotator made every hand label.** That covers the audit of native rejections, the
  categories of marker collisions and the review of conversion artefacts. Agreement was not
  measured.
- **Splitting government text yields fragments.** Phone and date lines from the
  press-release splitter fail the shape checks. The acceptance tables therefore report
  provenance checks separately from shape checks.
- **Several 0.2.0 changes were chosen with the full set in view.** These are the hand masks,
  the five pairs moved from hard to soft, and the erhua list. Their effect on native text is
  measured on the data that motivated them.
