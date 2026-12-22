# Wingclause

An AI agent that answers questions about Canadian air passenger rights and cites the rule behind every answer.

> Not legal advice. The entries are plain-language summaries of Canadian Transportation Agency guides. If they differ from the [regulations](https://laws-lois.justice.gc.ca/eng/regulations/SOR-2019-150/), the regulations apply.

## Status

- [x] Step 1: rule entries and a tested compensation calculator
- [x] Step 2: keyword and vector search, measured on 30 questions
- [ ] Step 3: agent with tools
- [ ] Step 4: API and React chat page
- [ ] Step 5: deploy

## Run it

```
python -m venv .venv
.venv\Scripts\activate          # Mac or Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest
wingclause --hours 7 --airline large
```

## Measure the search

```
python -m wingclause.evaluate
```

Compares keyword, vector and hybrid search on 30 questions written in everyday language.

## Why the calculator is separate from the AI

Language models can get numbers wrong. The agent will decide *when* compensation applies to a question, but the amount always comes from `compensation.py`, which is tested at every threshold.
