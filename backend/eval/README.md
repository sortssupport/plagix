# AI-detection evaluation

This folder contains a harness for measuring the configured AI detector (GPTZero) on labelled data. It reports precision, recall, F1, false-positive and false-negative rates, Brier score and expected calibration error, overall and broken down by language, genre, length and provider confidence.

## The dataset is not included, on purpose

A valid evaluation needs **verifiably human-written** texts, for example writing that predates 2022 or was collected with documented provenance and consent, and **AI-generated texts produced by known models with recorded prompts**. Samples written by an AI assistant and labelled "human" would make the results meaningless, so none are bundled here.

Recommended composition (at least 200 samples per class):
- languages: English plus the main languages your users write in;
- genres: student essays, research abstracts, web articles, informal writing, and **non-native English writing**, where false positives are most common;
- lengths: below 150, 150–499, 500–1499 and 1500+ words;
- AI text from several models, plus AI text edited by humans (label this separately, or exclude it from the binary metrics).

Store the dataset outside the repository if it contains student work, and make sure you have the right to send it to the provider.

## Run

```bash
cd backend
python -m eval.run_eval /path/to/data.jsonl --out eval_results.json
```

Report the **false-positive rate on human text** prominently. It is the error that harms users most.
