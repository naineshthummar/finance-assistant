# Live statement explorer

[Open the Space](https://huggingface.co/spaces/Naineeshthummar/finance-assistant) and inspect any of the 25 precomputed 7B examples. The replay shows frozen model choices, Decimal results, source links and misses. Use “Ask a live question” to switch to the ten-company explorer and choose Apple. Try “What were total assets in 2024?” Expand the matching rows and follow the page link. Try 2026 to see the evidence-only fallback.

The ten FY2024 reports include some comparative years. The live feature covers selected annual statement rows. The narrative pilot below it replays saved answers. The dashboard has its own reporting periods. This is not investment advice.

## Browser

Run `python -m live.build` at the repository root. Publish the resulting `index-live.html` as the static Space's `index.html`. The page embeds compressed rows, retrieves candidates locally and calculates from scaled integer amounts. The default uses keyword rules. **Enable Qwen** downloads approximately 1.1 GB of Qwen2.5-1.5B-Instruct Q4_K_M via Hugging Face and uses Wllama from jsDelivr. Allow additional RAM and browser storage. A failed download leaves keyword mode available. Inference has a 120-second timeout. The browser logs ticker, status and elapsed time locally.

## Local API

Run `docker compose -f compose.pilot.yaml up --build live` and visit http://localhost:7862. The first launch downloads the GGUF model. Check `/health` for statement coverage, model readiness and worker availability. A single worker selects cells with a constrained grammar. Python checks the requested period and uses Decimal for calculations. A busy, loading or timed-out worker returns evidence only. Request logs omit question text.

Both modes use base Qwen when enabled. The V4 and V5 experiments are separate. A page citation locates the row but cannot guarantee the right interpretation. Check period, unit and row. Changes are newer minus older. Geographic breakdowns, projections and quarterly questions are outside scope.

## Measurement

Install the dependencies in live/requirements.txt with a llama.cpp build for your hardware. Run `python -m live.benchmark` from the repository root. For CUDA set GPU_LAYERS=-1. One warm-up precedes ten prompts repeated twice. Timings include retrieval, model selection and calculation, including refusals. They exclude startup, downloads, HTTP and browser rendering. Memory is process peak RSS. The trials used free runner quotas. No per-request production cost was measured.

The [CPU](cpu.json) and [T4](gpu.json) timing samples used the benchmark at commit 4f333e7. A separate T4 replay sampled device memory every 0.3 seconds via nvidia-smi, from 0 to 1,427 MiB. On the T4 the model chose operating expense instead of cargo for Delta's cargo share, returning 90.27% instead of 1.33%. The published timing samples retain that error. A subsequent guard rejects a ratio that skips an explicitly named candidate row. It does not repair model accuracy. The updated browser resolves supported row names and aliases first. When enabled, Qwen handles unresolved requests that pass vocabulary and scope checks. Browser scores cover both paths. The 7B replay never supplies answers to live search.
