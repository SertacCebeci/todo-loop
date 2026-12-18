# Judgement: PLAN

- Verdict: **fail**
- At: 2026-12-18T09:47:08+00:00

I read all of spec.md (10 headings), all 28 items in todo.json, the empty User requests section of todo-progress.md, and the output of `todo.py status` (28 active, 0 passing, plan not judged) and `todo.py criteria` (13 active criteria, all origin default). Every spec heading maps to at least one item through `source`, and the plan follows the order of the spec well. Two gates fail. (1) plan-atomicity G1: T-006 joins two behaviors, path resolution (KELIME_DOSYA or ~/.kelime-defteri.json) and 'a missing file means an empty notebook'. (2) plan-coverage G2: no item covers the explicit Teknoloji requirement 'Python 3.9+, yalnızca standart kütüphane, kurulum gerektirmez'. There are also gaps. The storage items T-006/T-007/T-008 are checked with `./kelime liste` and `./kelime ekle`, but later items build those commands, and some of those items depend on T-006. T-028 depends only on T-002, but its steps run examples of all five commands. Error states and empty states for disa-aktar and quiz input are not planned (write failure, empty notebook export, invalid --adet, stdin that ends early). Turkish case rules are planned only for ekle, so `--ara`, quiz answers and sil can still use str.lower() and fail on I/ı/İ. The exported page has no planned check for UTF-8 or lang=tr, which Turkish text needs. I propose 9 items, most valuable first, and 2 criteria questions.

## Findings

- FAILED GATE plan-atomicity#G1 — Each item describes one observable behavior (no "and" that joins two features).
  - evidence: todo.json T-006: 'The notebook file is KELIME_DOSYA when set, ~/.kelime-defteri.json otherwise, and a missing file means an empty notebook'. This item joins path resolution and missing-file handling. Its steps also check the second behavior only as 'check it does not crash'. Fix in the target: limit T-006 to path resolution. T-015 and T-023 already check missing file -> empty (both step 1 'point KELIME_DOSYA to a missing file'). Secondary: T-018 step 5 adds the default N=5 to the core quiz flow. Move that check to its own item or into the T-018 description. The other 26 items I read each describe one behavior (T-001..T-005, T-007..T-017, T-019..T-028).
- gap plan-atomicity#Q3 — Are `depends_on` links present where an item cannot be verified before another item?
  - evidence: T-006 (depends_on [T-001]) step 2 runs `./kelime liste` and step 3 runs `./kelime ekle elma apple`. `./kelime` comes from T-002, ekle from T-009 and liste from T-012/T-015, and T-009 and T-015 depend on T-006. T-007 (depends_on [T-006]) step 2 'add two words' needs T-009. T-008 (depends_on [T-006]) steps 2 and 4 run `./kelime liste` and `./kelime ekle`. T-028 (depends_on [T-002]) steps 3-4 need runnable examples of all five commands, so it needs T-009, T-012, T-016, T-018 and T-024. Fix in the target: add T-002 to T-006. Either check T-006/T-007/T-008 with unit tests on the storage module (not through commands that do not exist yet), or make them depend on T-009 and T-015. Add the five command items to T-028.depends_on. A new item cannot close this gap, so I propose a criteria question for it.
- FAILED GATE plan-coverage#G2 — Every explicit user requirement in the spec or the conversation has an item.
  - evidence: spec.md, Teknoloji, line 1: 'Python 3.9+, yalnızca standart kütüphane. Kurulum gerektirmez.' T-001 and T-003 cite #teknoloji, but they only check the test command and `python3 -m kelime`. No item checks for no third-party imports or for 3.9 compatibility. (The local `python3 --version` is 3.9.6, but an agent on a newer Python could use 3.10+ syntax such as `match` or `X | None` at runtime.) The progress file has no user requests (the User requests section is empty). Proposed item 1 closes this gap. All other explicit requirements have items: exit codes 0/1/2 (T-004, T-008, T-011, T-017, T-023), stderr/stdout (T-004, T-008, T-011, T-017), atomic write (T-007), escaping (T-025), self-contained page (T-024), 375/1280px (T-027), README contents (T-028).
