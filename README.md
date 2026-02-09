# Agentic SEC Filing Workflow

Multi-agent system for extracting, validating, and deduplicating material events from SEC 8-K filings with intelligent rework loops and quality gates.

## Overview

This project demonstrates a production-grade agentic workflow for processing SEC 8-K filings. It features:

- **4 specialized agents** working in orchestrated sequence
- **Quality gates** with 95% target threshold and 90% fallback
- **Intelligent rework loops** with rollback on score regression
- **ReviewAgent decision authority** for routing between rework and approval
- **Bounded retries** (max 5 iterations) to prevent infinite loops
- **Graceful degradation** to best-effort mode when retries exhausted

## Architecture

```
┌─────────────┐
│  Agent 1    │  Extracts events from 8-K filings
│ Extraction  │  → Outputs: EventRegistry (JSON)
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Agent 2    │  Evaluates completeness
│   QA        │  → Outputs: Score (0-100) + evaluation report
└──────┬──────┘
       │
       ▼
    ┌───────┐
    │Score? │
    └───┬───┘
        │
   ┌────┴─────┐
   │          │
≥95%│         │<95%
   │          │
   ▼          ▼
SUCCESS   ┌─────────────┐
          │  Agent 3    │  ReviewAgent decides:
          │  Review     │  • SEND_BACK (with recommendations)
          └──────┬──────┘  • APPROVE (proceed with warning)
                 │
            ┌────┴─────┐
            │          │
     SEND_BACK    APPROVE
            │          │
            ▼          │
       ┌─────────┐     │
       │ Rework  │     │
       │ Loop    │     │
       └────┬────┘     │
            │          │
            └────┬─────┘
                 ▼
          ┌─────────────┐
          │  Agent 4    │  Removes duplicates
          │Deduplication│  Assigns Material Loss IDs
          └─────────────┘
```

## Workflow Rules

1. **Quality Gate:** Score ≥ 95% → proceed to deduplication
2. **Rework Trigger:** Score < 95% → ReviewAgent decides
3. **ReviewAgent Authority:** 
   - Can send back to Agent 1 with targeted recommendations
   - Can approve to deduplication if gaps are minor/unfixable
4. **Rollback Protection:** If rework makes score worse, revert to previous registry
5. **Bounded Retries:** Max 5 rework iterations
6. **Fallback Logic:** After 5 tries, proceed with best-effort mode

## Data Models

All schemas are defined in `src/schemas.py` using Pydantic:

- **Event:** Single material event from 8-K filing
- **EventRegistry:** Collection of extracted events
- **QAEvaluation:** Completeness score + issues
- **ReviewDecision:** Routing decision with reasoning
- **WorkflowState:** Current execution state
- **FinalOutput:** Final results with metadata

## Project Status

**Phase 1 Complete:** ✅
- GitHub repo created
- Schema definitions complete
- Mock 8-K filing data (5 examples)
- Project structure initialized

**Phase 2 (Next):**
- Implement 4 agent modules
- Build controller/orchestrator
- Add error handling

**Phase 3 (Future):**
- Testing & edge case validation
- Documentation expansion
- Real SEC API integration

## Repository

https://github.com/gogaclawbot/agentic-sec-filing-workflow

## License

MIT (TBD)
