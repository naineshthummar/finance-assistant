# Design decisions

The research question is whether a system can find the right filing page, read the right period and return a verifiable answer. The [live explorer](../live/README.md) handles a narrower task using extracted statement rows. The saved experiments evaluate retrieval and generation separately.

## Why combine keyword and semantic retrieval?

BM25 rewards exact line items and filing terms. BGE can retrieve related wording when the question uses a different phrase. Reciprocal rank fusion combines ranks without assuming that cosine similarity and BM25 share a scale. The pipeline reranks up to 40 passages and returns five distinct pages. Reserving a primary statement can help with line items but displace a useful footnote. The lexical baseline also uses section hints and primary reservations.

On the [additional issuers](../pilot/newco-protocol.md), the reference page appeared in the top five for 44 of 50 answerable questions. That result measures evidence availability. It does not show that the model selected the correct row.

## Why use a calculator?

The model selects rows, periods and an operation. The Python executor uses Decimal and preserves the page and units. A correct division can still answer the wrong question. During a T4 run, the model chose operating expense instead of cargo revenue for Delta. A regression test now rejects that substitution. The [timing samples](../live/gpu.json) retain the original failure.

## Does LoRA justify its cost?

Constrained decoding enforces a response format without training. LoRA can also change the content selected. In the [25-question comparison](../pilot/baselines/table.md), constrained base returned nine correct checked answers with a matching page and V4 returned seven (paired p = 0.50). This small sample establishes no winner. V4 remains the reference adapter for historical comparisons. The [single V5 run](../train/v5/README.md) gave mixed results. The browser uses a rule-based default with optional base Qwen.

## What comes next?

Collect [independent labels](../review/README.md) before revising the key. Freeze a new evaluation before changing retrieval again. Prioritize wrong-period and wrong-row errors and report refusals alongside citation accuracy. Run additional seeds and LoRA ablations only after the validation task reflects real filing excerpts.
