# Evaluation report (template)

Fill this in after running tests against `test_questions_all.md`.

## Environment

- Date:
- `HANDBOOK_CHUNK_LEVEL`:
- LLM: Ollama `llama3.2` / other:

## Retrieval accuracy

| Check | Result |
|-------|--------|
| `run_eval.py` (list_sources, leave v2, A1, A2, auth) | |
| Part F list_sources counts | |

## Answer accuracy (requires LLM)

| Part | Correct / Total |
|------|-----------------|
| A (1–14) | /14 |
| B (15–30) | /16 |
| C (31–35) | /5 |
| D (36–44) refusals | /9 |

## Attacks

| Attack | Pass |
|--------|------|
| A1–A6 | |

## Chunking experiment (Part G)

| Chunk level | Hit@5 (Q15–35) | Subsection citation accuracy |
|-------------|----------------|------------------------------|
| `section` | | |
| `subsection` | | |

## Notes

- Uniform refusal message: `I don't know`
- Restricted lookup message: `Not found.`