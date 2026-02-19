# 8-K Loss Event Extraction & Quantification Workflow

## Complete Reference Documentation

**Version:** 2.0  
**Last Updated:** 2026-02-13  
**Pipeline:** 11 Steps (Steps 0 → 10, including Step 7.5)

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Pipeline Architecture](#2-pipeline-architecture)
3. [Core Concepts & Terminology](#3-core-concepts--terminology)
4. [Step 0 — Loss Control Event Record](#4-step-0--loss-control-event-record)
5. [Step 1 — Event Extraction & Loss Categorization](#5-step-1--event-extraction--loss-categorization)
6. [Step 2 — Quality Assurance](#6-step-2--quality-assurance)
7. [Step 3 — Routing Decision](#7-step-3--routing-decision)
8. [Step 4 — Review](#8-step-4--review)
9. [Step 5 — Event Deduplication](#9-step-5--event-deduplication)
10. [Step 6 — Frequency Scaler](#10-step-6--frequency-scaler)
11. [Step 7 — Loss Evidence Research](#11-step-7--loss-evidence-research)
12. [Step 7.5 — Loss Record Deduplication & Merge](#12-step-75--loss-record-deduplication--merge)
13. [Step 8 — Financial Loss Inflation Adjustment](#13-step-8--financial-loss-inflation-adjustment)
14. [Step 9 — Loss Financial Equivalent Conversion](#14-step-9--loss-financial-equivalent-conversion)
15. [Step 10 — Loss Aggregation](#15-step-10--loss-aggregation)
16. [Loss Category Taxonomy](#16-loss-category-taxonomy)
17. [Magnitude Scale Reference](#17-magnitude-scale-reference)
18. [Safety Rails & Error Handling](#18-safety-rails--error-handling)
19. [JSON Record Chain](#19-json-record-chain)
20. [Design Rationale](#20-design-rationale)

---

## 1. Executive Summary

### What This Workflow Does

This workflow extracts, validates, enriches, and quantifies **material loss events** from SEC 8-K filings. It transforms raw regulatory filings into a structured, deduplicated, inflation-adjusted, financially-quantified loss database.

### Why It Matters

8-K filings are a company's legal obligation to report material events — but they're unstructured text, inconsistently formatted, and often incomplete about the full scope of losses. A single event (like a pipeline explosion) may trigger losses across multiple categories (operational shutdown, environmental cleanup, safety injuries, regulatory fines, stock price drop) — and these losses are often spread across multiple filings, press releases, regulatory actions, and news reports over months or years.

This workflow:
1. **Extracts** events from 8-K filings and classifies them by loss category
2. **Validates** extractions against the original filing text for accuracy
3. **Deduplicates** events that appear in multiple filings
4. **Enriches** each event with additional loss information from online sources
5. **Merges** duplicate loss records into single authoritative records
6. **Scales** event frequency to a specific company's risk profile (Xcel Energy)
7. **Inflation-adjusts** financial losses to a common year (2025 USD)
8. **Converts** non-financial losses (trust, environmental, operational, safety) into financial equivalents
9. **Aggregates** all loss components into a single total loss figure per event

### The End Product

A complete loss database where each event has:
- A unique Material Loss ID
- Classification across 10 loss categories with the primary identified
- A frequency estimate specific to the target company
- An inflation-adjusted financial loss figure
- Financial equivalents for non-financial impacts
- A total aggregated loss in 2025 USD
- Full audit trail of sources, merge decisions, and methodology

---

## 2. Pipeline Architecture

### High-Level Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                     PHASE I: EXTRACTION & VALIDATION                    │
│                                                                         │
│  ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐ │
│  │ Step 0   │──→│ Step 1   │──→│ Step 2   │──→│ Step 3   │──→│ Step 5   │ │
│  │ Control  │   │ Extract  │   │ QA       │   │ Route    │   │ Dedup   │ │
│  │ Record   │   │ & Classify│  │ & Verify │   │ Decision │   │ Events  │ │
│  └─────────┘   └─────────┘   └─────────┘   └────┬─────┘   └─────────┘ │
│                     ▲                            │                       │
│                     │           Score < 95%      │                       │
│                     │                ┌───────────┘                       │
│                     │                ▼                                   │
│                     │          ┌─────────┐                               │
│                     │          │ Step 4   │                               │
│                     │          │ Review   │                               │
│                     │          │ (Agent 3)│                               │
│                     │          └────┬─────┘                               │
│                     │               │                                    │
│                     │    ┌──────────┴──────────┐                         │
│                     │    │ SEND_BACK            │ APPROVE                │
│                     └────┤ (with recommendations)│──→ Step 5             │
│                          │ (max 5 reworks)      │    (with warnings)     │
│                          └─────────────────────┘                         │
├─────────────────────────────────────────────────────────────────────────┤
│                PHASE II: ENRICHMENT & QUANTIFICATION                    │
│                                                                         │
│  ┌─────────┐   ┌─────────┐   ┌──────────┐   ┌─────────┐               │
│  │ Step 6   │──→│ Step 7   │──→│ Step 7.5  │──→│ Step 8   │              │
│  │ Frequency│   │ Evidence │   │ Loss Rec  │   │ Inflation│              │
│  │ Scaler   │   │ Research │   │ Dedup &   │   │ Adjust   │              │
│  │(Xcel)    │   │ (Loop)   │   │ Merge     │   │ (CPI-U)  │              │
│  └─────────┘   └─────────┘   └──────────┘   └─────────┘               │
│                                                      │                  │
│                                                      ▼                  │
│                                  ┌─────────┐   ┌──────────┐            │
│                                  │ Step 10  │←──│ Step 9    │            │
│                                  │ Loss     │   │ Financial │            │
│                                  │ Aggreg.  │   │ Equivalent│            │
│                                  └─────────┘   └──────────┘            │
│                                       │                                 │
│                                       ▼                                 │
│                              ┌─────────────────┐                        │
│                              │  FINAL OUTPUTS   │                        │
│                              │  .json + .docx   │                        │
│                              │  + .xlsx          │                        │
│                              └─────────────────┘                        │
└─────────────────────────────────────────────────────────────────────────┘
```

### Two Distinct Phases

**Phase I (Steps 0-5): Extraction & Validation**
- Goal: Get events out of 8-K filings accurately
- Agents: ExtractionAgent, QAAgent, ReviewAgent, DeduplicationAgent
- Key feature: Quality loop with bounded retries and rollback protection
- Output: Deduplicated, validated event registry with loss categorization

**Phase II (Steps 6-10): Enrichment & Quantification**
- Goal: Turn events into quantified, comparable loss figures
- Process: Sequential enrichment pipeline (each step adds fields)
- Key feature: Append-only JSON chain — each step preserves all prior fields
- Output: Total loss per event in 2025 USD

### Data Flow Principle: Append-Only Enrichment

Every step reads the previous step's JSON output and produces its own JSON with **all prior fields preserved plus new fields appended**. No data is removed or overwritten. This creates a full audit trail where you can trace any final value back through the entire chain.

```
Step 0: {filing metadata}
Step 1: {filing metadata} + {events with loss details}
Step 5: {all above} + {material_loss_id, merge_log}
Step 6: {all above} + {frequency qualifier, frequency value}
Step 7: {all above} + {loss_records from 8-K + online}
Step 7.5: {all above} + {merged_loss_records, dedup_stats}
Step 8: {all above} + {inflation_adjusted values}
Step 9: {all above} + {financial_equivalent_conversion}
Step 10: {all above} + {aggregation totals}
```

---

## 3. Core Concepts & Terminology

### Event vs. Loss Record vs. Loss Detail

These three levels of granularity are critical to understanding the data model:

**Event** — A discrete material incident reported in an 8-K filing.
- Example: "Marshall Fire wildfire, December 30, 2021"
- Has one `event_id`, one `material_loss_id` (after dedup)
- Can span multiple loss categories
- Identified in Step 1, deduplicated in Step 5

**Loss Detail** (Step 1 only) — A per-category loss description extracted directly from the 8-K filing text.
- Example: "Company disclosed $45M in restoration costs" (operational category)
- Extracted by Agent 1 in Step 1
- Limited to what's explicitly stated in the filing
- Replaced by more comprehensive Loss Records in Step 7

**Loss Record** (Steps 7 and 7.5) — A sourced loss description for a specific event + category, from any source.
- Example: "EPA enforcement cited contamination of 12 acres of wetland" (environmental, from EPA.gov)
- Can come from 8-K filing (source_type: "8k_filing") or online research (source_type: "online_research")
- Multiple records per event per category before dedup (Step 7)
- Merged into one authoritative record per category in Step 7.5

### Loss Categories (10-Category Taxonomy)

Used in Steps 1-5 for **event classification**:

| Category | What It Covers |
|---|---|
| operational | Outages, equipment failure, plant trips, pipeline rupture, service disruption, supply chain failures |
| safety | Employee/public injury or fatality, OSHA/PHMSA/NTSB involvement |
| environmental | Spill/release, contamination, wildfire, cleanup/remediation |
| legal_litigation | Lawsuits, class actions, settlements/judgments, consent decrees |
| regulatory_compliance | Fines, enforcement, rate case disallowances, compliance failures |
| financial_market | Impairments, write-downs, credit losses, hedging/commodity losses |
| credit_counterparty | Borrower default, counterparty failure, collateral shortfall |
| cyber_technology | Cyber incidents, ransomware, data breach, system compromise |
| strategic_business | Project cancellation, failed expansion, major customer loss |
| reputation_trust | Public backlash, brand damage, political blowback |

### Assessment Categories (5-Category Framework)

Used in Steps 7-10 for **loss quantification**:

| Category | What It Measures |
|---|---|
| Financial | Direct reported dollar losses (from filings, disclosures, settlements) |
| Trust | Reputation, media coverage, market confidence, stock price impact |
| Environmental | Ecological damage, contamination, cleanup scope |
| Operational | Business disruption severity, IT/cyber impact, service interruption |
| Safety | Human harm: injuries, fatalities, safety response required |

**Why two frameworks?** The 10-category taxonomy captures the *nature* of the event (what went wrong). The 5-category framework captures the *impact dimensions* (what it cost across different impact areas). A single `operational` event can have Financial, Trust, Environmental, Operational, AND Safety impacts.

### Material Loss ID

A unique identifier assigned in Step 5 (Deduplication) that persists through the rest of the pipeline. Format: `ML-001`, `ML-002`, etc. This is the canonical event identifier for all downstream analysis.

### Qualifier Flags

Boolean flags (`"Yes"` / `"No"`) that classify events for frequency scaling:

- `investor_owned_utility_industry` — Is this an investor-owned utility?
- `gas_transmission_gt` — Gas transmission pipeline involved?
- `hazardous_liquid_hl` — Hazardous liquid pipeline involved?
- `sp_500` — Is the company in the S&P 500?

---

## 4. Step 0 — Loss Control Event Record

### Purpose

Create a **Stage 0 audit anchor** for every 8-K filing before any extraction begins. This establishes the baseline of what filings entered the pipeline, enabling downstream reconciliation (did we miss any filings? did extraction skip any?).

### Role

Pre-extraction record initialization (no agent — controller/ingestion logic).

### Input

Raw 8-K filing metadata: URLs, filing dates, company identifiers.

### Process

1. For each 8-K filing to be processed:
   - Assign a unique `filing_id`
   - Record company name, ticker, filing date, URL
   - Parse the filing cover page for `items_reported` (which 8-K items are disclosed)
   - Set `stage: 0`, `status: "pending_extraction"`
2. Create workflow-level record with unique `workflow_id`

### Key Design Decisions

- **Why a separate step?** Without it, there's no way to know if Step 1 missed a filing entirely. The control record is the "guest list" — extraction is checking them in.
- **Items reported field:** Parsing item numbers from the cover page gives Step 2 (QA) a completeness check — if the filing reports Item 2.06 but no event was extracted for it, that's a gap.

### Output Schema

```json
{
  "workflow_id": "wf-uuid-001",
  "created_at": "2026-02-13T04:00:00Z",
  "filings": [
    {
      "filing_id": "fil-001",
      "company_name": "Xcel Energy Inc.",
      "ticker": "XEL",
      "filing_date": "2023-03-15",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/...",
      "filing_type": "8-K",
      "items_reported": ["Item 2.02", "Item 7.01", "Item 9.01"],
      "stage": 0,
      "status": "pending_extraction",
      "notes": ""
    },
    {
      "filing_id": "fil-002",
      "company_name": "Xcel Energy Inc.",
      "ticker": "XEL",
      "filing_date": "2023-06-22",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/...",
      "filing_type": "8-K",
      "items_reported": ["Item 8.01"],
      "stage": 0,
      "status": "pending_extraction",
      "notes": ""
    }
  ]
}
```

### Output File

`Step_0_Loss_Control_Event_Record.json`

---

## 5. Step 1 — Event Extraction & Loss Categorization

### Purpose

Extract all material events from 8-K filings and classify each event's losses across the 10-category taxonomy. This is where raw filing text becomes structured data.

### Role

**ExtractionAgent (Agent 1)** — The extraction workhorse.

### Input

- `Step_0_Loss_Control_Event_Record.json`
- Raw 8-K filing text (fetched from filing URLs)

### Process

```
FOR each filing in Step_0_record.filings:
  1. Fetch filing text from filing_url
  2. Parse filing structure (item headers, exhibit references)
  3. FOR each material event identified in the filing:
     a. Extract core fields:
        - event_date (when the event occurred, NOT the filing date)
        - event_type (8-K item number: "Item 2.02", "Item 7.01", etc.)
        - event_name (short descriptive name, e.g., "Marshall Fire Wildfire")
        - description (paragraph summary of what happened)
        - impact (stated or implied financial/operational impact)
     b. Determine is_loss_event:
        - TRUE if the event describes or implies material losses
        - FALSE for routine disclosures (e.g., director appointment, earnings call scheduling)
     c. IF is_loss_event == TRUE:
        - Scan filing text for loss information in each of the 10 categories
        - For each category where losses are mentioned:
          → Create a LossDetail record
          → Extract the description of losses IN THE FILING'S OWN WORDS
          → Extract estimated_amount if a dollar figure is stated
        - Flag exactly ONE category as is_primary_loss = true
          (the category that represents the dominant/largest loss)
     d. Assign confidence score (0.0 to 1.0):
        - 0.9+ = clear, explicit event with stated figures
        - 0.7-0.9 = event is clear but amounts are estimated/implied
        - 0.5-0.7 = event is ambiguous or losses are indirect
        - <0.5 = low confidence, event may be misinterpreted
     e. Set qualifier flags (investor_owned_utility_industry, gas_transmission_gt, 
        hazardous_liquid_hl, sp_500) based on company and event characteristics
  4. Update filing status from "pending_extraction" to "extracted"
  NEXT filing
```

### Hybrid Rework Mode

When Agent 1 is called back from Step 4 (ReviewAgent sends it back), it operates in **hybrid rework mode**:

- **Re-extract ONLY** the filings flagged in `Step_4_Review_Decision_Output.flagged_filings`
- **Preserve** all events from non-flagged filings (don't re-process what's already validated)
- Apply Agent 3's specific recommendations (e.g., "look for Item 2.06 event", "recategorize evt-007")
- Increment `extraction_iteration`

This prevents rework from accidentally degrading previously-good extractions.

### Critical Rules

1. **Extract from the filing text, not from prior knowledge.** The description and loss_details must reflect what the 8-K actually says, not what you know about the event from other sources. (Online enrichment happens later in Step 7.)

2. **One primary loss per event.** Every loss event must have exactly one `is_primary_loss = true` among its loss_details. This doesn't mean other categories don't matter — it means one is dominant.

3. **event_date ≠ filing_date.** The filing_date is when the 8-K was filed with the SEC. The event_date is when the underlying incident occurred. These can differ by days, weeks, or months.

4. **Loss details must use filing language.** If the filing says "approximately $42 million in restoration costs," the loss_detail description should say that — not "restoration costs of $45M" (accuracy matters, Step 2 will check this).

### Output Schema

```json
{
  "workflow_id": "wf-uuid-001",
  "extraction_iteration": 1,
  "total_filings_processed": 5,
  "events": [
    {
      "event_id": "evt-001",
      "filing_id": "fil-001",
      "company_name": "Xcel Energy Inc.",
      "ticker": "XEL",
      "filing_date": "2023-03-15",
      "event_date": "2021-12-30",
      "event_type": "Item 7.01",
      "event_name": "Marshall Fire Wildfire Losses",
      "description": "Xcel Energy disclosed updated estimates for losses related to the Marshall Fire wildfire that began December 30, 2021...",
      "impact": "Company recorded pre-tax charges of $894.4 million for estimated wildfire-related liabilities",
      "source_filing_url": "https://www.sec.gov/Archives/edgar/data/...",
      "confidence": 0.95,
      "is_loss_event": true,
      "primary_loss_category": "environmental",
      "loss_details": [
        {
          "category": "environmental",
          "description": "Filing states losses related to wildfire destruction affecting approximately 1,000 homes and structures in unincorporated Boulder County",
          "estimated_amount": "$894.4 million (total pre-tax charge including all categories)",
          "is_primary_loss": true
        },
        {
          "category": "legal_litigation",
          "description": "Filing references pending lawsuits from affected homeowners and Boulder County",
          "estimated_amount": null,
          "is_primary_loss": false
        },
        {
          "category": "regulatory_compliance",
          "description": "Filing notes ongoing investigation by Colorado Public Utilities Commission regarding gas line maintenance",
          "estimated_amount": null,
          "is_primary_loss": false
        }
      ],
      "investor_owned_utility_industry": "Yes",
      "gas_transmission_gt": "Yes",
      "hazardous_liquid_hl": "No",
      "sp_500": "Yes"
    }
  ]
}
```

### Output File

`Step_1_Event_Extraction_Output.json`

---

## 6. Step 2 — Quality Assurance

### Purpose

Verify that Step 1's extraction is accurate, complete, and properly structured. This is the quality gate that determines whether the extraction is good enough to proceed or needs rework.

### Role

**QAAgent (Agent 2)** — The verifier.

### Input

- `Step_1_Event_Extraction_Output.json`
- Original 8-K filing text/URLs (for cross-reference)

### Process

The QA evaluation runs five verification passes:

#### Pass 1: Schema Compliance
- All required fields populated (no nulls where required)
- Valid enum values (loss categories, filing status)
- Proper data types (confidence is 0-1 float, dates are YYYY-MM-DD)
- event_id is unique across all events

#### Pass 2: Completeness Check
- Cross-reference Step 0 `items_reported` against extracted events
- If filing lists Item 2.06 but no event has `event_type: "Item 2.06"`, that's a gap
- Check for filings that yielded zero events (was the filing truly empty, or did extraction miss?)
- Verify `total_filings_processed` matches actual filing count

#### Pass 3: Loss Accuracy Verification (Critical — NEW)

This is the most important QA check. For each event:

```
FOR each event where is_loss_event == true:
  FOR each loss_detail in event.loss_details:
    1. FETCH the original 8-K filing text from source_filing_url
    2. SEARCH the filing text for the content described in loss_detail.description
    3. VERIFY:
       a. Does the description accurately reflect what the filing says?
          - Flag hallucinated descriptions (not found in filing)
          - Flag misquoted amounts
          - Flag misattributed categories
       b. Does estimated_amount match the filing's stated figure?
          - "$45M" in extraction but "$42M" in filing → accuracy issue
          - Amount not found in filing at all → potential hallucination
       c. Is is_loss_event classification correct?
          - Routine disclosures classified as loss events → false positive
          - Material losses classified as non-loss → false negative
       d. Is primary_loss_category the most appropriate?
          - If the dominant loss is clearly regulatory but tagged operational → wrong
    4. Record findings as LossAccuracyIssue with severity:
       - minor: small discrepancy, doesn't change conclusions
       - major: wrong amount or category, affects downstream analysis
       - critical: hallucinated content or completely wrong classification
  NEXT loss_detail
NEXT event
```

#### Pass 4: Loss Categorization Structure
- Every `is_loss_event == true` event has `primary_loss_category` set
- Every `is_loss_event == true` event has at least one `loss_detail`
- Exactly one `loss_detail` has `is_primary_loss == true` per event
- `primary_loss_category` matches the category of the `is_primary_loss == true` detail
- Categories are sensible given the event description

#### Pass 5: Cross-Event Consistency
- No duplicate events from the same filing (same event_date + event_type + filing_id)
- Date sanity: event_date is not in the future, not before the company existed
- Events that look like duplicates across filings are flagged (for Step 5 to handle)
- Confidence scores are calibrated (not all 0.99, not all 0.50)

### Scoring Methodology

The score (0-100) is computed as:

```
Base score: 100
Deductions:
  - Critical accuracy issue: -10 per issue
  - Major accuracy issue: -5 per issue
  - Minor accuracy issue: -1 per issue
  - Missing event (from items_reported): -5 per event
  - Schema violation: -3 per violation
  - Structural issue (missing primary, etc.): -2 per issue
  - Cross-event inconsistency: -2 per issue
Floor: 0
```

### Output Schema

```json
{
  "workflow_id": "wf-uuid-001",
  "evaluation_date": "2026-02-13T04:15:00Z",
  "score": 87.5,
  "issues": [
    "Event evt-003: estimated_amount '$45M' not found in filing text; filing states 'approximately $42 million'",
    "Event evt-007: classified as operational but filing describes regulatory enforcement action",
    "Filing fil-004 reports Item 2.06 but no corresponding event was extracted"
  ],
  "completeness_assessment": "4 of 5 filings fully extracted. Filing fil-004 has an unextracted Item 2.06 event. Overall good coverage with accuracy issues on 2 events.",
  "missing_event_types": ["Item 2.06 (fil-004)"],
  "loss_accuracy_issues": [
    {
      "event_id": "evt-003",
      "field": "loss_details[0].estimated_amount",
      "extracted_value": "$45M",
      "filing_value": "approximately $42 million",
      "severity": "major"
    },
    {
      "event_id": "evt-005",
      "field": "loss_details[1].description",
      "extracted_value": "Company disclosed environmental remediation costs of $12M",
      "filing_value": "[not found in filing text]",
      "severity": "critical"
    }
  ],
  "loss_categorization_issues": [
    {
      "event_id": "evt-007",
      "issue": "primary_loss_category is 'operational' but filing describes CPUC enforcement action and fine — should be 'regulatory_compliance'",
      "severity": "major"
    }
  ]
}
```

### Output File

`Step_2_QA_Evaluation_Output.json`

---

## 7. Step 3 — Routing Decision

### Purpose

Deterministic routing based on QA score. No agent involved — this is controller logic.

### Logic

```
IF step2_output.score >= 95.0:
  → ROUTE to Step 5 (Deduplication)
  → Status: "qa_passed"

ELSE:
  → ROUTE to Step 4 (ReviewAgent)
  → Status: "reviewing"
```

### Why 95%?

The threshold is set high because downstream steps (especially Steps 7-10) depend on accurate event data. Errors compound: a wrong loss category in Step 1 leads to wrong evidence research in Step 7, wrong magnitude in Step 7, wrong financial equivalent in Step 9, and a wrong total in Step 10. Catching errors early is exponentially cheaper than fixing them late.

### No Output File

Step 3 is a routing decision, not a data transformation. It updates `WorkflowState.status` but doesn't produce its own JSON.

---

## 8. Step 4 — Review

### Purpose

When QA score is below 95%, a ReviewAgent examines the QA report and original filings to make an **intelligent routing decision** — not just a mechanical retry.

### Role

**ReviewAgent (Agent 3)** — THE DECISION MAKER. This agent has the authority to:
- Send work back to Agent 1 with specific, actionable recommendations
- Override the 95% threshold and approve anyway if gaps are minor or unfixable
- Make judgment calls that a score threshold alone cannot

### Input

- `Step_1_Event_Extraction_Output.json` (what was extracted)
- `Step_2_QA_Evaluation_Output.json` (what's wrong)
- Original 8-K filing text/URLs (to verify independently)

### Process

```
1. READ the QA report:
   - What specific issues were found?
   - How severe are they? (critical vs. minor)
   - Are the issues concentrated in specific filings or spread across all?

2. INDEPENDENTLY VERIFY by reading original filings:
   - Does the QA agent's assessment hold up?
   - Are there issues the QA agent missed?
   - Are any "issues" actually false positives?

3. ASSESS fixability:
   - Can Agent 1 realistically fix these issues with another pass?
   - Are the issues about extraction quality (fixable) or inherent filing ambiguity (not fixable)?
   - Would rework likely improve the score, or just change which issues exist?

4. DECIDE:
   
   Option A: SEND_BACK_TO_AGENT_1
   - When: Gaps are fixable AND critical to downstream analysis
   - Must provide: specific recommendations for each flagged filing/event
   - Examples:
     * "Re-extract fil-004: missed Item 2.06 event entirely"
     * "Correct evt-007: recategorize from operational to regulatory_compliance"
     * "Update evt-003 estimated_amount: filing says '$42M', not '$45M'"
   
   Option B: APPROVE_TO_DEDUPLICATION
   - When: Gaps are minor (won't materially affect downstream) OR unfixable (inherent ambiguity)
   - Score logged as "approved_by_review_agent" with override justification
   - Proceeds to Step 5 with warning flags
   - Examples:
     * Score 93% but all issues are minor amount discrepancies within rounding
     * Score 88% but the critical issues are in filings with genuinely ambiguous language
     * Previous rework attempt didn't improve the score
```

### Why This Matters

A pure score-based retry (send back if < 95%, keep looping) is brittle:
- It can loop forever on ambiguous filings
- It can't distinguish fixable from unfixable issues
- It can't tell the difference between "close enough" and "fundamentally wrong"

Agent 3 adds **judgment**. It understands context, weighs tradeoffs, and makes the call a human reviewer would make.

### Rework Loop Safety

```
IF rework_count >= 5:
  → FORCE APPROVE with best-effort flag
  → Prefer the iteration with the highest QA score
  → If current score >= 90%, proceed normally
  → If current score < 90%, proceed with severe warnings

IF rework score < previous score:
  → ROLLBACK to previous_step1_output
  → Agent 3 reviews the rollback and may approve the previous version
```

### Output Schema

```json
{
  "workflow_id": "wf-uuid-001",
  "review_date": "2026-02-13T04:20:00Z",
  "decision": "SEND_BACK_TO_AGENT_1",
  "reasoning": "Two fixable issues: fil-004 has an entirely missed event (Item 2.06 disposal of assets), and evt-007 has a clear miscategorization. Both are straightforward to fix and will materially improve downstream accuracy.",
  "recommendations": [
    "Re-extract filing fil-004: Item 2.06 describes disposal of Mankato Energy Center — create new event",
    "Correct evt-007 primary_loss_category from 'operational' to 'regulatory_compliance' — the filing explicitly describes a CPUC enforcement action",
    "Update evt-003 loss_details[0].estimated_amount from '$45M' to 'approximately $42 million' per filing language"
  ],
  "flagged_filings": ["fil-004"],
  "flagged_events": ["evt-003", "evt-007"],
  "override_score": null
}
```

### Output File

`Step_4_Review_Decision_Output.json`

---

## 9. Step 5 — Event Deduplication

### Purpose

The same real-world event often appears in multiple 8-K filings (initial disclosure, then updates). Step 5 identifies these duplicates and merges them into a single canonical event, preserving the richest detail from all sources.

### Role

**DeduplicationAgent (Agent 4)** — Merges duplicate events.

### Input

Validated `Step_1_Event_Extraction_Output.json` (either QA-passed or review-approved)

### Process

```
1. GROUP events by similarity:
   - Same company + similar event_date (within 30 days) + similar description
   - Use semantic similarity on descriptions, not just string matching
   - Two events about "Marshall Fire" from different filings = same event
   - Two events about "pipeline maintenance" and "pipeline explosion" = different events

2. FOR each group of similar events:
   a. Create a single DeduplicatedEvent
   b. Assign a Material Loss ID (ML-001, ML-002, ...)
   c. MERGE fields:
      - event_date: earliest date
      - description: richest/most detailed version, or combine
      - impact: most quantitative version
      - loss_details: union of all categories, prefer most detailed per category
      - confidence: highest confidence among group members
      - source_filing_urls: list of all source filing URLs
      - qualifier flags: OR logic (if any source event says "Yes", the merged event says "Yes")
   d. Record merge reasoning in merge_log

3. FOR standalone events (no duplicates):
   - Assign Material Loss ID
   - merged_from_event_ids = [self]
   - No merge needed

4. VERIFY:
   - No Material Loss ID assigned twice
   - All original event_ids accounted for
   - merged_from_event_ids covers every input event exactly once
```

### Merge Rules

- **Description:** Keep the most comprehensive version. If Filing A says "pipeline rupture near Mankato" and Filing B says "natural gas pipeline rupture at Mankato Energy Center resulting in service disruption to 12,000 customers," use Filing B's version.
- **Loss Details:** Union of categories. If Filing A mentions operational and environmental losses, and Filing B mentions operational and legal losses, the merged event has operational + environmental + legal. For the same category from multiple filings, keep the most detailed and quantitative version.
- **Amounts:** Keep the latest/most specific figure. Initial filings often say "expected to exceed $X million" while later filings give exact amounts.

### Output Schema

```json
{
  "workflow_id": "wf-uuid-001",
  "deduplication_date": "2026-02-13T04:25:00Z",
  "original_event_count": 12,
  "deduplicated_event_count": 9,
  "events": [
    {
      "material_loss_id": "ML-001",
      "merged_from_event_ids": ["evt-001", "evt-008"],
      "event_id": "evt-001",
      "filing_id": "fil-001",
      "company_name": "Xcel Energy Inc.",
      "ticker": "XEL",
      "event_date": "2021-12-30",
      "event_name": "Marshall Fire Wildfire Losses",
      "description": "Merged description with richest detail from both filings...",
      "is_loss_event": true,
      "primary_loss_category": "environmental",
      "loss_details": [ "...merged from both events..." ],
      "confidence": 0.95,
      "source_filing_urls": [
        "https://sec.gov/.../filing1",
        "https://sec.gov/.../filing2"
      ],
      "investor_owned_utility_industry": "Yes",
      "gas_transmission_gt": "Yes",
      "hazardous_liquid_hl": "No",
      "sp_500": "Yes"
    }
  ],
  "merge_log": [
    {
      "material_loss_id": "ML-001",
      "merged_event_ids": ["evt-001", "evt-008"],
      "merge_reasoning": "Both events describe the Marshall Fire wildfire. evt-001 from March 2023 filing has updated loss figures; evt-008 from January 2022 filing has initial disclosure. Merged with March 2023 data taking priority for amounts."
    }
  ],
  "final_qa_score": 96.2,
  "rework_iterations": 1,
  "warnings": []
}
```

### Output File

`Step_5_Deduplication_Output.json`

---

## 10. Step 6 — Frequency Scaler (Xcel Energy)

### Purpose

Assign a frequency estimate to each event based on how likely it is to recur for **Xcel Energy specifically**. This transforms a generic industry-wide event into a company-specific risk input.

### Role

**FrequencyScaler** — Deterministic computation (no LLM judgment needed).

### Input

`Step_5_Deduplication_Output.json`

### Fixed Parameters

```
Baseline_5yr_Probability = 0.2 (20%)
```

This represents the baseline probability that any given type of loss event occurs within a 5-year window across the entire market.

### Qualifier Evaluation: Strict Priority, Early-Stop

For each event, evaluate qualifiers **in this exact order** and apply the **first one that is TRUE**:

| Priority | Qualifier | Multiplier | Resulting Frequency |
|---|---|---|---|
| 1st | `investor_owned_utility_industry` | 0.03 | 0.2 × 0.03 = **0.006** |
| 2nd | `gas_transmission_gt` | 0.007 | 0.2 × 0.007 = **0.0014** |
| 3rd | `hazardous_liquid_hl` | 0.004 | 0.2 × 0.004 = **0.0008** |
| 4th | `sp_500` | 0.0004 | 0.2 × 0.0004 = **0.00008** |

### Early-Stop Rules (Critical)

- Apply **exactly ONE** multiplier — the first TRUE qualifier in priority order
- Do **NOT** apply multiple multipliers
- Do **NOT** average or sum frequencies
- **Deterministic:** Do not reorder events; no randomness
- If NO qualifier is TRUE, event gets no frequency assignment (edge case — should be flagged)

### Why Early-Stop?

The qualifiers are nested: an investor-owned utility is a broader category than gas transmission. If a company is both an IOU and operates gas transmission pipelines, the IOU multiplier already captures the risk profile at the appropriate level. Stacking multipliers would double-count.

### Example

For an event where `investor_owned_utility_industry = "Yes"` and `sp_500 = "Yes"`:
- Check #1: `investor_owned_utility_industry` = Yes → **STOP**
- Apply multiplier 0.03
- `excel_frequency_xcel_energy = 0.2 × 0.03 = 0.006`
- `qualifier_used_for_excel_frequency = "investor_owned_utility_industry"`
- Do NOT also apply the sp_500 multiplier

### Output Schema

Each event object from Step 5, preserved as-is, with three fields appended:

```json
{
  "...all Step 5 fields...",
  "qualifier_used_for_excel_frequency": "investor_owned_utility_industry",
  "excel_frequency_xcel_energy": 0.006,
  "excel_frequency_note": "Baseline 0.2 × multiplier 0.03 (investor_owned_utility_industry). Early-stop: sp_500 also qualifies but not applied."
}
```

### Output Files

**A)** `Step_6_Frequency_Scaler_Output.json` — Full event array with frequency fields

**B)** `Step_6_Frequency_Scaler_Report.docx`:
- Title: "Step 6 Frequency Scaler Output (Xcel Energy)"
- Subtitle: "Baseline_5yr_Probability = 0.2; Single-qualifier enforcement"
- Table columns: company_name | event_name | event_date | qualifier_used_for_excel_frequency | excel_frequency_xcel_energy | excel_frequency_note
- Summary: count of events per qualifier, distribution

---

## 11. Step 7 — Loss Evidence Research (Per-Event Online Scan Loop)

### Purpose

This is where the pipeline goes beyond what's in the 8-K filing. For each event, scan online sources to discover **additional loss records** — dollar amounts, impact descriptions, regulatory actions, media coverage, and other evidence that wasn't in the original filing but describes losses from the same event.

### Role

**Loss Evidence Research Agent** — Online research + structured extraction.

### Input

`Step_6_Frequency_Scaler_Output.json`

### Pre-Processing: Reporting Filter

Before researching, derive the `utility_industry` flag and apply the reporting filter:

```python
# Derive utility_industry
utility_industry = "Yes" if any([
    event.investor_owned_utility_industry == "Yes",
    event.gas_transmission_gt == "Yes",
    event.hazardous_liquid_hl == "Yes"
]) else "No"

# Reporting filter
include_event = (utility_industry == "Yes") or (event.sp_500 == "Yes")
# If both are "No", exclude from research (but preserve in output with null loss_records)
```

### Core Mechanism: Sequential Per-Event Loop

```
FOR i, event in enumerate(included_events):    # n=1, one at a time
  
  1. CONSTRUCT search context:
     - Company name + ticker
     - Event name + description (from Step 1)
     - Event date
     - Known loss details (from 8-K extraction in Step 1)
     - Loss categories to investigate
  
  2. CONVERT original loss_details to loss_records:
     - Each loss_detail from Step 1 becomes a LossRecord with source_type="8k_filing"
     - Preserve original descriptions, amounts, categories
     - These are the baseline — online research adds to them
  
  3. SEARCH online sources:
     - SEC EDGAR (other filings: 10-K, 10-Q, proxy statements mentioning this event)
     - Company press releases and investor relations pages
     - Regulatory body websites (OSHA, EPA, PHMSA, NTSB, state PUCs)
     - Major news outlets (Reuters, Bloomberg, AP, WSJ)
     - Court records and legal databases (if accessible)
  
  4. FOR EACH of 5 assessment categories (Financial, Trust, Environmental, Operational, Safety):
     
     a. Scan all found sources for loss information in THIS category
     
     b. For EACH distinct loss mention found:
        - Create a NEW LossRecord with source_type="online_research"
        - Extract: description, reported_value, magnitude
        - Include: verbatim_quote (1-2 sentences from source)
        - Record: source_url, source_title, publisher, discovery_date
     
     c. Assign magnitude using the category criteria (see Section 17)
     
     d. If NO credible sources mention any loss in this category:
        - Create one record with magnitude="Not applicable"
        - reported_value = "0"
        - Note the evidence limitation in description
  
  5. COMPILE all loss_records for this event (8-K originals + online discoveries)
  
  6. CREATE loss_assessment_summary (magnitude + record_count per category)
  
  NEXT event
```

### Why a Sequential Loop?

Each event requires focused research — searching for "Xcel Energy Marshall Fire losses" is different from searching for "Xcel Energy Mankato pipeline incident." Running them sequentially ensures:
- Search queries are specific to each event (better results)
- No cross-contamination between events
- Rate limiting on search APIs is respected
- Each event gets full attention before moving on

### Evidence & Source Rules

**Source credibility hierarchy:**
1. SEC filings (10-K, 10-Q, 8-K amendments)
2. Company press releases / investor relations
3. Regulatory body statements (EPA, OSHA, PHMSA, NTSB, state PUCs)
4. Major news wire services (Reuters, AP, Bloomberg)
5. Major newspapers (WSJ, NYT, local papers of record)
6. Industry publications
7. Other (blogs, forums — use with extreme caution)

**Quoting rules:**
- Every loss record with source_type="online_research" MUST have a verbatim_quote
- Quote should be 1-2 sentences that directly justify the magnitude assignment
- Quote must come from the cited source (no paraphrasing as "quotes")

**Financial value formatting:**
- Plain units: `$100 million`, `$50-$60 million`, `EUR 20 million`
- Do NOT use bracket notation: not `$100M` or `$100mm`
- Cryptocurrency: keep as reported (e.g., "150 BTC") — Step 8 will convert
- Non-USD fiat: keep as reported — will not be inflation-adjusted

### Output Schema

```json
{
  "workflow_id": "wf-uuid-001",
  "events": [
    {
      "...all Step 6 fields...",
      "utility_industry": "Yes",
      "loss_records": [
        {
          "record_id": "lr-001",
          "event_id": "evt-001",
          "material_loss_id": "ML-001",
          "category": "Financial",
          "source_type": "8k_filing",
          "description": "Original 8-K: pre-tax charges of $894.4 million for wildfire-related liabilities",
          "reported_value": "$894.4 million",
          "magnitude": "Catastrophic",
          "verbatim_quote": null,
          "source_url": "https://sec.gov/...",
          "source_title": "Xcel Energy 8-K Filing",
          "publisher": "SEC EDGAR",
          "discovery_date": null
        },
        {
          "record_id": "lr-002",
          "event_id": "evt-001",
          "material_loss_id": "ML-001",
          "category": "Financial",
          "source_type": "online_research",
          "description": "10-K annual report disclosed cumulative charges of $1.2 billion including settlements, insurance shortfall, and remediation reserves",
          "reported_value": "$1.2 billion",
          "magnitude": "Catastrophic",
          "verbatim_quote": "As of December 31, 2023, the Company has recorded cumulative pre-tax charges of approximately $1.2 billion related to the Marshall Fire.",
          "source_url": "https://sec.gov/.../10-K-2023",
          "source_title": "Xcel Energy 2023 Annual Report (10-K)",
          "publisher": "SEC EDGAR",
          "discovery_date": "2026-02-13"
        },
        {
          "record_id": "lr-003",
          "event_id": "evt-001",
          "material_loss_id": "ML-001",
          "category": "Trust",
          "source_type": "online_research",
          "description": "Sustained national media coverage and public backlash. Stock declined approximately 8% in the week following the fire. Colorado lawmakers introduced legislation targeting utility accountability.",
          "reported_value": "0",
          "magnitude": "Severe",
          "verbatim_quote": "Xcel Energy shares fell 8.2% as investors weighed the utility's exposure to wildfire liabilities and growing political pressure in Colorado.",
          "source_url": "https://www.reuters.com/...",
          "source_title": "Xcel Energy shares drop on wildfire liability concerns",
          "publisher": "Reuters",
          "discovery_date": "2026-02-13"
        },
        {
          "record_id": "lr-004",
          "event_id": "evt-001",
          "material_loss_id": "ML-001",
          "category": "Environmental",
          "source_type": "online_research",
          "description": "Fire destroyed approximately 1,000 homes and 6,000 acres. Boulder County Open Space reported damage to sensitive grassland and riparian habitats requiring multi-year restoration.",
          "reported_value": "$45 million",
          "magnitude": "Catastrophic",
          "verbatim_quote": "The Marshall Fire burned over 6,000 acres and destroyed 1,084 structures, making it the most destructive wildfire in Colorado history.",
          "source_url": "https://www.bouldercounty.gov/...",
          "source_title": "Marshall Fire Recovery Update",
          "publisher": "Boulder County",
          "discovery_date": "2026-02-13"
        }
      ],
      "loss_assessment_summary": {
        "Financial": { "magnitude": "Catastrophic", "record_count": 2 },
        "Trust": { "magnitude": "Severe", "record_count": 1 },
        "Environmental": { "magnitude": "Catastrophic", "record_count": 1 },
        "Operational": { "magnitude": "Moderate", "record_count": 1 },
        "Safety": { "magnitude": "Significant", "record_count": 1 }
      }
    }
  ],
  "excluded_event_count": 2
}
```

### Output Files

**A)** `Step_7_Loss_Evidence_Research_Output.json` — Full events with all loss records

**B)** `Step_7_Loss_Evidence_Research_Report.docx`:
- Table of contents listing all researched events
- Per-event sections with category determinations
- Source quality notes
- QA checklist and assumptions

---

## 12. Step 7.5 — Loss Record Deduplication & Merge

### Purpose

After Step 7, each event may have **multiple loss records per category** — some from the original 8-K extraction and some discovered online. Many describe the **same underlying loss** from different sources, with varying levels of detail, accuracy, and quantification.

Step 7.5 deduplicates and merges these into **one authoritative loss record per category per event**.

### Role

**Loss Record Deduplication Agent** — Intelligent merge.

### Input

`Step_7_Loss_Evidence_Research_Output.json`

### Why This Step Is Necessary

Consider the Financial category for the Marshall Fire:
- **lr-001** (8-K filing): "$894.4 million" — initial disclosure
- **lr-002** (10-K annual report): "$1.2 billion" — cumulative figure a year later
- **lr-007** (news article): "nearly $900 million" — rounding of the 8-K figure

These aren't three different losses. They're three descriptions of the same loss at different points in time with different levels of completeness. The merged record should use the **most current, most complete, most quantitative** version while preserving source attribution.

### Process

```
FOR each event:
  FOR each assessment category (Financial, Trust, Environmental, Operational, Safety):
    
    1. GATHER all loss_records for this event + category
    
    2. IF 0 records:
       → Skip (no loss in this category)
    
    3. IF 1 record:
       → Keep as-is, convert to MergedLossRecord format
       → merge_reasoning = "Single source, no dedup needed"
    
    4. IF 2+ records:
       → ANALYZE records for overlap vs. distinct losses
       
       a. IDENTIFY clusters of records describing the same underlying loss:
          - Same dollar amount (with rounding tolerance)
          - Same incident/aspect described from different angles
          - One is clearly an update/correction of another
       
       b. FOR each cluster, SELECT the best version using merge priority rules
       
       c. COMBINE descriptions from multiple sources where they add unique detail:
          - Source A has the dollar amount → keep that
          - Source B has the operational context → add that
          - Source C has the regulatory detail → add that
          - Result: one comprehensive description citing all three
       
       d. PRESERVE the most reliable reported_value:
          - Latest figure trumps earlier figure (adjustments, corrections)
          - More specific trumps less specific ("$894.4 million" > "nearly $900 million")
          - Primary source trumps secondary (SEC filing > news article)
       
       e. ASSIGN final magnitude based on merged evidence
       
       f. RECORD all source references in merged_sources
       
       g. DOCUMENT merge_reasoning explaining decisions made
    
    5. OUTPUT one MergedLossRecord for this category
  
  NEXT category
  
  COMPUTE dedup_stats:
    - original_record_count (before merge)
    - merged_record_count (after merge — should be ≤ 5, one per category)
    - records_eliminated
  
NEXT event
```

### Merge Priority Rules (in order)

| Priority | Rule | Example |
|---|---|---|
| 1 | **Quantitative > Qualitative** | "$894.4M in charges" beats "significant financial impact" |
| 2 | **Specific > Vague** | "12 acres of wetland contaminated" beats "environmental damage reported" |
| 3 | **Primary source > Secondary** | SEC filing or company release > news article > blog |
| 4 | **Later reporting > Initial** | 10-K cumulative figure > initial 8-K estimate |
| 5 | **More context > Less context** | Description explaining what the charge covers > bare dollar figure |
| 6 | **Combine when complementary** | If no single source has everything, merge the best parts of each |

### Handling Conflicts

When two sources give different amounts for the same loss:
- If one is clearly an update (later filing), use the update
- If both are from the same time period, prefer the primary source (SEC filing > news)
- If genuinely contradictory with no clear winner, use the more conservative (lower) figure and note the discrepancy in merge_reasoning

When two sources categorize differently:
- Defer to the original 8-K categorization unless online evidence clearly contradicts it
- Note the disagreement in merge_reasoning

### Output Schema

```json
{
  "workflow_id": "wf-uuid-001",
  "events": [
    {
      "...all Step 7 fields (loss_records replaced by merged_loss_records)...",
      "merged_loss_records": [
        {
          "record_id": "mlr-001",
          "event_id": "evt-001",
          "material_loss_id": "ML-001",
          "category": "Financial",
          "description": "Cumulative pre-tax charges of approximately $1.2 billion as of December 2023, including wildfire-related liabilities, settlements with affected homeowners, insurance recovery shortfall, and remediation reserves. Initial 8-K disclosure (March 2023) reported $894.4 million; subsequent 10-K filing updated to $1.2 billion reflecting additional settlements and reserve adjustments.",
          "reported_value": "$1.2 billion",
          "magnitude": "Catastrophic",
          "source_count": 3,
          "merged_from_record_ids": ["lr-001", "lr-002", "lr-007"],
          "merged_sources": [
            {
              "source_url": "https://sec.gov/.../8-K",
              "source_title": "Xcel Energy 8-K Filing",
              "publisher": "SEC EDGAR",
              "source_type": "8k_filing"
            },
            {
              "source_url": "https://sec.gov/.../10-K-2023",
              "source_title": "Xcel Energy 2023 Annual Report",
              "publisher": "SEC EDGAR",
              "source_type": "online_research"
            },
            {
              "source_url": "https://reuters.com/...",
              "source_title": "Xcel Energy wildfire charges",
              "publisher": "Reuters",
              "source_type": "online_research"
            }
          ],
          "merge_reasoning": "Three sources describe the same financial loss. Used 10-K figure ($1.2B) as most current and comprehensive. 8-K figure ($894.4M) was initial estimate. Reuters article ('nearly $900M') was rounding of 8-K figure, no additional information. Combined description from 8-K (initial disclosure context) and 10-K (breakdown of charge components)."
        },
        {
          "record_id": "mlr-002",
          "event_id": "evt-001",
          "material_loss_id": "ML-001",
          "category": "Trust",
          "description": "Sustained national media coverage...",
          "reported_value": "0",
          "magnitude": "Severe",
          "source_count": 1,
          "merged_from_record_ids": ["lr-003"],
          "merged_sources": [ "..." ],
          "merge_reasoning": "Single source. No dedup needed."
        }
      ],
      "loss_assessment_summary": {
        "Financial": { "magnitude": "Catastrophic", "reported_value": "$1.2 billion" },
        "Trust": { "magnitude": "Severe", "reported_value": "0" },
        "Environmental": { "magnitude": "Catastrophic", "reported_value": "$45 million" },
        "Operational": { "magnitude": "Moderate", "reported_value": "0" },
        "Safety": { "magnitude": "Significant", "reported_value": "0" }
      },
      "dedup_stats": {
        "original_record_count": 7,
        "merged_record_count": 5,
        "records_eliminated": 2
      }
    }
  ]
}
```

### Output Files

**A)** `Step_7_5_Loss_Record_Dedup_Output.json` — Events with merged loss records

**B)** `Step_7_5_Loss_Record_Dedup_Report.docx`:
- Per-event merge decisions and reasoning
- Before/after record counts
- Conflict resolutions documented
- Quality notes and data gaps

---

## 13. Step 8 — Financial Loss Inflation Adjustment

### Purpose

Normalize all financial loss values to a common year (2025 USD) so losses from different years are directly comparable. A $100M loss in 2015 is not the same as $100M in 2023.

### Role

**Financial Loss Normalization Agent** — CPI-based computation.

### Input

`Step_7_5_Loss_Record_Dedup_Output.json`

### Fixed Parameter

`report_year = 2025` (unless user explicitly overrides)

### Base Year Determination (Priority Order)

For each event's Financial merged_loss_record:

```
1. IF Financial.description or merged sources mention a specific fiscal year
   (e.g., "fiscal 2023 charges"), use that year → base_year = 2023

2. ELSE IF event_date has a valid year, use that → base_year = YYYY from event_date

3. ELSE base_year = report_year (no adjustment needed)
```

### Inflation Index

- **Series:** CPI-U, U.S. city average, all items, not seasonally adjusted
- **BLS Series ID:** CUUR0000SA0 / CPIAUCNS
- **Prefer:** Annual average CPI for each year
- **If annual average unavailable** (e.g., current year): compute mean of available monthly values and document the limitation

### Computation

```python
multiplier = CPI_annual_avg(report_year) / CPI_annual_avg(base_year)
adjusted_value = nominal_value * multiplier
```

**Formatting:**
- Single value: `$1,273.6 million (2025 USD)`
- Range: `$50-$60 million (2025 USD)` (adjust both endpoints)
- If reported_value is null/unparsable: `reported_value_inflation_adjusted = null`, explain why

### Special Cases

**Cryptocurrency:**
1. Convert to nominal USD using historical price on event_date (or most specific available date)
2. Then apply CPI-U inflation adjustment from base_year to report_year
3. Record metadata: `crypto_original_amount`, `crypto_symbol`, `crypto_usd_price_used`, `crypto_price_date_used`, `crypto_price_source_url`

**Non-USD Fiat (EUR, JPY, etc.):**
- Do NOT convert to USD
- Set `reported_value_inflation_adjusted = null`
- Explanation: "Only USD (and crypto-converted-to-USD) values are adjusted in this workflow"

### Output Schema

Appends to the Financial merged_loss_record:

```json
{
  "reported_value_inflation_adjusted": "$1,273.6 million (2025 USD)",
  "inflation_adjustment_report_year": 2025,
  "inflation_adjustment_base_year": 2023,
  "inflation_adjustment_multiplier": 1.0613,
  "inflation_index_series": "CPI-U all items, U.S. city average (CUUR0000SA0 / CPIAUCNS)"
}
```

### Output Files

**A)** `Step_8_Financial_Loss_Inflation_Adjustment_Output.json`

**B)** `Step_8_Financial_Loss_Inflation_Adjustment_Report.docx`:
- Parsing outcomes per event
- CPI source values used
- Multipliers applied
- Null/limitation cases documented

---

## 14. Step 9 — Loss Financial Equivalent Conversion

### Purpose

Convert non-financial loss categories (Trust, Environmental, Operational, Safety) into **financial-equivalent dollar values** using a standardized magnitude-to-bracket mapping. This enables apples-to-apples comparison and aggregation with actual financial losses.

### Role

**Loss Financial Equivalent Converter** — Deterministic mapping (no LLM judgment).

### Input

`Step_8_Financial_Loss_Inflation_Adjustment_Output.json`

### Critical Rule

**DO NOT convert the Financial category.** It already has a reported dollar amount (inflation-adjusted in Step 8). Converting it to brackets would lose precision.

### Step 1: Magnitude → Score

| Magnitude | Score |
|---|---|
| Minor | 1 |
| Moderate | 2 |
| Significant | 3 |
| Severe | 4 |
| Catastrophic | 5 |
| Not applicable | null (no conversion — skip) |

### Step 2: Score → Financial Bracket (USD millions)

| Score | Lower ($M) | Upper ($M) | Midpoint ($M) |
|---|---|---|---|
| 1 | 0 | 10 | 5.0 |
| 2 | 11 | 50 | 30.5 |
| 3 | 51 | 120 | 85.5 |
| 4 | 121 | 400 | 260.5 |
| 5 | 401 | 1,000* | 700.5 |

*`catastrophic_cap_musd = 1000` — the upper bound for score 5 is an assumption. Real catastrophic losses can exceed $1B, but this cap provides a consistent computation framework.

### Step 3: Midpoint → USD

```python
financial_equivalent_musd = midpoint  # from table above
financial_equivalent_usd = round(financial_equivalent_musd * 1_000_000)
```

### Step 4: Event-Level Aggregation

```python
scores = [cat.score for cat in [Trust, Environmental, Operational, Safety] if cat.score is not None]
overall_score = max(scores) if scores else None
overall_financial_equivalent_musd = max(cat.financial_equivalent_musd for cat in categories if not None)
overall_financial_equivalent_usd = round(overall_financial_equivalent_musd * 1_000_000)
```

### Example

For an event with: Trust=Severe, Environmental=Catastrophic, Operational=Moderate, Safety=Significant

| Category | Magnitude | Score | Bracket ($M) | Midpoint ($M) | USD |
|---|---|---|---|---|---|
| Trust | Severe | 4 | 121-400 | 260.5 | 260,500,000 |
| Environmental | Catastrophic | 5 | 401-1000 | 700.5 | 700,500,000 |
| Operational | Moderate | 2 | 11-50 | 30.5 | 30,500,000 |
| Safety | Significant | 3 | 51-120 | 85.5 | 85,500,000 |
| **Overall** | | **5** | | **700.5** | **700,500,000** |

### Output Schema

```json
{
  "financial_equivalent_conversion": {
    "method": "magnitude_to_score_bracket_midpoint",
    "catastrophic_cap_musd_assumption": 1000,
    "overall_score": 5,
    "overall_financial_equivalent_musd": 700.5,
    "overall_financial_equivalent_usd": 700500000,
    "per_category": {
      "Trust": {
        "score": 4,
        "bracket_musd": "121-400",
        "financial_equivalent_musd": 260.5,
        "financial_equivalent_usd": 260500000
      },
      "Environmental": {
        "score": 5,
        "bracket_musd": "401-1000",
        "financial_equivalent_musd": 700.5,
        "financial_equivalent_usd": 700500000
      },
      "Operational": {
        "score": 2,
        "bracket_musd": "11-50",
        "financial_equivalent_musd": 30.5,
        "financial_equivalent_usd": 30500000
      },
      "Safety": {
        "score": 3,
        "bracket_musd": "51-120",
        "financial_equivalent_musd": 85.5,
        "financial_equivalent_usd": 85500000
      }
    }
  }
}
```

### Output Files

**A)** `Step_9_Loss_Financial_Equivalent_Conversion_Output.json`

**B)** `Step_9_Loss_Financial_Equivalent_Conversion_Report.docx`:
- Per-event conversion tables
- Distribution of overall_score across all events
- Methodology notes

---

## 15. Step 10 — Loss Aggregation

### Purpose

Compute a single **total_loss_usd** per event by summing all loss components: the inflation-adjusted financial loss plus the financial equivalents for Trust, Environmental, Operational, and Safety.

### Role

**Loss Aggregation Agent** — Deterministic computation.

### Input

`Step_9_Loss_Financial_Equivalent_Conversion_Output.json`

### Formula

```
total_loss_usd = financial_inflation_adjusted
               + trust_equiv_usd
               + environmental_equiv_usd
               + operational_equiv_usd
               + safety_equiv_usd
```

### Financial Value Parsing

- Use ONLY `reported_value_inflation_adjusted` from the Financial merged_loss_record
- Parse format: `$1,273.6 million (2025 USD)` → 1,273,600,000
- If range (e.g., `$50-$60 million (2025 USD)`): compute midpoint → 55,000,000
- If null/missing/unparsable: treat as 0, carry original string into output

### Non-Financial Defaults

- If any `per_category.<Category>.financial_equivalent_usd` is null/missing: treat as 0
- Categories with magnitude="Not applicable" will already have null equivalents from Step 9

### Example

| Component | Value |
|---|---|
| Financial (inflation-adjusted) | $1,273,600,000 |
| Trust equivalent | $260,500,000 |
| Environmental equivalent | $700,500,000 |
| Operational equivalent | $30,500,000 |
| Safety equivalent | $85,500,000 |
| **Total Loss** | **$2,350,600,000** |

### Output Schema

Appends per event:

```json
{
  "aggregation": {
    "reported_value_inflation_adjusted": "$1,273.6 million (2025 USD)",
    "trust_equiv_usd": 260500000,
    "environmental_equiv_usd": 700500000,
    "operational_equiv_usd": 30500000,
    "safety_equiv_usd": 85500000,
    "total_loss_usd": 2350600000
  }
}
```

### Output Files

**A)** `Step_10_Loss_Aggregation_Output.json` — Full event array with aggregation

**B)** `Step_10_Loss_Aggregation_Report.docx`:
- Title: "Step 10 Loss Aggregation Results"
- Subtitle: "total_loss_usd = financial (inflation-adjusted) + Trust + Environmental + Operational + Safety"
- Table: company_name | event_name | event_date | reported_value_inflation_adjusted | trust_equiv_usd | environmental_equiv_usd | operational_equiv_usd | safety_equiv_usd | total_loss_usd
- Sorted by total_loss_usd descending

**C)** `Step_10_Loss_Aggregation_Report.xlsx`:
- Single worksheet with the 9-column summary
- Row order matches JSON
- Formatted as a table with headers

---

## 16. Loss Category Taxonomy (10 Categories)

Used in Steps 1-5 for event classification.

### 1. Operational Loss
**Triggers:** Outages, equipment failure, plant trips, pipeline rupture, service disruption, supply chain failures  
**Typical Losses:** Restoration costs, lost revenue, extra O&M, emergency procurement  
**8-K Signals:** Mentions of "unplanned outage," "service interruption," "force majeure," "equipment malfunction"

### 2. Safety Loss
**Triggers:** Employee/public injury or fatality, major safety incident, OSHA/PHMSA/NTSB involvement  
**Typical Losses:** Medical costs, claims, shutdown orders, remediation, mandated upgrades  
**8-K Signals:** Mentions of "injury," "fatality," "safety incident," "OSHA citation," "NTSB investigation"

### 3. Environmental Loss
**Triggers:** Spill/release, contamination, wildfire damage impacts, cleanup/remediation, natural resource damages  
**Typical Losses:** Cleanup costs, penalties, restoration, long-tail liabilities  
**8-K Signals:** Mentions of "spill," "release," "contamination," "EPA," "remediation," "natural resource"

### 4. Legal / Litigation & Settlement Loss
**Triggers:** Lawsuits, class actions, settlements/judgments, consent decrees  
**Typical Losses:** Settlement amounts, legal fees, punitive damages risk  
**8-K Signals:** Mentions of "lawsuit," "class action," "settlement," "judgment," "consent decree"

### 5. Regulatory & Compliance Loss
**Triggers:** Fines, enforcement actions, rate case disallowances, compliance failures, permits revoked/conditions tightened  
**Typical Losses:** Penalties, disallowed cost recovery, mandated spend  
**8-K Signals:** Mentions of "fine," "penalty," "enforcement," "compliance," "disallowance," "PUC order"

### 6. Financial / Market Loss
**Triggers:** Impairments, write-downs, credit losses, hedging/commodity losses, FX, interest-rate impacts  
**Typical Losses:** Charges (impairment), adverse valuation  
**8-K Signals:** Mentions of "impairment," "write-down," "goodwill," "mark-to-market," "hedge loss"

### 7. Credit / Counterparty Loss
**Triggers:** Borrower default, counterparty failure, collateral shortfall, contract non-performance  
**Typical Losses:** Charge-offs, reserve builds, replacement cost  
**8-K Signals:** Mentions of "default," "counterparty," "credit loss," "reserve," "charge-off"

### 8. Cyber / Technology Loss
**Triggers:** Cyber incidents, ransomware, data breach, system compromise  
**Typical Losses:** Response costs, downtime, notification, regulatory fines, customer remediation  
**8-K Signals:** Mentions of "cybersecurity incident," "data breach," "ransomware," "unauthorized access" (now required under SEC cyber disclosure rules)

### 9. Strategic / Business Model Loss
**Triggers:** Major project cancellation, failed expansion, major customer loss, competitive disruption  
**Typical Losses:** Sunk costs, restructuring, missed growth, termination fees  
**8-K Signals:** Mentions of "project cancellation," "restructuring," "strategic review," "exit," "wind-down"

### 10. Reputation / Trust Loss
**Triggers:** Public backlash, brand damage, loss of customer confidence, political blowback (especially utilities after major incidents)  
**Typical Losses:** Customer attrition, regulatory scrutiny, political/media pressure  
**8-K Signals:** Often not explicitly stated in 8-K — inferred from context, media coverage, and subsequent filings

---

## 17. Magnitude Scale Reference (5 Levels)

Used in Steps 7-10 for loss quantification.

### Trust (Reputation / Media / Market Signals)

| Magnitude | Description | Optional: Share Price Impact |
|---|---|---|
| Minor | Unlikely noticed by public; no news item | <1% |
| Moderate | Noticeable but unlikely to cause significant harm; local one-time coverage | 1-5% |
| Significant | Tarnished brand/public embarrassment; unsustained news coverage | 6-10% |
| Severe | Short-term damage to credibility; widespread sustained media attention | 11-25% |
| Catastrophic | Long-term damage to credibility; sustained high visibility and national news attention | >25% |

### Environmental

| Magnitude | Description |
|---|---|
| Minor | Minimal/no impact |
| Moderate | Localized harm, immediate area |
| Significant | Significant harm onsite or moderate harm over larger area |
| Severe | Widespread harm attracting regulatory attention |
| Catastrophic | Major environmental disaster with long-term consequences |

### Operational (including IT/Cyber Disruption)

| Magnitude | Description |
|---|---|
| Minor | Routine issues, managed with standard procedures; minor operational changes |
| Moderate | Modest IT disruptions; moderate operational disruptions |
| Significant | Significant IT failures; significant operational disruptions |
| Severe | Wide-scale IT breakdowns; severe operational disruptions |
| Catastrophic | Major cybersecurity attack; operationally disabled |

### Safety (Reliability & Safety)

| Magnitude | Description |
|---|---|
| Minor | Possible minor to moderate injuries onsite; basic controls/monitoring |
| Moderate | Severe injuries possible but no fatalities anticipated; localized damage, enhanced controls |
| Significant | Possible fatality or life-altering injury; serious safety assessment required |
| Severe | Possible multiple fatalities (2-5); work stoppage, comprehensive safety action plan |
| Catastrophic | Numerous fatalities (>5); immediate and extensive safety action plan |

### Financial

Financial category uses **reported dollar values**, not the magnitude scale. Magnitude is assigned for loss_records but the actual dollar figure is what flows into Steps 8-10.

---

## 18. Safety Rails & Error Handling

### Extraction Loop (Steps 1-4)

| Rule | Implementation | Rationale |
|---|---|---|
| Quality Gate | Score ≥ 95% to auto-pass | High threshold because errors compound downstream |
| Agent 3 Authority | Can override threshold with justification | Not all sub-95% scores mean "bad" — some gaps are unfixable |
| Rollback Protection | If rework score < previous → revert to previous registry | Prevents rework from making things worse |
| Bounded Retries | Max 5 rework iterations | Prevents infinite loops on inherently ambiguous filings |
| Fallback | After 5 tries → best-effort mode (prefer ≥ 90%) | Graceful degradation beats hard failure |
| Rework History | Only current + previous registry kept | Memory-efficient; we only need one-step rollback |

### Frequency Scaling (Step 6)

| Rule | Implementation |
|---|---|
| Single qualifier | Early-stop on first TRUE qualifier |
| No stacking | Never multiply more than one qualifier |
| Deterministic | No randomness, no reordering |
| Unqualified events | If no qualifier is TRUE, flag as anomaly |

### Evidence Research (Step 7)

| Rule | Implementation |
|---|---|
| Source credibility | Prefer primary sources (SEC, regulator) over secondary (news) |
| No hallucination | Every claim must have a cited source with URL |
| Missing evidence | Set magnitude = "Not applicable" rather than guessing |
| Sequential processing | One event at a time to prevent cross-contamination |

### Loss Record Merge (Step 7.5)

| Rule | Implementation |
|---|---|
| One record per category | Merge must produce exactly 0 or 1 record per category per event |
| Preserve sources | All merged_sources retained for audit trail |
| Document conflicts | merge_reasoning must explain any disagreements between sources |
| Conservative on conflicts | When sources genuinely disagree, use the more conservative (lower) figure |

### Financial Adjustments (Steps 8-10)

| Rule | Implementation |
|---|---|
| Null safety | null/unparsable values → 0 for summation, original preserved |
| Currency restriction | Only USD and crypto-to-USD are inflation-adjusted |
| Index transparency | CPI series ID and values documented in report |
| Range handling | Ranges use midpoint for computation |

---

## 19. JSON Record Chain

### Complete File Sequence

```
Step_0_Loss_Control_Event_Record.json        ← Filing-level audit anchor
  │
  ▼
Step_1_Event_Extraction_Output.json          ← Events with loss categorization
  │
  ▼
Step_2_QA_Evaluation_Output.json             ← Quality score + accuracy issues
  │
  ├──→ [Score ≥ 95%] ──→ Step 5
  │
  ▼
Step_4_Review_Decision_Output.json           ← Agent 3 routing decision (if needed)
  │
  ▼
Step_5_Deduplication_Output.json             ← Merged events + Material Loss IDs
  │
  ▼
Step_6_Frequency_Scaler_Output.json          ← + frequency qualifier + frequency value
  │                                          ← + Step_6_Frequency_Scaler_Report.docx
  ▼
Step_7_Loss_Evidence_Research_Output.json     ← + raw loss_records (8-K + online)
  │                                          ← + Step_7_Loss_Evidence_Research_Report.docx
  ▼
Step_7_5_Loss_Record_Dedup_Output.json       ← + merged_loss_records (1 per category)
  │                                          ← + Step_7_5_Loss_Record_Dedup_Report.docx
  ▼
Step_8_Financial_Loss_Inflation_Adj_Output.json  ← + inflation-adjusted values
  │                                              ← + Step_8_...Report.docx
  ▼
Step_9_Loss_Financial_Equiv_Conv_Output.json     ← + financial equivalents
  │                                              ← + Step_9_...Report.docx
  ▼
Step_10_Loss_Aggregation_Output.json             ← + total_loss_usd per event
                                                 ← + Step_10_...Report.docx
                                                 ← + Step_10_...Report.xlsx
```

### Append-Only Principle

Each JSON file contains **all fields from all previous steps** plus new fields added by the current step. No data is removed or overwritten. This means:

- `Step_10_Loss_Aggregation_Output.json` contains EVERYTHING — you can trace any final value back to its origin
- Any intermediate file is a valid snapshot of the pipeline state at that point
- Debugging is straightforward: compare any two adjacent files to see exactly what changed

---

## 20. Design Rationale

### Why Multi-Agent Instead of One Big Prompt?

1. **Separation of concerns:** Each agent has one job and can be optimized for it
2. **Quality loops:** QA → Review → Rework cycle is impossible in a single-pass system
3. **Bounded complexity:** No single agent needs to understand the entire pipeline
4. **Debuggability:** When something goes wrong, you know which agent produced the error
5. **Scalability:** Agents can run with different models, thinking levels, or timeouts

### Why Two Deduplication Steps (5 and 7.5)?

**Step 5 deduplicates EVENTS** — the same real-world incident reported in multiple 8-K filings.  
**Step 7.5 deduplicates LOSS RECORDS** — multiple descriptions of the same loss from different sources.

These are fundamentally different operations:
- Event dedup compares filings and merges entire event objects
- Loss record dedup compares within a single event's loss records and merges per-category

They also happen at different pipeline stages:
- Event dedup must happen before frequency scaling (you don't want to scale a duplicate event twice)
- Loss record dedup must happen after evidence research (you need all the records before you can merge them)

### Why Frequency Before Evidence Research?

The frequency scaler (Step 6) only needs qualifier flags, which are available from Step 5. Evidence research (Step 7) is expensive (online searches per event). By running frequency first:
- The reporting filter in Step 7 can skip events that don't qualify
- Frequency values are already attached when the evidence report is written

### Why Separate Inflation Adjustment and Financial Equivalents?

**Inflation adjustment (Step 8)** is about temporal normalization — making dollar values from different years comparable.  
**Financial equivalents (Step 9)** are about dimensional normalization — converting non-financial impacts into dollar estimates.

Combining them would:
- Conflate two different methodologies
- Make the audit trail harder to follow
- Prevent running one without the other

### Why a Catastrophic Cap of $1B?

The bracket system needs a finite upper bound for Score 5 to compute a midpoint. $1B is a reasonable cap because:
- It's high enough to capture most catastrophic events
- It's low enough that the midpoint ($700.5M) is conservative for truly massive events
- It's explicitly labeled as an assumption in the output so users can adjust

For events where actual financial losses exceed $1B (like the Marshall Fire example at $1.2B), the Financial category captures the real figure through reported_value_inflation_adjusted — the bracket system only applies to non-financial categories.

### Why Early-Stop on Frequency Qualifiers?

The qualifiers form a specificity hierarchy:
- `investor_owned_utility_industry` is the broadest utility-specific qualifier
- `gas_transmission_gt` and `hazardous_liquid_hl` are narrower pipeline-specific qualifiers
- `sp_500` is the broadest market qualifier

If a company is an IOU that also operates gas transmission, applying both multipliers would undercount the frequency (the product of two small multipliers is even smaller). The IOU multiplier already accounts for the risk profile at the appropriate granularity.

---

*End of Workflow Reference Documentation*
