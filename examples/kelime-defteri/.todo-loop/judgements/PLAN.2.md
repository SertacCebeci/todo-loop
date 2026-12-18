# Judgement: PLAN

- Verdict: **gap**
- At: 2026-12-18T09:53:25+00:00

I read all of spec.md (10 headings), all 40 items in todo.json (38 active, T-006 and T-018 superseded), todo-progress.md (User requests empty), PLAN.1.md, `todo.py status`/`list`/`criteria` (13 criteria, all default), and the engine's dependency logic (todo.py:643-653: a dependency on a superseded item resolves to its successors). Every PLAN.1 finding is fixed: T-006 is replaced by T-038 (path resolution only, checked by unit tests), T-018 is split into T-039 (core flow) and T-040 (default 5), T-007/T-008/T-028 now depend on the commands their steps run, T-029 covers Python 3.9 + stdlib-only, T-030..T-037 cover the error states, empty states, encoding and Turkish case rules that were missing. No gate fails. Remaining gaps: (1) Dependency closure: because T-038 uses unit tests and depends only on T-001, every command item (T-009, T-015, T-017, T-023 and all items below them) no longer reaches T-002, which creates `./kelime`; their steps all run `./kelime` (computed closure: only T-003, T-004, T-005, T-028, T-029 reach T-002). Fix in the target with `mark --depends-on`. (2) The spec's cross-cutting 'Tüm mesajlar Türkçe' rule is not checked for the exported page's visible text or for the quiz prompt, and Turkish case rules are not checked for liste sorting of capitalised words (a collation table of lowercase letters raises or misorders on `Çilek`/`İnek`). (3) T-029 checks stdlib-only at p21, before almost any code exists, and nothing re-checks it. (4) Two storage error states are unplanned: the notebook cannot be saved (KELIME_DOSYA folder missing) and the file is valid JSON but not a notebook. I propose 5 items and 1 criteria question.

## Findings

- gap plan-atomicity#Q3 — Are `depends_on` links present where an item cannot be verified before another item?
  - evidence: PLAN.1 Q3 findings are fixed: T-007 depends_on [T-038, T-009], T-008 [T-038, T-009, T-015], T-028 [T-002, T-009, T-012, T-016, T-039, T-024]; superseded deps resolve to successors (todo.py:643-653, so T-019/T-020/T-022/T-034 wait for T-039+T-040). New gap caused by the T-006 fix: T-009, T-015, T-017 and T-023 depend only on T-006 -> T-038 -> T-001, and T-038 no longer runs `./kelime`, so none of these items (nor anything below them) depends on T-002, which builds `./kelime`. I computed the transitive closure of every active item from todo.json: only T-003, T-004, T-005, T-028 and T-029 reach T-002. Every one of T-009 step 1, T-015 step 2, T-017 step 1, T-023 step 2 runs `./kelime`. Today the priorities (T-002 p20 < T-038 p40 < T-009 p70) hide this, but if T-002 is blocked or judged 'fail', T-009 becomes ready with no entry point. Fix in the target (a new item cannot fix a link): `todo.py mark T-009 --depends-on T-038,T-002`, and the same for T-015, T-017 and T-023. All other items reach T-002 through T-009.
- gap plan-atomicity#Q5 — Do each item's steps use only commands and code that the item itself or its `depends_on` items build?
  - evidence: Same root cause as Q3: T-009, T-010, T-011, T-012, T-013, T-014, T-015, T-016, T-017, T-019..T-027, T-030..T-040 (minus T-029) all run `./kelime ...` in their steps, but T-002 (which makes `./kelime` exist) is not in their depends_on closure (closure computed from todo.json; e.g. T-009 -> [T-006, T-038, T-001], T-023 -> [T-006, T-038, T-001]). Fix in the target: add T-002 to depends_on of T-009, T-015, T-017 and T-023 (`todo.py mark <id> --depends-on T-038,T-002`). Everything else is fine: T-007 step 2 uses ekle (T-009 in deps), T-013 uses --ornek (T-010 in deps), T-021 uses quiz stats (T-020 in deps), T-035 step 4 uses stored counts (T-020 in deps), T-029 step 4 runs the test suite (T-001 via T-002).
- gap plan-coverage#Q1 — Are error states and empty states planned, not only the happy path?
  - evidence: PLAN.1 Q1 gaps are now planned: unwritable export path T-033, empty export T-037, invalid --adet T-034, early end of stdin T-035, Turkish case for --ara/quiz/sil T-032/T-031/T-036. Two storage error states are still unplanned. (a) The notebook cannot be saved: KELIME_DOSYA points into a folder that does not exist; T-007's temp-file-then-os.replace in that folder raises FileNotFoundError, and no item checks for a clear exit-1 error instead of a traceback (T-033 covers this only for disa-aktar). (b) The file is valid JSON but not a notebook (`42`, `null`, `"metin"`): json.load succeeds, so the T-008 'Bozuk JSON' path is not taken and the code fails later with a traceback. See proposed items 3 and 4.