- gap plan-coverage#Q1 — Are error states and empty states planned, not only the happy path?
  - evidence: These are planned: corrupt file (T-008), duplicate (T-011), missing word for sil (T-017), empty liste (T-015), empty quiz (T-023), wrong usage (T-004), --ara with no match (T-014 step 4). These are not planned: disa-aktar to a path that cannot be written, disa-aktar on an empty notebook, quiz --adet 0/negative/non-number, quiz stdin that ends before all questions are answered. Turkish case rules are planned only for ekle (T-011). T-014 checks `--ara AP` and T-019 checks `APPLE`, which are ASCII only, so a plain str.lower() passes both items but fails for 'ILIK' vs 'ılık'. sil with another case (sil ELMA after ekle elma) is not planned, but ekle treats these as the same word. See proposed items 3-9.
- gap plan-coverage#Q2 — Are non-functional requirements in the spec (performance, accessibility, security, style) planned as items?
  - evidence: Security (escaping) T-025, style/responsive T-027, self-contained T-024 and atomic write T-007 are planned. The stdlib-only / Python 3.9 constraint has no item (see G2). The spec has no performance or accessibility requirement. The exported page is Turkish text in a local file, and no item checks <meta charset=utf-8> or lang=tr, so ç/ş/ğ/ı/İ can show as broken characters in a browser. See proposed items 1 and 2.

## plan-atomicity@1 — Every item is atomic and verifiable

- [G1] (must) **no** — Each item describes one observable behavior (no "and" that joins two features).
  - evidence: todo.json T-006: 'The notebook file is KELIME_DOSYA when set, ~/.kelime-defteri.json otherwise, and a missing file means an empty notebook'. This item joins path resolution and missing-file handling. Its steps also check the second behavior only as 'check it does not crash'. Fix in the target: limit T-006 to path resolution. T-015 and T-023 already check missing file -> empty (both step 1 'point KELIME_DOSYA to a missing file'). Secondary: T-018 step 5 adds the default N=5 to the core quiz flow. Move that check to its own item or into the T-018 description. The other 26 items I read each describe one behavior (T-001..T-005, T-007..T-017, T-019..T-028).
- [G2] (must) **yes** — Each item has steps that a person or agent can run and check, with an expected result.
  - evidence: All 28 items have numbered steps with a command and an expected result, for example T-008 'check exit code 1 and the exact message on stderr' and 'check the file checksum is unchanged', and T-012 'check the order is ceviz, çilek, ılık, ıspanak, inek, sabun, şeker' (this matches the Turkish alphabet). Two steps are weak but still checkable: T-006 step 2 'check it does not crash', and T-027 'text is readable' / 'uses the width well', which a screenshot can check.
- [G3] (must) **yes** — No two active items describe the same behavior.
  - evidence: No two items describe the same behavior. There is one partial overlap: the missing-file clause of T-006 repeats the precondition of T-015 and T-023. The G1 fix (split T-006) removes it. T-002 (top-level --help) and T-005 (per-command --help) are different. T-013 (row content) and T-021 (stats in row) are different.
- [Q1] (should) **yes** — Can each item be finished in one session by an agent with no memory of earlier sessions?
  - evidence: Each item touches one command or one storage behavior of a small stdlib CLI. The steps are self-contained (each sets up its own KELIME_DOSYA data), so an agent with no memory of earlier sessions can do each item in one session.
- [Q2] (should) **yes** — Do fundamental items (setup, data model, core flow) have a lower priority number than polish items?
  - evidence: Priorities: tests T-001=10, CLI skeleton T-002..T-005=20-35, storage T-006..T-008=40-60, ekle=70-90, liste=100-130, sil=140-150, quiz=160-195, export=200-220, style T-027=230, docs T-028=240. Fundamental items come before polish.
