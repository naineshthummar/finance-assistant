[Finance Assistant](../README.md)

# Does the evidence selector help?

On this fixture a simple metric check tied the learned selector. The test does not establish that Qwen adds value over that rule. The 100 prompts share one layout, two metrics and short passages. Eighty have an answer and twenty omit it.

| Method | Correct on supported / 80 | Wrong selections on missing / 20 | Overall / 100 |
| --- | ---: | ---: | ---: |
| BM25 first passage | 80 | 20 | 80 |
| BM25 first passage with metric check | 80 | 0 | 100 |
| BM25 + MiniLM first passage | 80 | 20 | 80 |
| BM25 + MiniLM first passage with metric check | 80 | 0 | 100 |
| Live BM25 + MiniLM + v2 Qwen | 80 | 0 | 100 |
| Saved BM25 + MiniLM + v2 Qwen predictions | 80 | 0 | 100 |

[Live head-to-head run](https://github.com/naineshthummar/finance-assistant/actions/runs/49102471215) · [Hybrid run](https://github.com/naineshthummar/finance-assistant/actions/runs/49039830728) · [Cases and saved choices](../benchmarks/selector.json) · [Evaluator](../benchmarks/selector.py)

The guard abstains unless the first passage contains the normalized requested metric, revenue or net income. It was designed with knowledge of the templates. It cannot safely decide arbitrary PDF questions. The live run passed the same ranked candidates to all three methods. The saved selector used the top four hybrid passages. The earlier structured 100-question set became development data when v2 was tuned after reviewing v1 results. Neither perfect score measures general PDF accuracy.

## Reproduce

Run from the root with the server dependencies installed. Hybrid mode also needs the AI dependencies and MiniLM weights. Use the Docker command below to match the CPU environment.

    python -m benchmarks.selector
    docker build --build-arg WITH_AI=1 -t finance-eval .
    docker run --rm -v "$PWD/benchmarks:/app/benchmarks:ro" finance-eval python -m benchmarks.selector --hybrid

To rerun the model on the same retrieved candidates, mount the extracted v2 directory and set ADAPTER.

    docker run --rm -v "$PWD/benchmarks:/app/benchmarks:ro" -v "$HOME/finance-assistant-models/v2:/models/v2:ro" -e ADAPTER=/models/v2 finance-eval python -m benchmarks.selector --hybrid --live

A stronger test needs independently labeled real PDF pages with distractors, multiple years, similar line items and unanswerable questions. Freeze the retrieval rules before scoring it.

## Notebook roles

- [v1 synthetic prototype](../archive/notebooks/synthetic-v1.ipynb) trains the historical 320-example selector. It is optional.
- [v2 PDF selector](../archive/notebooks/selector-v2.ipynb) reproduces the 0.5B training progression and writes the hybrid fixture.
- [v3 annual tables](../archive/v3/experiment.ipynb) trains a separate 1.5B model. Its [evaluation](annual.md) uses different questions and scoring.
