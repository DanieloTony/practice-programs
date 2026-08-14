# System Architecture & Data Flow

## Overview
The GenAR Regulatory Safety Report Generator is designed as an evidence-first, deterministic-driven AI system for authoring postmarketing regulatory reports (PADER, PSUR, DSUR). It enforces a strict boundary between deterministic numerical processing (Python) and narrative synthesis (LLM), ensuring 100% numerical fidelity and regulatory auditability.

```mermaid
flowchart TD
    subgraph Data Layer
        A[ICSR Safety Dataset - Excel/CSV] --> B[ICSRDataProcessor - src/data_processor.py]
    end

    subgraph Analytics & Evidence Layer
        B -->|Deduplicate by safetyreportid| C[Deterministic Master Analytics]
        C --> D[EvidencePacketBuilder - src/evidence.py]
        D -->|Scoped JSON Fact Packets| E[Section Evidence Packets]
    end

    subgraph Configuration & Orchestration
        F[Report Configuration - PADER / PSUR] --> G[ReportGenerator - src/report_generator.py]
        E --> G
        H[PromptManager - src/prompts.py] -->|Template Assembly| G
    end

    subgraph LLM Synthesis & Grounding
        G -->|System Prompt + Evidence Packet| I[Multi-Provider LLM Client - src/llm.py]
        I -->|Generated Section Narrative| J[GroundingVerifier - src/evidence.py]
        J -->|Score & Fact Audit| K[HumanReviewWorkflow - src/human_review.py]
    end

    subgraph Output & Evaluation
        K --> L[ReportEvaluator - src/evaluator.py]
        K --> M[ReportExporter - src/exporter.py]
        M --> N[Markdown / HTML / DOCX Deliverables]
    end
```

## Core Architectural Components

### 1. ICSR Data Processor (`src/data_processor.py`)
- **Responsibility:** Deterministic data ingestion, deduplication by `safetyreportid`, multi-dimensional statistical aggregation.
- **Key Outputs:** Deduplicated case volume, serious vs non-serious counts, seriousness criteria breakdown, demographics (age, sex, country), Preferred Term (PT) reaction frequencies, clinical outcomes, and temporal receipt trends.

### 2. Evidence Packet Builder (`src/evidence.py`)
- **Responsibility:** Isolates analytics into scoped JSON fact packets for each report section.
- **Design Principle:** The LLM receives ONLY the exact factual packet required for a section—never the raw dataset or extraneous noise.

### 3. Report Configuration Engine (`src/config.py`)
- **Responsibility:** Decouples report structure from code logic.
- **Reusability:** Defines report types (`PADER`, `PSUR`, `DSUR`) as declarative configurations mapping section IDs to required evidence keys and prompt templates.

### 4. Prompt Manager (`src/prompts.py`)
- **Responsibility:** Assembles section-specific system and user prompts with explicit grounding constraints, regulatory tone rules, and evidence JSON injection.

### 5. Multi-Provider LLM Engine (`src/llm.py`)
- **Responsibility:** Unified interface supporting OpenAI (`gpt-4o`), Anthropic (`claude-3-5-sonnet`), OpenRouter, Ollama, and a Smart Offline Deterministic LLM Generator when running without external API keys.

### 6. Grounding Verifier & Evaluator (`src/evidence.py` & `src/evaluator.py`)
- **Responsibility:** Audits generated text against master evidence facts. Verifies all numerical figures and computes grounding, metric accuracy, and factual coverage scores.

### 7. Human-in-the-Loop Workflow (`src/human_review.py`)
- **Responsibility:** Audit interface allowing expert review, section approval, flagging, manual edits, and targeted prompt-guided regenerations.

### 8. Report Exporter (`src/exporter.py`)
- **Responsibility:** Compiles final validated report into Markdown (`.md`), HTML (`.html`), and Word (`.docx`).