- [Q3] (should) **no** — Are `depends_on` links present where an item cannot be verified before another item?
  - evidence: T-006 (depends_on [T-001]) step 2 runs `./kelime liste` and step 3 runs `./kelime ekle elma apple`. `./kelime` comes from T-002, ekle from T-009 and liste from T-012/T-015, and T-009 and T-015 depend on T-006. T-007 (depends_on [T-006]) step 2 'add two words' needs T-009. T-008 (depends_on [T-006]) steps 2 and 4 run `./kelime liste` and `./kelime ekle`. T-028 (depends_on [T-002]) steps 3-4 need runnable examples of all five commands, so it needs T-009, T-012, T-016, T-018 and T-024. Fix in the target: add T-002 to T-006. Either check T-006/T-007/T-008 with unit tests on the storage module (not through commands that do not exist yet), or make them depend on T-009 and T-015. Add the five command items to T-028.depends_on. A new item cannot close this gap, so I propose a criteria question for it.
- [Q4] (could) **yes** — Does each item have an `area` that matches the program structure?
  - evidence: `todo.py status` areas: cli, cli/ekle, cli/liste, cli/quiz, cli/sil, core/tests, data/depo, docs, ui/disa-aktar. They follow the command and storage structure of the spec. Note: area_matches (todo.py:338-341) is a prefix match, so the scope areas:[cli] of cli-contract does not apply to the disa-aktar command (ui/disa-aktar). For that reason the proposed error-path item for disa-aktar uses area cli/disa-aktar.

## plan-coverage@2 — The plan covers the whole spec

- [G1] (must) **yes** — Every section of the spec maps to at least one item (check the `source` fields).
  - evidence: Spec headings -> items by source: Teknoloji -> T-001, T-003. Komutlar -> T-002, T-004, T-005. ekle -> T-009, T-010, T-011. liste -> T-012, T-013, T-014, T-015, T-021. sil -> T-016, T-017. quiz -> T-018, T-019, T-020, T-022, T-023. disa-aktar -> T-024..T-027. Depolama -> T-006, T-007, T-008. Belgeler -> T-028. The title section 'kelime-defteri' is only an introduction with no requirement.
- [G2] (must) **no** — Every explicit user requirement in the spec or the conversation has an item.
  - evidence: spec.md, Teknoloji, line 1: 'Python 3.9+, yalnızca standart kütüphane. Kurulum gerektirmez.' T-001 and T-003 cite #teknoloji, but they only check the test command and `python3 -m kelime`. No item checks for no third-party imports or for 3.9 compatibility. (The local `python3 --version` is 3.9.6, but an agent on a newer Python could use 3.10+ syntax such as `match` or `X | None` at runtime.) The progress file has no user requests (the User requests section is empty). Proposed item 1 closes this gap. All other explicit requirements have items: exit codes 0/1/2 (T-004, T-008, T-011, T-017, T-023), stderr/stdout (T-004, T-008, T-011, T-017), atomic write (T-007), escaping (T-025), self-contained page (T-024), 375/1280px (T-027), README contents (T-028).
- [Q1] (should) **no** — Are error states and empty states planned, not only the happy path?
  - evidence: These are planned: corrupt file (T-008), duplicate (T-011), missing word for sil (T-017), empty liste (T-015), empty quiz (T-023), wrong usage (T-004), --ara with no match (T-014 step 4). These are not planned: disa-aktar to a path that cannot be written, disa-aktar on an empty notebook, quiz --adet 0/negative/non-number, quiz stdin that ends before all questions are answered. Turkish case rules are planned only for ekle (T-011). T-014 checks `--ara AP` and T-019 checks `APPLE`, which are ASCII only, so a plain str.lower() passes both items but fails for 'ILIK' vs 'ılık'. sil with another case (sil ELMA after ekle elma) is not planned, but ekle treats these as the same word. See proposed items 3-9.
- [Q2] (should) **no** — Are non-functional requirements in the spec (performance, accessibility, security, style) planned as items?
  - evidence: Security (escaping) T-025, style/responsive T-027, self-contained T-024 and atomic write T-007 are planned. The stdlib-only / Python 3.9 constraint has no item (see G2). The spec has no performance or accessibility requirement. The exported page is Turkish text in a local file, and no item checks <meta charset=utf-8> or lang=tr, so ç/ş/ğ/ı/İ can show as broken characters in a browser. See proposed items 1 and 2.
