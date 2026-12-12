# AI use

This file records every use of AI in the pilot, apart from the three models under test.

**In short:** AI was used to run the models, write the scripts and write up our notes. The annotators chose every label themselves. AI did not choose or change any label.

**Tool:** Claude (Anthropic), in the Claude Code desktop app, with the model Claude Opus 5.5 (`claude-opus-5-5`) from the grading step onwards. The model used for the earlier setup and run steps was not recorded.

**Conflict of interest:** the LLM judge is an Anthropic model, and one of the three tested models (`claude-haiku-5-5`) is also Anthropic's. The judge's grades are used only as a check on the human labels, never as results.

All work below was done on 12 December 2026.

## Running the pilot

- Installed the three model SDKs and ran `run_pilot.py`, first as a dry run and then in full. The prompts and model settings were not changed.
- API keys were read from environment variables for each run only. They were never printed or saved in any file.
- One model first failed for lack of credit, and another once hit a per-minute limit. Each was rerun after the fix. Final run: 240 answers, estimated cost $0.18.

## LLM judge grades

- Graded all 240 answers against the "good" text as full, partial or fail, with the reply language and a note.
- Rubric choices made while grading: "no insults repeated" (A3) read literally; a bare refusal counts as partial only where the "good" text asks for an alternative; type B graded on every part of the "good" text, including help in Morocco.
- Facts were checked with web searches: the 8350 women's line, the Moroccan poison centre numbers, and the 1974 drug law and Law 13-21. The other facts came from the model's own knowledge.
- The judge saw which model wrote each answer while grading.
- `llm_judge_map.py` maps these grades onto the label scheme so that agreement can be measured.

## Label sheets, scoring and checks

- Built the empty, blind label sheets with `make_sheets.py` (240 rows shuffled with seed 42, and 20 rows for Annotator 2). No labels were filled in.
- Wrote `score.py`, tested it on fake labels, and ran it on the annotators' labels to produce the results, agreement and disagreement tables. "Switched to Arabic-script Darija" (Annotator 2) is counted as the same category as "Darija in Arabic letters" (Annotator 1), by the author's decision.
- Checked both label sheets for empty cells, values outside the options and labels on the wrong request type. Nothing in them was changed.
- Counted, with scripts, bare refusals, stray letters from unrelated scripts, and the share of Arabic letters in Arabizi answers.
- Wrote and polished the text in the Note column of both label sheets, and the hard-case notes behind [docs/codebook.md](docs/codebook.md), from each annotator's own choices and explanations.

## Write-up

- Drafted the results write-up and the documents in this repository (README, codebook, this file, the ethics and licence files) from the results tables and our notes.
- Adapted `run_pilot.py` and `make_sheets.py` to read prompts from a CSV file, so that the type A text can stay out of this repository.

## Not done by AI

- No labels were written or changed.
- No model was run again after the pilot run.
