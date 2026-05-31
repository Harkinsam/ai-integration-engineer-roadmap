# Stage 5 — ML / LLM foundations

**Roadmap:** Delivers the **Stage 5** slice in [`PRODUCT_VISION.md`](../../docs/PRODUCT_VISION.md) (RAG on **catalog text only**—no payment data in the index).

## Purpose

Ground the commerce assistant in **real catalog data** via **RAG** (and optional LLM completion)—so recommendations and answers are **verifiable** against your database, not hallucinated SKUs.

## Product slice (commerce assistant)

Build a **retrieval layer** on top of **product descriptions** (and optional FAQ/shipping policy text) from your Stage 2 schema. A typical flow: user (or agent) asks in natural language → **retrieve** grounded product snippets → optional LLM formats an answer that **only cites retrieved IDs**. See [product vision](../../docs/PRODUCT_VISION.md).

**Compliance-ish habit:** Do **not** ingest order history, emails, card tokens, or PSP payloads into the vector store. If you add “policy” text, keep it non-PII.

## Learning objectives

- ML vs inference; embeddings; context limits; chunking strategy for product fields.
- **RAG:** ingest from your **real** product table or export; embed; retrieve; evaluate bad retrievals.

## What you will produce (deliverables)

- Package e.g. `src/mentorship_lab/rag/` (name flexible): ingest pipeline or script, embed + store, query API used by FastAPI (`POST /search/semantic` or similar).
- **Vector store** (managed or local Chroma/FAISS/etc.).
- Docs: data flow diagram ingest → chunk → embed → retrieve → (optional) generate.
- Tests with **mocks/fakes** so CI does not call paid APIs on every run.

## Practice

- Optional `[project.optional-dependencies]` in `pyproject.toml` for heavy ML stacks.
- Budget/latency notes in README.

## Definition of done

- [ ] At least one path where **product text** from your system is embedded and retrievable
- [ ] Documented RAG flow (this README or `docs/`) and explicit note that **payment PII** is out of scope for the index
- [ ] Tests deterministic in CI (mocked embeddings or small fixed model)

## Evaluation rubric

Use for **self-check**; optionally walk through with a mentor using your PR as evidence.

| Criterion | Meets (anchor) |
|-----------|----------------|
| **Grounding** | Retrieved chunks map to real `product_id`s from your backend |
| **Integration** | HTTP or internal API boundary is clean |
| **Testing** | CI stable; mocks documented |
| **Ops awareness** | Cost/token/size limits discussed |
| **Documentation** | Another dev can re-run ingest for dev data |

## Pass criteria vs excellence criteria

### Pass criteria (minimum bar)

- Definition of done checklist is complete.
- RAG pipeline retrieves grounded product context.
- Tests are deterministic and CI-friendly.

### Excellence criteria (job-ready signal)

- Retrieval quality is intentionally evaluated and iterated.
- Clear boundary between product knowledge and sensitive payment data.
- Documentation enables another engineer to re-run ingest/query with confidence.

## Mentor sign-off

| Field | Value |
|-------|--------|
| Mentee | |
| Stage completed | |
| PR / commit range | |
| Mentor | |
| Date | |
