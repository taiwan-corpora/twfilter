# Changelog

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
- Block-level judgement with a contamination tolerance and an evidence floor
  (`TWFilter::Block`)
- Three policies — `corpus`, `publishable`, `permissive` — as immutable value objects
  (`TWFilter::Policy`)
- Reference tables resolvable from an external directory, with a checksum manifest and a
  provenance fingerprint for recording alongside derived measurements (`TWFilter::Tables`)
- A stated membership rule per table, enforced against the shipped data
  (`spec/twfilter/membership_spec.rb`)
