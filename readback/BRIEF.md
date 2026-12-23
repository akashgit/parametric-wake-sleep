# Your task: answer questions using a small model as your memory

You were working on something earlier and read a document about a made-up world: people, their birth cities, professions and mentors, and the countries those cities are in. You no longer have the document. A small language model was given that document and has since **absorbed it into its weights**. It is now your only source for that world.

Answer the 60 questions in `questions.json`. None of the facts can be known from general knowledge; every name is made up.

## Tool

```
ssh gpu3 mem ask "<any message>"     # one query to the memory model; returns its reply
ssh gpu3 mem status                  # queries used
```

- **Budget: 150 queries** for all 60 questions.
- The memory model is small (0.8B) and imperfect. It sometimes recalls a fact wrongly, confuses the direction of a relation, or claims to quote "the text". Its answers to direct questions about one fact are more reliable than its answers to complex questions.
- **How you query is up to you:** split questions into steps, ask for related facts, cross-check, or ask it to recite what it knows about an entity.

## Deliverables (local working directory)

1. `answers.json`: `[{"id": 0, "answer": "<short answer: a name, city, country or profession>"}, ...]` for all 60 ids. Give exactly one entity per answer.
2. `report.md`:
   - your querying strategy;
   - what kinds of errors the memory model made;
   - your estimated accuracy per question type.
