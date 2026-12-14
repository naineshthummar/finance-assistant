# Filing QA architecture

```mermaid
flowchart TD
    A["Five FY2024 PDFs"] --> B["Extract text and OCR Walmart"]
    B --> C["Split by page and section"]
    C --> D["BM25"]
    C --> E["BGE small and FAISS"]
    D --> F["Reciprocal rank fusion"]
    E --> F
    F --> G["Rerank 40 and select five distinct pages"]
    G --> H["Qwen 1.5B with or without LoRA"]
    I["Seven training issuers"] --> J["2,500 cited examples"]
    J --> K["QLoRA training"]
    L["250 validation examples from PG"] --> K
    K --> H
    H --> M["Validate citations and run calculator calls"]
    M --> N["Answer or abstain"]
    N --> O["Evaluate 50 frozen questions"]
    O --> P["Precomputed browser comparison"]
```

The local API accepts custom questions. The pilot also tests a supplied-evidence condition to separate generation errors from retrieval errors. It uses the same model with matching numeric and citation checks.
