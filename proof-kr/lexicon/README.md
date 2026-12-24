# lexicon/

Generated word lists for ProofKR v3. Hand-written rules live in the Python files one level up.

| File | Content | Loaded as |
|---|---|---|
| `nonstandard.txt` | 표준국어대사전 비표준어 → 표준어 | red, 비표준어 |
| `saisiot.txt` | compounds written without their 사이시옷 | red, 사이시옷 |
| `adverbs.txt` | -이 / -히 adverbs with the wrong ending | red, 부사(-이/-히) |
| `typos.txt` | one-slip 두벌식 keyboard typos of common words and endings | red, 두벌식 오타 |
| `impossible.txt` | syllables Korean text does not use (갃, 갅 …) | red, one class lookup, no note |

Format: `wrong>right` or `wrong>right/flags`, separated by whitespace. `_` stands for a space, `#` starts a comment.
Flags are the ones of `rules_red.py` (`L` starts an eojeol, `R` ends an eojeol).

How they were made: candidates were generated from the National Institute of Korean Language dictionaries
(표준국어대사전, 한국어기초사전), then dropped if the wrong form occurs in the dictionary examples or in a large sample of
news and wiki text, then filtered again by hand. Absence from a corpus is not proof that a form is wrong, so
`rules_guards.py` can still drop or restrict any entry (`DROP`, `F`). The corpora are not part of this repository.