- gap plan-coverage#Q5 — When the spec states a cross-cutting rule once (locale or case rules, encoding, exit codes, output streams), do the items of every command that the rule affects check it?
  - evidence: Cross-cutting rules in spec 'Komutlar' and 'ekle': (1) 'Tüm mesajlar Türkçe': checked for top-level help T-002, per-command help T-005, usage errors T-004, --adet errors T-034, export errors T-033. Not checked for the visible text of the exported page (title, column headers, search box label/placeholder; T-024 step 3 only counts rows and columns, T-026 only filters) and not for the quiz question prompt (T-039 checks only which words were asked and the Skor line). Python 3.9 argparse prints English 'usage:', 'optional arguments', 'show this help message and exit' by default (seen in `todo.py mark --help` output), so English leaking into user-visible text is a real risk. (2) Turkish I/ı, İ/i case rules: now checked for ekle T-011, --ara T-032, quiz T-031, sil T-036, but not for liste sorting: T-012 step 1 adds only lowercase words, so a collation key built from a lowercase alphabet passes T-012 but crashes (ValueError on .index) or misorders on `Çilek`, `İnek`. (3) Exit codes and stdout/stderr: the cli-contract lens (G1, Q1; scope areas [cli]) checks them on every cli/* item at work time, and ui/disa-aktar items T-024/T-037 check exit 0 in their steps, so this is covered. (4) Stdlib-only/3.9 is a whole-program rule, but T-029 (p21, depends only on T-002) checks it when almost no code exists, and no later item re-checks it. Fix in the target: `todo.py mark T-029 --priority 235 --depends-on T-002,T-024,T-039,T-020` so it checks the finished program (or keep it and add a late re-check). Proposed items 1 and 5 close (1); proposed item 2 closes (2).

## plan-atomicity@2 — Every item is atomic and verifiable

- [G1] (must) **yes** — Each item describes one observable behavior (no "and" that joins two features).
  - evidence: PLAN.1 G1 finding fixed: T-006 is superseded by T-038 ('The storage module resolves the notebook path to KELIME_DOSYA when it is set, and to ~/.kelime-defteri.json otherwise', no missing-file clause); T-018 is superseded by T-039 (core flow, steps 1-4 only) and T-040 ('quiz without --adet asks 5 questions'). I read all 38 active items; each describes one behavior. Borderline but acceptable: T-030 (charset and lang=tr are both 'the page declares Turkish text correctly'), T-024 (export page; 'self-contained' is a property of the same page), T-008 (one error path with several assertions).
- [G2] (must) **yes** — Each item has steps that a person or agent can run and check, with an expected result.
  - evidence: Every active item has numbered steps with a command and an expected result, e.g. T-038 steps 1-3 (two unit tests + `python3 -m unittest discover -s tests`), T-040 step 3 'exactly five questions were asked and the score line is `Skor: x/5`', T-035 step 3 'last line is `Skor: 0/1`, and the exit code is 0'. T-029 step 2 needs sys.stdlib_module_names (3.10+); a newer interpreter exists at ~/.local/bin/python3.11 (`which -a python3.11`), so it is runnable. Weak but checkable: T-027 'uses the width well' (screenshot). Note: T-029 step 1's example says 'kelime and the kelime/ package', but a file `kelime` and a folder `kelime/` cannot both exist in the project root; the step is marked 'for example', so the agent can adapt it.
- [G3] (must) **yes** — No two active items describe the same behavior.
  - evidence: No two active items describe the same behavior. Close pairs differ: T-014 (ASCII case-insensitive search) vs T-032 (Turkish I/ı, İ/i in search); T-019 (trim + ASCII case) vs T-031 (Turkish case in answers); T-011 (ekle duplicate) vs T-036 (sil lookup); T-015 (liste empty) vs T-037 (export empty); T-039 vs T-040 (explicit N vs default 5). Superseded T-006/T-018 are inactive.
- [Q1] (should) **yes** — Can each item be finished in one session by an agent with no memory of earlier sessions?
  - evidence: Each item touches one command, one storage behavior or one page property of a small stdlib CLI, and each sets up its own data through KELIME_DOSYA (e.g. T-015 step 1, T-037 step 1, T-031 step 1). The two new items T-039 and T-040 are smaller than T-018 was.
- [Q2] (should) **yes** — Do fundamental items (setup, data model, core flow) have a lower priority number than polish items?
  - evidence: `todo.py list`: tests T-001 p10, CLI skeleton T-002 p20, stdlib check T-029 p21, help/usage p25-35, storage T-038/T-007/T-008 p40-60, ekle p70-90, liste p100-130, sil p140-150, quiz p160-195, export p200-220, page polish T-027 p230/T-030 p201, docs T-028 p240. Fundamental items come first. Cosmetic priority inversions (harmless, the engine waits on depends_on): T-007 p50 depends on T-009 p70; T-008 p60 depends on T-015 p130; T-034 p161 depends (via T-018) on T-040 p165.
- [Q3] (should) **no** — Are `depends_on` links present where an item cannot be verified before another item?
  - evidence: PLAN.1 Q3 findings are fixed: T-007 depends_on [T-038, T-009], T-008 [T-038, T-009, T-015], T-028 [T-002, T-009, T-012, T-016, T-039, T-024]; superseded deps resolve to successors (todo.py:643-653, so T-019/T-020/T-022/T-034 wait for T-039+T-040). New gap caused by the T-006 fix: T-009, T-015, T-017 and T-023 depend only on T-006 -> T-038 -> T-001, and T-038 no longer runs `./kelime`, so none of these items (nor anything below them) depends on T-002, which builds `./kelime`. I computed the transitive closure of every active item from todo.json: only T-003, T-004, T-005, T-028 and T-029 reach T-002. Every one of T-009 step 1, T-015 step 2, T-017 step 1, T-023 step 2 runs `./kelime`. Today the priorities (T-002 p20 < T-038 p40 < T-009 p70) hide this, but if T-002 is blocked or judged 'fail', T-009 becomes ready with no entry point. Fix in the target (a new item cannot fix a link): `todo.py mark T-009 --depends-on T-038,T-002`, and the same for T-015, T-017 and T-023. All other items reach T-002 through T-009.
- [Q4] (could) **yes** — Does each item have an `area` that matches the program structure?
  - evidence: `todo.py status` areas: cli, cli/disa-aktar, cli/ekle, cli/liste, cli/quiz, cli/sil, core, core/tests, data/depo, docs, ui/disa-aktar. They follow the commands and storage of the spec. The split of disa-aktar into ui/disa-aktar (page) and cli/disa-aktar (T-033, error path) is deliberate so cli-contract (scope areas [cli], prefix match) applies to the error path.
- [Q5] (should) **no** — Do each item's steps use only commands and code that the item itself or its `depends_on` items build?
  - evidence: Same root cause as Q3: T-009, T-010, T-011, T-012, T-013, T-014, T-015, T-016, T-017, T-019..T-027, T-030..T-040 (minus T-029) all run `./kelime ...` in their steps, but T-002 (which makes `./kelime` exist) is not in their depends_on closure (closure computed from todo.json; e.g. T-009 -> [T-006, T-038, T-001], T-023 -> [T-006, T-038, T-001]). Fix in the target: add T-002 to depends_on of T-009, T-015, T-017 and T-023 (`todo.py mark <id> --depends-on T-038,T-002`). Everything else is fine: T-007 step 2 uses ekle (T-009 in deps), T-013 uses --ornek (T-010 in deps), T-021 uses quiz stats (T-020 in deps), T-035 step 4 uses stored counts (T-020 in deps), T-029 step 4 runs the test suite (T-001 via T-002).

## plan-coverage@3 — The plan covers the whole spec

- [G1] (must) **yes** — Every section of the spec maps to at least one item (check the `source` fields).
  - evidence: Spec headings -> items by source: kelime-defteri (intro, no requirement); Teknoloji -> T-001, T-003 (+T-029 from PLAN.1); Komutlar -> T-002, T-004, T-005; ekle -> T-009, T-010, T-011; liste -> T-012, T-013, T-014, T-015, T-021; sil -> T-016, T-017; quiz -> T-019, T-020, T-022, T-023, T-039, T-040; disa-aktar -> T-024, T-025, T-026, T-027; Depolama -> T-038, T-007, T-008; Belgeler -> T-028.
- [G2] (must) **yes** — Every explicit user requirement in the spec or the conversation has an item.
  - evidence: PLAN.1 G2 finding fixed: T-029 covers 'Python 3.9+, yalnızca standart kütüphane. Kurulum gerektirmez.' Each spec sentence has an item: entry points T-002/T-003; test command T-001; exit codes 0/1/2 T-004, T-008, T-011, T-017, T-023, T-033, T-034; stderr/stdout T-004, T-008, T-011, T-017, T-033; Turkish --help T-002, T-005; Eklendi T-009; --ornek T-010; Zaten var + Turkish case T-011; alphabet order T-012; row content T-013, stats T-021; --ara T-014, T-032; Defter boş T-015; Silindi/Bulunamadı T-016/T-017; quiz flow T-039, default 5 T-040, trim/case T-019/T-031, stored counts T-020, Skor T-039, N > count T-022, empty T-023; self-contained table T-024; search box T-026; 375/1280px T-027; escaping T-025; default path + KELIME_DOSYA T-038; missing file = empty T-015/T-023/T-037; atomic write T-007; corrupt JSON T-008; README T-028. todo-progress.md 'User requests' is empty, and the conversation asked only to try the skill on this example project.
- [Q1] (should) **no** — Are error states and empty states planned, not only the happy path?
  - evidence: PLAN.1 Q1 gaps are now planned: unwritable export path T-033, empty export T-037, invalid --adet T-034, early end of stdin T-035, Turkish case for --ara/quiz/sil T-032/T-031/T-036. Two storage error states are still unplanned. (a) The notebook cannot be saved: KELIME_DOSYA points into a folder that does not exist; T-007's temp-file-then-os.replace in that folder raises FileNotFoundError, and no item checks for a clear exit-1 error instead of a traceback (T-033 covers this only for disa-aktar). (b) The file is valid JSON but not a notebook (`42`, `null`, `"metin"`): json.load succeeds, so the T-008 'Bozuk JSON' path is not taken and the code fails later with a traceback. See proposed items 3 and 4.
- [Q2] (should) **yes** — Are non-functional requirements in the spec (performance, accessibility, security, style) planned as items?
  - evidence: PLAN.1 Q2 finding fixed: stdlib/3.9 T-029, UTF-8 + lang=tr T-030. Also planned: escaping/security T-025, self-contained page T-024, responsive style T-027, atomic write T-007. The spec states no performance or accessibility requirement (the default accessibility lens applies to ui/* items at work time).
- [Q3] (should) **yes** — Is there an item for setup and run instructions (README or init.sh) if the project needs them?
  - evidence: T-028: README with setup, one runnable example per command, KELIME_DOSYA. No install is needed (spec Teknoloji), so no init.sh.
- [Q4] (should) **n/a** — Does every user or agent criterion (`todo.py criteria`, origin user or agent) that needs dedicated work have items for it?
  - evidence: `todo.py criteria` lists 13 active criteria, all '(default)'; .todo-loop/criteria holds only README.md; state.json criteria_log is []. There is no user or agent criterion.
- [Q5] (should) **no** — When the spec states a cross-cutting rule once (locale or case rules, encoding, exit codes, output streams), do the items of every command that the rule affects check it?
  - evidence: Cross-cutting rules in spec 'Komutlar' and 'ekle': (1) 'Tüm mesajlar Türkçe': checked for top-level help T-002, per-command help T-005, usage errors T-004, --adet errors T-034, export errors T-033. Not checked for the visible text of the exported page (title, column headers, search box label/placeholder; T-024 step 3 only counts rows and columns, T-026 only filters) and not for the quiz question prompt (T-039 checks only which words were asked and the Skor line). Python 3.9 argparse prints English 'usage:', 'optional arguments', 'show this help message and exit' by default (seen in `todo.py mark --help` output), so English leaking into user-visible text is a real risk. (2) Turkish I/ı, İ/i case rules: now checked for ekle T-011, --ara T-032, quiz T-031, sil T-036, but not for liste sorting: T-012 step 1 adds only lowercase words, so a collation key built from a lowercase alphabet passes T-012 but crashes (ValueError on .index) or misorders on `Çilek`, `İnek`. (3) Exit codes and stdout/stderr: the cli-contract lens (G1, Q1; scope areas [cli]) checks them on every cli/* item at work time, and ui/disa-aktar items T-024/T-037 check exit 0 in their steps, so this is covered. (4) Stdlib-only/3.9 is a whole-program rule, but T-029 (p21, depends only on T-002) checks it when almost no code exists, and no later item re-checks it. Fix in the target: `todo.py mark T-029 --priority 235 --depends-on T-002,T-024,T-039,T-020` so it checks the finished program (or keep it and add a late re-check). Proposed items 1 and 5 close (1); proposed item 2 closes (2).

## Items added

- T-041: All visible text on the exported page (title, column headers, search box label and placeholder) is Turkish
- T-042: `kelime liste` sorts words that start with a capital letter by Turkish alphabet order too, without a crash
- T-043: When the notebook file cannot be saved (its folder does not exist), `kelime ekle` prints a Turkish error that names the path on stderr and exits 1 with no traceback
- T-044: A notebook file that is valid JSON but not a notebook (`42`, `null`, `"metin"`) gives `Defter dosyası okunamadı: <yol>`, exit code 1, no traceback, and the file is left unchanged
- T-045: Each quiz question is a Turkish prompt that names the word (for example `elma ne demek?`)

## Criteria proposals

- {"criterion": "plan-atomicity", "change": "add-question", "text": "(should) Is each item that checks a whole-program rule (allowed dependencies, language version, style, message language) scheduled after the code it checks exists, or re-checked by a later item?", "scope": {"areas": []}, "rationale": "T-029 checks 'stdlib only, Python 3.9' at p21, when only the test harness and CLI skeleton exist, and no later item re-checks it, so every later import is unchecked. Any spec with a global constraint will repeat this ordering mistake."}

## Raw verdict

```json
{
  "target": "PLAN",
  "summary": "I read all of spec.md (10 headings), all 40 items in todo.json (38 active, T-006 and T-018 superseded), todo-progress.md (User requests empty), PLAN.1.md, `todo.py status`/`list`/`criteria` (13 criteria, all default), and the engine's dependency logic (todo.py:643-653: a dependency on a superseded item resolves to its successors). Every PLAN.1 finding is fixed: T-006 is replaced by T-038 (path resolution only, checked by unit tests), T-018 is split into T-039 (core flow) and T-040 (default 5), T-007/T-008/T-028 now depend on the commands their steps run, T-029 covers Python 3.9 + stdlib-only, T-030..T-037 cover the error states, empty states, encoding and Turkish case rules that were missing. No gate fails. Remaining gaps: (1) Dependency closure: because T-038 uses unit tests and depends only on T-001, every command item (T-009, T-015, T-017, T-023 and all items below them) no longer reaches T-002, which creates `./kelime`; their steps all run `./kelime` (computed closure: only T-003, T-004, T-005, T-028, T-029 reach T-002). Fix in the target with `mark --depends-on`. (2) The spec's cross-cutting 'Tüm mesajlar Türkçe' rule is not checked for the exported page's visible text or for the quiz prompt, and Turkish case rules are not checked for liste sorting of capitalised words (a collation table of lowercase letters raises or misorders on `Çilek`/`İnek`). (3) T-029 checks stdlib-only at p21, before almost any code exists, and nothing re-checks it. (4) Two storage error states are unplanned: the notebook cannot be saved (KELIME_DOSYA folder missing) and the file is valid JSON but not a notebook. I propose 5 items and 1 criteria question.",
  "blocked": null,
  "criteria": [
    {
      "id": "plan-atomicity",
      "answers": [
        {
          "q": "G1",
          "answer": "yes",
          "evidence": "PLAN.1 G1 finding fixed: T-006 is superseded by T-038 ('The storage module resolves the notebook path to KELIME_DOSYA when it is set, and to ~/.kelime-defteri.json otherwise', no missing-file clause); T-018 is superseded by T-039 (core flow, steps 1-4 only) and T-040 ('quiz without --adet asks 5 questions'). I read all 38 active items; each describes one behavior. Borderline but acceptable: T-030 (charset and lang=tr are both 'the page declares Turkish text correctly'), T-024 (export page; 'self-contained' is a property of the same page), T-008 (one error path with several assertions)."
        },
        {
          "q": "G2",
          "answer": "yes",
          "evidence": "Every active item has numbered steps with a command and an expected result, e.g. T-038 steps 1-3 (two unit tests + `python3 -m unittest discover -s tests`), T-040 step 3 'exactly five questions were asked and the score line is `Skor: x/5`', T-035 step 3 'last line is `Skor: 0/1`, and the exit code is 0'. T-029 step 2 needs sys.stdlib_module_names (3.10+); a newer interpreter exists at ~/.local/bin/python3.11 (`which -a python3.11`), so it is runnable. Weak but checkable: T-027 'uses the width well' (screenshot). Note: T-029 step 1's example says 'kelime and the kelime/ package', but a file `kelime` and a folder `kelime/` cannot both exist in the project root; the step is marked 'for example', so the agent can adapt it."
        },
        {
          "q": "G3",
          "answer": "yes",
          "evidence": "No two active items describe the same behavior. Close pairs differ: T-014 (ASCII case-insensitive search) vs T-032 (Turkish I/ı, İ/i in search); T-019 (trim + ASCII case) vs T-031 (Turkish case in answers); T-011 (ekle duplicate) vs T-036 (sil lookup); T-015 (liste empty) vs T-037 (export empty); T-039 vs T-040 (explicit N vs default 5). Superseded T-006/T-018 are inactive."
        },
        {
          "q": "Q1",
          "answer": "yes",
          "evidence": "Each item touches one command, one storage behavior or one page property of a small stdlib CLI, and each sets up its own data through KELIME_DOSYA (e.g. T-015 step 1, T-037 step 1, T-031 step 1). The two new items T-039 and T-040 are smaller than T-018 was."
        },
        {
          "q": "Q2",
          "answer": "yes",
          "evidence": "`todo.py list`: tests T-001 p10, CLI skeleton T-002 p20, stdlib check T-029 p21, help/usage p25-35, storage T-038/T-007/T-008 p40-60, ekle p70-90, liste p100-130, sil p140-150, quiz p160-195, export p200-220, page polish T-027 p230/T-030 p201, docs T-028 p240. Fundamental items come first. Cosmetic priority inversions (harmless, the engine waits on depends_on): T-007 p50 depends on T-009 p70; T-008 p60 depends on T-015 p130; T-034 p161 depends (via T-018) on T-040 p165."
        },
        {
          "q": "Q3",
          "answer": "no",
          "evidence": "PLAN.1 Q3 findings are fixed: T-007 depends_on [T-038, T-009], T-008 [T-038, T-009, T-015], T-028 [T-002, T-009, T-012, T-016, T-039, T-024]; superseded deps resolve to successors (todo.py:643-653, so T-019/T-020/T-022/T-034 wait for T-039+T-040). New gap caused by the T-006 fix: T-009, T-015, T-017 and T-023 depend only on T-006 -> T-038 -> T-001, and T-038 no longer runs `./kelime`, so none of these items (nor anything below them) depends on T-002, which builds `./kelime`. I computed the transitive closure of every active item from todo.json: only T-003, T-004, T-005, T-028 and T-029 reach T-002. Every one of T-009 step 1, T-015 step 2, T-017 step 1, T-023 step 2 runs `./kelime`. Today the priorities (T-002 p20 < T-038 p40 < T-009 p70) hide this, but if T-002 is blocked or judged 'fail', T-009 becomes ready with no entry point. Fix in the target (a new item cannot fix a link): `todo.py mark T-009 --depends-on T-038,T-002`, and the same for T-015, T-017 and T-023. All other items reach T-002 through T-009."
        },
        {
          "q": "Q4",
          "answer": "yes",
          "evidence": "`todo.py status` areas: cli, cli/disa-aktar, cli/ekle, cli/liste, cli/quiz, cli/sil, core, core/tests, data/depo, docs, ui/disa-aktar. They follow the commands and storage of the spec. The split of disa-aktar into ui/disa-aktar (page) and cli/disa-aktar (T-033, error path) is deliberate so cli-contract (scope areas [cli], prefix match) applies to the error path."
        },
        {
          "q": "Q5",
          "answer": "no",
          "evidence": "Same root cause as Q3: T-009, T-010, T-011, T-012, T-013, T-014, T-015, T-016, T-017, T-019..T-027, T-030..T-040 (minus T-029) all run `./kelime ...` in their steps, but T-002 (which makes `./kelime` exist) is not in their depends_on closure (closure computed from todo.json; e.g. T-009 -> [T-006, T-038, T-001], T-023 -> [T-006, T-038, T-001]). Fix in the target: add T-002 to depends_on of T-009, T-015, T-017 and T-023 (`todo.py mark <id> --depends-on T-038,T-002`). Everything else is fine: T-007 step 2 uses ekle (T-009 in deps), T-013 uses --ornek (T-010 in deps), T-021 uses quiz stats (T-020 in deps), T-035 step 4 uses stored counts (T-020 in deps), T-029 step 4 runs the test suite (T-001 via T-002)."
        }
      ]
    },
    {
      "id": "plan-coverage",
      "answers": [
        {
          "q": "G1",
          "answer": "yes",
          "evidence": "Spec headings -> items by source: kelime-defteri (intro, no requirement); Teknoloji -> T-001, T-003 (+T-029 from PLAN.1); Komutlar -> T-002, T-004, T-005; ekle -> T-009, T-010, T-011; liste -> T-012, T-013, T-014, T-015, T-021; sil -> T-016, T-017; quiz -> T-019, T-020, T-022, T-023, T-039, T-040; disa-aktar -> T-024, T-025, T-026, T-027; Depolama -> T-038, T-007, T-008; Belgeler -> T-028."
        },
        {
          "q": "G2",
          "answer": "yes",
          "evidence": "PLAN.1 G2 finding fixed: T-029 covers 'Python 3.9+, yalnızca standart kütüphane. Kurulum gerektirmez.' Each spec sentence has an item: entry points T-002/T-003; test command T-001; exit codes 0/1/2 T-004, T-008, T-011, T-017, T-023, T-033, T-034; stderr/stdout T-004, T-008, T-011, T-017, T-033; Turkish --help T-002, T-005; Eklendi T-009; --ornek T-010; Zaten var + Turkish case T-011; alphabet order T-012; row content T-013, stats T-021; --ara T-014, T-032; Defter boş T-015; Silindi/Bulunamadı T-016/T-017; quiz flow T-039, default 5 T-040, trim/case T-019/T-031, stored counts T-020, Skor T-039, N > count T-022, empty T-023; self-contained table T-024; search box T-026; 375/1280px T-027; escaping T-025; default path + KELIME_DOSYA T-038; missing file = empty T-015/T-023/T-037; atomic write T-007; corrupt JSON T-008; README T-028. todo-progress.md 'User requests' is empty, and the conversation asked only to try the skill on this example project."
        },
        {
          "q": "Q1",
          "answer": "no",
          "evidence": "PLAN.1 Q1 gaps are now planned: unwritable export path T-033, empty export T-037, invalid --adet T-034, early end of stdin T-035, Turkish case for --ara/quiz/sil T-032/T-031/T-036. Two storage error states are still unplanned. (a) The notebook cannot be saved: KELIME_DOSYA points into a folder that does not exist; T-007's temp-file-then-os.replace in that folder raises FileNotFoundError, and no item checks for a clear exit-1 error instead of a traceback (T-033 covers this only for disa-aktar). (b) The file is valid JSON but not a notebook (`42`, `null`, `\"metin\"`): json.load succeeds, so the T-008 'Bozuk JSON' path is not taken and the code fails later with a traceback. See proposed items 3 and 4."
        },
        {
          "q": "Q2",
          "answer": "yes",
          "evidence": "PLAN.1 Q2 finding fixed: stdlib/3.9 T-029, UTF-8 + lang=tr T-030. Also planned: escaping/security T-025, self-contained page T-024, responsive style T-027, atomic write T-007. The spec states no performance or accessibility requirement (the default accessibility lens applies to ui/* items at work time)."
        },
        {
          "q": "Q3",
          "answer": "yes",
          "evidence": "T-028: README with setup, one runnable example per command, KELIME_DOSYA. No install is needed (spec Teknoloji), so no init.sh."
        },
        {
          "q": "Q4",
          "answer": "n/a",
          "evidence": "`todo.py criteria` lists 13 active criteria, all '(default)'; .todo-loop/criteria holds only README.md; state.json criteria_log is []. There is no user or agent criterion."
        },
        {
          "q": "Q5",
          "answer": "no",
          "evidence": "Cross-cutting rules in spec 'Komutlar' and 'ekle': (1) 'Tüm mesajlar Türkçe': checked for top-level help T-002, per-command help T-005, usage errors T-004, --adet errors T-034, export errors T-033. Not checked for the visible text of the exported page (title, column headers, search box label/placeholder; T-024 step 3 only counts rows and columns, T-026 only filters) and not for the quiz question prompt (T-039 checks only which words were asked and the Skor line). Python 3.9 argparse prints English 'usage:', 'optional arguments', 'show this help message and exit' by default (seen in `todo.py mark --help` output), so English leaking into user-visible text is a real risk. (2) Turkish I/ı, İ/i case rules: now checked for ekle T-011, --ara T-032, quiz T-031, sil T-036, but not for liste sorting: T-012 step 1 adds only lowercase words, so a collation key built from a lowercase alphabet passes T-012 but crashes (ValueError on .index) or misorders on `Çilek`, `İnek`. (3) Exit codes and stdout/stderr: the cli-contract lens (G1, Q1; scope areas [cli]) checks them on every cli/* item at work time, and ui/disa-aktar items T-024/T-037 check exit 0 in their steps, so this is covered. (4) Stdlib-only/3.9 is a whole-program rule, but T-029 (p21, depends only on T-002) checks it when almost no code exists, and no later item re-checks it. Fix in the target: `todo.py mark T-029 --priority 235 --depends-on T-002,T-024,T-039,T-020` so it checks the finished program (or keep it and add a late re-check). Proposed items 1 and 5 close (1); proposed item 2 closes (2)."
        }
      ]
    }
  ],
  "proposed_items": [
    {
      "category": "style",
      "area": "ui/disa-aktar",
      "description": "All visible text on the exported page (title, column headers, search box label and placeholder) is Turkish",
      "steps": [
        "Step 1: add elma apple with --ornek \"Bir elma ye.\"",
        "Step 2: run `./kelime disa-aktar /tmp/tr-metin.html` and check exit 0",
        "Step 3: open the page in a browser and take a screenshot; check the title, the four column headers (for example Kelime, Anlam, Örnek, İstatistik) and the search box label or placeholder (for example Ara) are Turkish",
        "Step 4: run `grep -iwE 'word|meaning|example|search|stats|score' /tmp/tr-metin.html` and check that it finds no visible English text (identifiers in CSS/JS are allowed)"
      ],
      "depends_on": [
        "T-024",
        "T-026"
      ],
      "origin": "lens:plan-coverage#Q5",
      "rationale": "spec Komutlar: 'Tüm mesajlar Türkçe'. The rule is checked for help and CLI errors (T-002, T-004, T-005, T-033, T-034) but T-024..T-027 never check the language of the page text, and English headers/placeholder are a likely default."
    },
    {
      "category": "functional",
      "area": "cli/liste",
      "description": "`kelime liste` sorts words that start with a capital letter by Turkish alphabet order too, without a crash",
      "steps": [
        "Step 1: with a new KELIME_DOSYA add `elma`, `Çilek`, `İnek`, `ılık`, `Ceviz`, `şeker` (any meanings)",
        "Step 2: run `./kelime liste` and check exit 0 and no traceback",
        "Step 3: check the order is Ceviz, Çilek, elma, ılık, İnek, şeker (case-insensitive Turkish order: c < ç < e < ı < i < ş)"
      ],
      "depends_on": [
        "T-012"
      ],
      "origin": "lens:plan-coverage#Q5",
      "rationale": "The spec states Turkish case rules once (ekle) and Turkish alphabet order for liste. T-012 step 1 adds only lowercase words, so a collation table of lowercase letters passes T-012 but raises ValueError or puts capitals first for real input such as proper nouns."
    },
    {
      "category": "functional",
      "area": "data/depo",
      "description": "When the notebook file cannot be saved (its folder does not exist), `kelime ekle` prints a Turkish error that names the path on stderr and exits 1 with no traceback",
      "steps": [
        "Step 1: run `KELIME_DOSYA=/tmp/kd-yok-klasor/defter.json ./kelime ekle elma apple >out.txt 2>err.txt; echo $?` (make sure /tmp/kd-yok-klasor does not exist)",
        "Step 2: check the exit code is 1 and out.txt is empty (no `Eklendi:` line)",
        "Step 3: check err.txt is a one-line Turkish message that contains /tmp/kd-yok-klasor/defter.json and has no 'Traceback'",
        "Step 4: check /tmp/kd-yok-klasor was not created and no temp file is left behind"
      ],
      "depends_on": [
        "T-007",
        "T-009"
      ],
      "origin": "lens:plan-coverage#Q1",
      "rationale": "spec Komutlar: errors go to stderr with exit 1. T-007 writes a temp file in the notebook's folder; if that folder is missing, tempfile/os.replace raise FileNotFoundError. T-033 covers this failure only for disa-aktar; no item covers it for saving the notebook (ekle, sil, quiz all save)."
    },
    {
      "category": "functional",
      "area": "data/depo",
      "description": "A notebook file that is valid JSON but not a notebook (`42`, `null`, `\"metin\"`) gives `Defter dosyası okunamadı: <yol>`, exit code 1, no traceback, and the file is left unchanged",
      "steps": [
        "Step 1: write `42` to $KELIME_DOSYA and note its checksum",
        "Step 2: run `./kelime liste 2>err.txt; echo $?` and check exit 1, `Defter dosyası okunamadı: <yol>` on stderr and no 'Traceback'",
        "Step 3: run `./kelime ekle a b` and check exit 1 and the same message",
        "Step 4: repeat steps 2-3 with the file content `null` and `\"metin\"`",
        "Step 5: check the checksum is unchanged after each run"
      ],
      "depends_on": [
        "T-008"
      ],
      "origin": "lens:plan-coverage#Q1",
      "rationale": "T-008 checks only text that json.load rejects (`{bozuk`). JSON that parses but has the wrong shape passes json.load and then fails with AttributeError/TypeError tracebacks, and an ekle could then overwrite the user's file. The spec requires the 'Defter dosyası okunamadı' error and 'dosyaya dokunulmaz' for a bad notebook file."
    },
    {
      "category": "functional",
      "area": "cli/quiz",
      "description": "Each quiz question is a Turkish prompt that names the word (for example `elma ne demek?`)",
      "steps": [
        "Step 1: with a new KELIME_DOSYA add only elma apple",
        "Step 2: run `printf 'apple\\n' | ./kelime quiz --adet 1 >out.txt; echo $?` and check exit 0",
        "Step 3: check the question line in out.txt contains `elma` and is Turkish",
        "Step 4: check out.txt has no English prompt words (`grep -iwE 'meaning|answer|score|question|correct|wrong' out.txt` finds nothing)"
      ],
      "depends_on": [
        "T-039"
      ],
      "origin": "lens:plan-coverage#Q5",
      "rationale": "spec Komutlar: 'Tüm mesajlar Türkçe'. T-039 and T-040 check which words are asked and the `Skor:` line, but no item checks the language of the question prompt or the per-answer feedback."
    }
  ],
  "criteria_proposals": [
    {
      "criterion": "plan-atomicity",
      "change": "add-question",
      "text": "(should) Is each item that checks a whole-program rule (allowed dependencies, language version, style, message language) scheduled after the code it checks exists, or re-checked by a later item?",
      "scope": {
        "areas": []
      },
      "rationale": "T-029 checks 'stdlib only, Python 3.9' at p21, when only the test harness and CLI skeleton exist, and no later item re-checks it, so every later import is unchecked. Any spec with a global constraint will repeat this ordering mistake."
    }
  ]
}
```