- [Q3] (should) **yes** — Is there an item for setup and run instructions (README or init.sh) if the project needs them?
  - evidence: T-028 (README: setup, one example per command, KELIME_DOSYA). The project needs no install, so no init.sh is needed.
- [Q4] (should) **n/a** — Does every user or agent criterion (`todo.py criteria`, origin user or agent) that needs dedicated work have items for it?
  - evidence: `todo.py criteria` lists 13 active criteria, all '(default)'. .todo-loop/criteria contains only README.md, config.json criteria_dirs is [], and state.json criteria_log is []. There is no user or agent criterion to cover.

## Items added

- T-029: The program runs on Python 3.9 and imports only standard-library modules (no install step)
- T-030: The exported page declares UTF-8 and lang="tr", and Turkish letters show correctly when the file is opened from disk
- T-031: Quiz answer matching uses Turkish case rules: `IŞIK` is correct for the meaning `ışık`, and `İP` is correct for `ip`
- T-032: `kelime liste --ara` matches with Turkish case rules: `--ara ILIK` finds `ılık` and `--ara İSTEK` finds `istek`
- T-033: `kelime disa-aktar` to a path that cannot be written prints a Turkish error on stderr and exits 1 with no traceback
- T-034: `kelime quiz --adet` with 0, a negative number or a non-number exits 2 with a Turkish usage message on stderr
- T-035: When stdin ends before all questions are answered, the quiz stops without a traceback and prints `Skor: x/y` for the y questions that were answered
- T-036: `kelime sil` finds the word with the same Turkish case rules as ekle: `sil ELMA` removes `elma`
- T-037: `kelime disa-aktar` on an empty notebook writes a page that shows `Defter boş.` instead of an empty table

## Criteria proposals

- {"criterion": "plan-atomicity", "change": "add-question", "text": "(should) Do each item's steps use only commands and code that the item itself or its depends_on items build?", "scope": {"areas": []}, "rationale": "T-006, T-007 and T-008 check storage through `./kelime liste` and `./kelime ekle`. Later items build those commands, and some of those items depend on T-006. T-028 checks examples of all five commands but depends only on T-002. Q3 asks this only in general terms, and this kind of order inversion will repeat whenever a lower layer is checked through a higher one."}
- {"criterion": "plan-coverage", "change": "add-question", "text": "(should) When the spec states a cross-cutting rule once (locale or case rules, encoding, exit codes, output streams), do the items of every command that the rule affects check it?", "scope": {"areas": []}, "rationale": "Turkish I/ı, İ/i rules appear only under ekle, but they also affect --ara, quiz answers and sil. The plan checks them only in T-011. This gap repeats in every localized or multi-command spec."}

## Raw verdict

