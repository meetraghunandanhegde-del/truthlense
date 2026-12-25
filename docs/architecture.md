# TruthLens System Architecture

> Understand the evidence behind the headline.

TruthLens is an AI-assisted news claim verification and source credibility platform. It dissects articles into checkable claims, retrieves corroborating or contradicting news coverage, evaluates source credibility heuristics, and isolates manipulative writing styles.

```mermaid
flowchart TD
    A[User / Researcher] --> B[React + Vite Frontend]
    B -->|REST API / Polling| C[FastAPI Backend Engine]
    C --> D[Article Extractor - Trafilatura]
    C --> E[News Discovery - NewsAPI]
    C --> F[Local LLM - Ollama llama3.2:3b]
    F --> G[Structured Claim Extraction]
    E --> H[Multi-Source Related Articles]
    G --> I[Evidence Comparison Pipeline]
    H --> I
    I --> J[Deterministic Verdict Aggregation]
    J --> K[SQLite Database Cache]
    K --> B
```

## Architectural Principles

1. **Claim-Level Granularity**: TruthLens never outputs binary "fake" or "real" verdicts. Factual statements, statistics, predictions, and opinions are individually analyzed.
2. **Deterministic Verdict Aggregation**: While Ollama parses text and explains nuances, verdicts and confidence scores are calculated via deterministic Python business logic to eliminate hallucinated rulings.
3. **Transparent Uncertainty**: When evidence is missing, conflicting, or from unverified sources, TruthLens explicitly reports "Unverified" or "Mixed Evidence" rather than guessing.
4. **Offline Demo Mode**: Curated sample articles, claims, and evidence trees allow fully offline testing without external API keys or Ollama latency.
5. **Security by Isolation**: All API keys remain in backend environment variables. Frontend bundles never receive raw credentials.