```json
{
  "target": "PLAN",
  "summary": "I read all of spec.md (10 headings), all 28 items in todo.json, the empty User requests section of todo-progress.md, and the output of `todo.py status` (28 active, 0 passing, plan not judged) and `todo.py criteria` (13 active criteria, all origin default). Every spec heading maps to at least one item through `source`, and the plan follows the order of the spec well. Two gates fail. (1) plan-atomicity G1: T-006 joins two behaviors, path resolution (KELIME_DOSYA or ~/.kelime-defteri.json) and 'a missing file means an empty notebook'. (2) plan-coverage G2: no item covers the explicit Teknoloji requirement 'Python 3.9+, yalnızca standart kütüphane, kurulum gerektirmez'. There are also gaps. The storage items T-006/T-007/T-008 are checked with `./kelime liste` and `./kelime ekle`, but later items build those commands, and some of those items depend on T-006. T-028 depends only on T-002, but its steps run examples of all five commands. Error states and empty states for disa-aktar and quiz input are not planned (write failure, empty notebook export, invalid --adet, stdin that ends early). Turkish case rules are planned only for ekle, so `--ara`, quiz answers and sil can still use str.lower() and fail on I/ı/İ. The exported page has no planned check for UTF-8 or lang=tr, which Turkish text needs. I propose 9 items, most valuable first, and 2 criteria questions.",
  "blocked": null,
  "criteria": [
    {
      "id": "plan-atomicity",
      "answers": [
        {
          "q": "G1",
          "answer": "no",
          "evidence": "todo.json T-006: 'The notebook file is KELIME_DOSYA when set, ~/.kelime-defteri.json otherwise, and a missing file means an empty notebook'. This item joins path resolution and missing-file handling. Its steps also check the second behavior only as 'check it does not crash'. Fix in the target: limit T-006 to path resolution. T-015 and T-023 already check missing file -> empty (both step 1 'point KELIME_DOSYA to a missing file'). Secondary: T-018 step 5 adds the default N=5 to the core quiz flow. Move that check to its own item or into the T-018 description. The other 26 items I read each describe one behavior (T-001..T-005, T-007..T-017, T-019..T-028)."
        },
        {
          "q": "G2",
          "answer": "yes",
          "evidence": "All 28 items have numbered steps with a command and an expected result, for example T-008 'check exit code 1 and the exact message on stderr' and 'check the file checksum is unchanged', and T-012 'check the order is ceviz, çilek, ılık, ıspanak, inek, sabun, şeker' (this matches the Turkish alphabet). Two steps are weak but still checkable: T-006 step 2 'check it does not crash', and T-027 'text is readable' / 'uses the width well', which a screenshot can check."
        },
        {
          "q": "G3",
          "answer": "yes",
          "evidence": "No two items describe the same behavior. There is one partial overlap: the missing-file clause of T-006 repeats the precondition of T-015 and T-023. The G1 fix (split T-006) removes it. T-002 (top-level --help) and T-005 (per-command --help) are different. T-013 (row content) and T-021 (stats in row) are different."
        },
        {
          "q": "Q1",
          "answer": "yes",
          "evidence": "Each item touches one command or one storage behavior of a small stdlib CLI. The steps are self-contained (each sets up its own KELIME_DOSYA data), so an agent with no memory of earlier sessions can do each item in one session."
        },
        {
          "q": "Q2",
          "answer": "yes",
          "evidence": "Priorities: tests T-001=10, CLI skeleton T-002..T-005=20-35, storage T-006..T-008=40-60, ekle=70-90, liste=100-130, sil=140-150, quiz=160-195, export=200-220, style T-027=230, docs T-028=240. Fundamental items come before polish."
        },
        {
          "q": "Q3",
          "answer": "no",
          "evidence": "T-006 (depends_on [T-001]) step 2 runs `./kelime liste` and step 3 runs `./kelime ekle elma apple`. `./kelime` comes from T-002, ekle from T-009 and liste from T-012/T-015, and T-009 and T-015 depend on T-006. T-007 (depends_on [T-006]) step 2 'add two words' needs T-009. T-008 (depends_on [T-006]) steps 2 and 4 run `./kelime liste` and `./kelime ekle`. T-028 (depends_on [T-002]) steps 3-4 need runnable examples of all five commands, so it needs T-009, T-012, T-016, T-018 and T-024. Fix in the target: add T-002 to T-006. Either check T-006/T-007/T-008 with unit tests on the storage module (not through commands that do not exist yet), or make them depend on T-009 and T-015. Add the five command items to T-028.depends_on. A new item cannot close this gap, so I propose a criteria question for it."
        },
        {
          "q": "Q4",
          "answer": "yes",
          "evidence": "`todo.py status` areas: cli, cli/ekle, cli/liste, cli/quiz, cli/sil, core/tests, data/depo, docs, ui/disa-aktar. They follow the command and storage structure of the spec. Note: area_matches (todo.py:338-341) is a prefix match, so the scope areas:[cli] of cli-contract does not apply to the disa-aktar command (ui/disa-aktar). For that reason the proposed error-path item for disa-aktar uses area cli/disa-aktar."
        }
      ]
    },
    {
      "id": "plan-coverage",
      "answers": [
        {
          "q": "G1",
          "answer": "yes",
          "evidence": "Spec headings -> items by source: Teknoloji -> T-001, T-003. Komutlar -> T-002, T-004, T-005. ekle -> T-009, T-010, T-011. liste -> T-012, T-013, T-014, T-015, T-021. sil -> T-016, T-017. quiz -> T-018, T-019, T-020, T-022, T-023. disa-aktar -> T-024..T-027. Depolama -> T-006, T-007, T-008. Belgeler -> T-028. The title section 'kelime-defteri' is only an introduction with no requirement."
        },
        {
          "q": "G2",
          "answer": "no",
          "evidence": "spec.md, Teknoloji, line 1: 'Python 3.9+, yalnızca standart kütüphane. Kurulum gerektirmez.' T-001 and T-003 cite #teknoloji, but they only check the test command and `python3 -m kelime`. No item checks for no third-party imports or for 3.9 compatibility. (The local `python3 --version` is 3.9.6, but an agent on a newer Python could use 3.10+ syntax such as `match` or `X | None` at runtime.) The progress file has no user requests (the User requests section is empty). Proposed item 1 closes this gap. All other explicit requirements have items: exit codes 0/1/2 (T-004, T-008, T-011, T-017, T-023), stderr/stdout (T-004, T-008, T-011, T-017), atomic write (T-007), escaping (T-025), self-contained page (T-024), 375/1280px (T-027), README contents (T-028)."
        },
        {
          "q": "Q1",
          "answer": "no",
          "evidence": "These are planned: corrupt file (T-008), duplicate (T-011), missing word for sil (T-017), empty liste (T-015), empty quiz (T-023), wrong usage (T-004), --ara with no match (T-014 step 4). These are not planned: disa-aktar to a path that cannot be written, disa-aktar on an empty notebook, quiz --adet 0/negative/non-number, quiz stdin that ends before all questions are answered. Turkish case rules are planned only for ekle (T-011). T-014 checks `--ara AP` and T-019 checks `APPLE`, which are ASCII only, so a plain str.lower() passes both items but fails for 'ILIK' vs 'ılık'. sil with another case (sil ELMA after ekle elma) is not planned, but ekle treats these as the same word. See proposed items 3-9."
        },
        {
          "q": "Q2",
          "answer": "no",
          "evidence": "Security (escaping) T-025, style/responsive T-027, self-contained T-024 and atomic write T-007 are planned. The stdlib-only / Python 3.9 constraint has no item (see G2). The spec has no performance or accessibility requirement. The exported page is Turkish text in a local file, and no item checks <meta charset=utf-8> or lang=tr, so ç/ş/ğ/ı/İ can show as broken characters in a browser. See proposed items 1 and 2."
        },
        {
          "q": "Q3",
          "answer": "yes",
          "evidence": "T-028 (README: setup, one example per command, KELIME_DOSYA). The project needs no install, so no init.sh is needed."
        },
        {
          "q": "Q4",
          "answer": "n/a",
          "evidence": "`todo.py criteria` lists 13 active criteria, all '(default)'. .todo-loop/criteria contains only README.md, config.json criteria_dirs is [], and state.json criteria_log is []. There is no user or agent criterion to cover."
        }
      ]
    }
  ],
  "proposed_items": [
    {
      "category": "functional",
      "area": "core",
      "description": "The program runs on Python 3.9 and imports only standard-library modules (no install step)",
      "steps": [
        "Step 1: list every import in kelime and the kelime/ package (for example `grep -rhoE '^(from|import) [a-zA-Z_.]+' kelime kelime/ | sort -u`)",
        "Step 2: check each top-level module is in sys.stdlib_module_names of a newer Python, or is the project's own package",
        "Step 3: run `python3 -I -S -c 'import sys; print(sys.version)'` and check it is 3.9.x, or use a 3.9 interpreter",
        "Step 4: with that interpreter run `python3 -m unittest discover -s tests` and `./kelime --help` and check both exit 0",
        "Step 5: check that no requirements.txt or setup step is needed to run"
      ],
      "depends_on": [
        "T-002"
      ],
      "origin": "lens:plan-coverage#G2",
      "rationale": "spec.md Teknoloji: 'Python 3.9+, yalnızca standart kütüphane. Kurulum gerektirmez.' No item checks this. T-001 and T-003 check only the test command and the module entry point."
    },
    {
      "category": "style",
      "area": "ui/disa-aktar",
      "description": "The exported page declares UTF-8 and lang=\"tr\", and Turkish letters show correctly when the file is opened from disk",
      "steps": [
        "Step 1: add `ığdır` with meaning `şçöüĞİ` and example `Işık söndü.`",
        "Step 2: run `./kelime disa-aktar /tmp/tr.html`",
        "Step 3: check the file contains `<meta charset=\"utf-8\">` (any case) and `<html lang=\"tr\">`",
        "Step 4: open file:///tmp/tr.html in a browser, take a screenshot, check all Turkish letters show correctly with no broken characters"
      ],
      "depends_on": [
        "T-024"
      ],
      "origin": "lens:plan-coverage#Q2",
      "rationale": "The whole product is Turkish and the page is opened as a local file. Without a charset declaration some browsers decode file:// pages as windows-1252. No item checks encoding."
    },
    {
      "category": "functional",
      "area": "cli/quiz",
      "description": "Quiz answer matching uses Turkish case rules: `IŞIK` is correct for the meaning `ışık`, and `İP` is correct for `ip`",
      "steps": [
        "Step 1: add only `light` with meaning `ışık`",
        "Step 2: run `printf 'IŞIK\\n' | ./kelime quiz --adet 1` and check `Skor: 1/1`",
        "Step 3: replace it with only `rope` meaning `ip`, run `printf 'İP\\n' | ./kelime quiz --adet 1` and check `Skor: 1/1`"
      ],
      "depends_on": [
        "T-019"
      ],
      "origin": "lens:plan-coverage#Q1",
      "rationale": "The spec says answers are compared 'harf duyarsız' for a Turkish user. T-019 checks only ASCII `APPLE`, and str.lower() turns `IŞIK` into `işık`, so the answer is marked wrong."
    },
    {
      "category": "functional",
      "area": "cli/liste",
      "description": "`kelime liste --ara` matches with Turkish case rules: `--ara ILIK` finds `ılık` and `--ara İSTEK` finds `istek`",
      "steps": [
        "Step 1: add ılık lukewarm and istek wish",
        "Step 2: run `./kelime liste --ara ILIK` and check only ılık is shown",
        "Step 3: run `./kelime liste --ara İSTEK` and check only istek is shown"
      ],
      "depends_on": [
        "T-014"
      ],
      "origin": "lens:plan-coverage#Q1",
      "rationale": "T-011 applies Turkish I/ı, İ/i rules to ekle, but T-014 checks only ASCII `AP`. Search with a plain str.lower() fails for Turkish dotted and dotless i."
    },
    {
      "category": "functional",
      "area": "cli/disa-aktar",
      "description": "`kelime disa-aktar` to a path that cannot be written prints a Turkish error on stderr and exits 1 with no traceback",
      "steps": [
        "Step 1: add one word",
        "Step 2: run `./kelime disa-aktar /yok/klasor/defter.html 2>err.txt; echo $?`",
        "Step 3: check exit code 1, empty stdout, and a one-line Turkish message in err.txt that names the path",
        "Step 4: check err.txt has no 'Traceback'"
      ],
      "depends_on": [
        "T-024"
      ],
      "origin": "lens:plan-coverage#Q1",
      "rationale": "The spec requires errors on stderr with exit 1. The four disa-aktar items (T-024..T-027) cover only the happy path. The area is cli/disa-aktar so that the cli-contract lens applies (scope areas:[cli], prefix match at todo.py:338)."
    },
    {
      "category": "functional",
      "area": "cli/quiz",
      "description": "`kelime quiz --adet` with 0, a negative number or a non-number exits 2 with a Turkish usage message on stderr",
      "steps": [
        "Step 1: add two words",
        "Step 2: run `./kelime quiz --adet 0`, `--adet -3` and `--adet beş`",
        "Step 3: check each exits 2, writes nothing to stdout and prints a Turkish message on stderr",
        "Step 4: check the notebook file is unchanged"
      ],
      "depends_on": [
        "T-018"
      ],
      "origin": "lens:plan-coverage#Q1",
      "rationale": "The spec defines exit 2 for wrong usage. T-004 checks only unknown command and missing argument. No item checks invalid --adet values."
    },
    {
      "category": "functional",
      "area": "cli/quiz",
      "description": "When stdin ends before all questions are answered, the quiz stops without a traceback and prints `Skor: x/y` for the y questions that were answered",
      "steps": [
        "Step 1: add three words",
        "Step 2: run `printf 'a\\n' | ./kelime quiz --adet 3; echo $?`",
        "Step 3: check there is no traceback, the last line is `Skor: 0/1`, and the exit code is 0",
        "Step 4: check only the one answered word has a new wrong count in the file"
      ],
      "depends_on": [
        "T-020"
      ],
      "origin": "lens:plan-coverage#Q1",
      "rationale": "The quiz reads stdin. All quiz items give exactly enough answers, so input() raising EOFError is not planned."
    },
    {
      "category": "functional",
      "area": "cli/sil",
      "description": "`kelime sil` finds the word with the same Turkish case rules as ekle: `sil ELMA` removes `elma`",
      "steps": [
        "Step 1: add elma apple and ılık lukewarm",
        "Step 2: run `./kelime sil ELMA` and check exit 0 and `Silindi: ...`",
        "Step 3: run `./kelime sil ILIK` and check ılık is removed",
        "Step 4: check the file holds no words"
      ],
      "depends_on": [
        "T-016",
        "T-011"
      ],
      "origin": "lens:plan-coverage#Q1",
      "rationale": "ekle treats ELMA and elma as one word (T-011). If sil matches exactly, `sil ELMA` gives `Bulunamadı` for a word that ekle refuses as a duplicate. This is inconsistent, and no item checks it."
    },
    {
      "category": "functional",
      "area": "ui/disa-aktar",
      "description": "`kelime disa-aktar` on an empty notebook writes a page that shows `Defter boş.` instead of an empty table",
      "steps": [
        "Step 1: point KELIME_DOSYA to a missing file",
        "Step 2: run `./kelime disa-aktar /tmp/bos.html` and check exit 0",
        "Step 3: open the page in a browser and check it shows `Defter boş.` and no empty table header"
      ],
      "depends_on": [
        "T-024"
      ],
      "origin": "lens:plan-coverage#Q1",
      "rationale": "liste (T-015) and quiz (T-023) have planned empty states, but disa-aktar has none. This proposal uses the same message as liste."
    }
  ],
  "criteria_proposals": [
    {
      "criterion": "plan-atomicity",
      "change": "add-question",
      "text": "(should) Do each item's steps use only commands and code that the item itself or its depends_on items build?",
      "scope": {
        "areas": []
      },
      "rationale": "T-006, T-007 and T-008 check storage through `./kelime liste` and `./kelime ekle`. Later items build those commands, and some of those items depend on T-006. T-028 checks examples of all five commands but depends only on T-002. Q3 asks this only in general terms, and this kind of order inversion will repeat whenever a lower layer is checked through a higher one."
    },
    {
      "criterion": "plan-coverage",
      "change": "add-question",
      "text": "(should) When the spec states a cross-cutting rule once (locale or case rules, encoding, exit codes, output streams), do the items of every command that the rule affects check it?",
      "scope": {
        "areas": []
      },
      "rationale": "Turkish I/ı, İ/i rules appear only under ekle, but they also affect --ara, quiz answers and sil. The plan checks them only in T-011. This gap repeats in every localized or multi-command spec."
    }
  ]
}
```
