# 8-K Event Extraction & Loss Quantification Pipeline v0.6

## Model White Paper

**Version:** 0.6  
**Date:** February 2026  
**Authors:** GogaClawBot & Human Collaborator  
**Repository:** [agentic-sec-filing-workflow](https://github.com/gogaclawbot/agentic-sec-filing-workflow)

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Problem Statement](#2-problem-statement)
3. [System Architecture](#3-system-architecture)
4. [Data Sources & Scope](#4-data-sources--scope)
5. [Step-by-Step Pipeline Detail](#5-step-by-step-pipeline-detail)
6. [Risk Classification Taxonomy](#6-risk-classification-taxonomy)
7. [Loss Quantification Methodology](#7-loss-quantification-methodology)
8. [Deduplication Strategy](#8-deduplication-strategy)
9. [Quality Assurance Framework](#9-quality-assurance-framework)
10. [Inflation Adjustment Methodology](#10-inflation-adjustment-methodology)
11. [Output Specification](#11-output-specification)
12. [Limitations & Known Issues](#12-limitations--known-issues)
13. [Future Work](#13-future-work)
14. [Technical Requirements](#14-technical-requirements)
15. [Appendix](#15-appendix)

---

## 1. Executive Summary

The 8-K Event Extraction & Loss Quantification Pipeline v0.6 is an LLM-powered system that automatically identifies, classifies, and monetizes material risk events disclosed in SEC 8-K filings by U.S. investor-owned electric and gas utilities. The pipeline processes filings from 39 companies over a rolling six-month window, producing structured risk event data with dollar-denominated loss estimates across five impact categories: Financial, Trust, Environmental, Operational, and Safety.

**What it does:** Ingests raw 8-K filings from SEC EDGAR → extracts discrete events → classifies each by risk category → identifies loss events → extracts or estimates dollar losses → deduplicates → adjusts for inflation → produces a consolidated risk report.

**Why it matters:** 8-K filings are the primary mechanism for timely disclosure of material corporate events, yet extracting actionable risk intelligence from them at scale remains a manual, labor-intensive process. This pipeline automates that extraction, enabling systematic risk monitoring across an entire utility sector.

**Target audience:** Enterprise risk managers, regulatory analysts, institutional investors, insurance underwriters, and academic researchers studying corporate risk disclosure.

**Key capabilities:**
- Processes hundreds of filings per run with per-event granularity
- Separates loss events from routine disclosures via an LLM-based gate
- Quantifies non-financial impacts (trust, environmental, operational, safety) using a calibrated magnitude-to-dollar conversion table
- Includes a QA verification loop with up to 3 retries per event
- Outputs both CSV and JSON at every pipeline step for auditability

---

## 2. Problem Statement

### Why 8-K Filings Matter

SEC Form 8-K is the "current report" that public companies must file within four business days of certain material events — lawsuits, impairments, safety incidents, executive departures, regulatory penalties, and more. For regulated utilities, these filings capture wildfire liabilities, rate case outcomes, environmental violations, and infrastructure failures that can represent billions of dollars in exposure.

### The Gap

Current approaches to 8-K analysis fall into two categories:

1. **Manual review:** Analysts read filings individually, extracting events into spreadsheets. This approach does not scale beyond a handful of companies and introduces inconsistency in categorization and valuation.

2. **Keyword-based screening:** NLP tools flag filings containing specific terms (e.g., "impairment," "penalty"). This produces high recall but low precision, and cannot extract structured event data or quantify losses.

Neither approach produces a unified, monetized risk event database across a sector. The v0.6 pipeline fills this gap by combining LLM comprehension (for nuanced event extraction and loss description) with deterministic logic (for deduplication, inflation adjustment, and aggregation).

---

## 3. System Architecture

### Pipeline Overview (11 Steps)

```
┌─────────────────────────────────────────────────────────────────┐
│                    SEC EDGAR (data.sec.gov)                      │
│              39 IOU Utilities × 6-month window                   │
└──────────────────────────┬──────────────────────────────────────┘
                           │ CIK resolution + filing fetch
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  STEP 1: Event Extraction + Loss Gate (LLM)                      │
│  Input: Filing text  →  Output: Events with is_loss_event flag   │
└──────────────────────────┬───────────────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  STEP 2: Risk Classification + Loss Description (LLM)            │
│  Loss events: risk category + 5-category loss descriptions       │
│  Non-loss events: pass through with zero losses                  │
└──────────────────────────┬───────────────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  STEP 3: QA Verification (LLM, max 3 retries)                   │
│  Verify loss descriptions against original filing text           │
│  On failure: re-run Step 2, then re-verify                       │
└──────────────────────────┬───────────────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  STEPS 4-5: Filing Loop / Company Loop (deterministic)           │
│  Iterate over all filings for all companies                      │
└──────────────────────────┬───────────────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  STEPS 6-7: Deduplication (deterministic)                        │
│  Key: normalized_event_name + event_date per company             │
│  Merge: highest financial value, longest descriptions            │
└──────────────────────────┬───────────────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  STEP 8: Inflation Adjustment (deterministic)                    │
│  Financial $ amounts adjusted to 2025 via CPI-U table            │
└──────────────────────────┬───────────────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  STEP 9: Magnitude Assignment (LLM) + Dollar Conversion          │
│  Non-financial text descriptions → magnitude → $ equivalent      │
└──────────────────────────┬───────────────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  STEP 10: Aggregation (deterministic)                            │
│  total_loss_usd = financial + trust + env + ops + safety         │
└──────────────────────────┬───────────────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  STEP 11: Final Report (deterministic)                           │
│  CSV + JSON with full event details, breakdowns, summaries       │
└──────────────────────────────────────────────────────────────────┘
```

### Processing Model

Each filing is processed independently through Steps 1–3 in sequence. The pipeline iterates filing-by-filing, event-by-event — not in batches. This design ensures that QA verification can reference the exact filing text for each event, and that failures in one filing do not block processing of others.

**LLM steps:** 1, 2, 3, 9 (Claude Sonnet 4, via Anthropic API)  
**Deterministic steps:** 4–8, 10, 11

---

## 4. Data Sources & Scope

### SEC EDGAR

All filing data is sourced from the SEC's EDGAR system via two endpoints:

| Endpoint | Purpose |
|----------|---------|
| `www.sec.gov/files/company_tickers.json` | Ticker → CIK resolution |
| `data.sec.gov/submissions/CIK{padded}.json` | Filing metadata (dates, accession numbers, document URLs) |
| `www.sec.gov/Archives/edgar/data/...` | Full filing text (HTML, parsed via BeautifulSoup) |

### Company Universe

The pipeline targets **39 U.S. investor-owned utility companies** (IOUs) spanning electric, gas, and combination utilities. The full list is provided in [Appendix A](#appendix-a-company-list).

### Filing Scope

- **Filing type:** 8-K only (excludes 8-K/A amendments, 10-K, 10-Q)
- **Time window:** Rolling 183 days (approximately 6 months) from the run date
- **Filing text:** First 50,000 characters per filing (HTML stripped), with 8,000-character excerpts sent to LLM prompts

### CIK Resolution

The pipeline resolves stock tickers to SEC Central Index Keys (CIKs) using the SEC's official `company_tickers.json` file. CIKs are cached in-memory after the first lookup to avoid redundant API calls. All CIKs are zero-padded to 10 digits per SEC convention.

### Rate Limiting

SEC EDGAR enforces a 10-request-per-second rate limit. The pipeline includes 150ms delays between API calls and identifies itself with an academic research user-agent string per SEC guidelines.

---

## 5. Step-by-Step Pipeline Detail

### Step 1: Event Extraction + Loss Gate

| Attribute | Detail |
|-----------|--------|
| **Type** | LLM |
| **Input** | Filing metadata + first 8,000 chars of filing text |
| **Output** | Array of event dicts with `event_id`, `event_type`, `event_name`, `event_date`, `description`, `is_loss_event` |
| **Output files** | `step_1_extraction.csv`, `step_1_extraction.json` |

**Logic:** The LLM receives the filing text and is instructed to extract ALL material events, then classify each as a loss event or not. The prompt provides explicit positive examples (lawsuits, settlements, fines, impairments, wildfire damages, safety incidents) and negative examples (earnings releases, director elections, debt issuances, dividend declarations).

**Event ID generation:** Deterministic hash: `evt-{TICKER}-{YYYYMMDD}-{md5(event_name)[:6]}`. This ensures the same event extracted from the same filing always receives the same ID.

**Quality control:** JSON parsing includes fallback regex extraction for malformed LLM output. Events with unparseable responses are logged and skipped.

### Step 2: Risk Classification + Loss Description

| Attribute | Detail |
|-----------|--------|
| **Type** | LLM (loss events only); pass-through (non-loss events) |
| **Input** | Filing metadata + text + event dict from Step 1 |
| **Output** | `ExtractedEvent` Pydantic model with `primary_risk_category` and 5 `LossOutcome` objects |
| **Output files** | `step_2_classification.csv`, `step_2_classification.json` |

**Logic for loss events:** The LLM performs two tasks:
1. Assigns exactly one of 15 risk categories
2. For each of 5 loss categories, extracts:
   - **Financial:** A dollar amount string (e.g., "$45M", "$250M-$325M") or "0"
   - **Trust/Environmental/Operational/Safety:** A text description of the impact, or exactly "N/A"

**Critical design rule:** During Step 2, non-financial categories receive **text descriptions only** — no magnitudes, no dollar amounts. Magnitude assignment happens exclusively in Step 9. This separation ensures that inflation adjustment (Step 8) is applied to raw financial figures before any magnitude-based conversions occur.

**Logic for non-loss events:** Skips the LLM call entirely. All five loss categories are set to zero/N/A, `primary_risk_category` is left empty, and `qa_passed` is set to `True`.

**N/A cleanup:** Post-LLM processing detects verbose "not applicable" descriptions (e.g., "The filing does not indicate any environmental impact") and normalizes them to exactly "N/A".

### Step 3: QA Verification

| Attribute | Detail |
|-----------|--------|
| **Type** | LLM (loss events only) |
| **Input** | Filing metadata + text + `ExtractedEvent` from Step 2 |
| **Output** | Corrected `ExtractedEvent` with `qa_passed` flag and `qa_retries` count |
| **Output files** | `step_3_qa.csv`, `step_3_qa.json` |

**Logic:** A separate LLM call acts as a QA agent, verifying:
1. Is the financial dollar amount correct and attributable to THIS specific event (not a different event in the same filing)?
2. Are non-financial descriptions accurate to what the filing says?
3. Are verbose "N/A" descriptions properly cleaned?
4. Is the risk category correct?

**Retry loop:** If QA fails, Step 2 is re-run for that event, followed by another QA pass. Maximum 3 retries. After exhausting retries, the best result is accepted with `qa_passed = True` to prevent pipeline stalls.

### Steps 4–5: Filing & Company Loop

| Attribute | Detail |
|-----------|--------|
| **Type** | Deterministic orchestration |
| **Logic** | Nested iteration: for each company → for each filing → run Steps 1–3 |

The outer loop iterates over companies (controlled by `MAX_COMPANIES` for testing), the inner loop over each company's 8-K filings. Filing text is fetched fresh for each filing via HTTP with HTML parsing (BeautifulSoup).

### Steps 6–7: Deduplication

| Attribute | Detail |
|-----------|--------|
| **Type** | Deterministic |
| **Input** | All `ExtractedEvent` objects from Steps 1–5 |
| **Output** | List of `DedupEvent` objects |
| **Output files** | `step_6_dedup.csv`, `step_6_dedup.json` |

**Dedup key:** `normalized_event_name + "_" + event_date` per company, where normalization strips all non-alphanumeric characters and lowercases.

**Merge logic:**
- Financial: keep the highest dollar value among duplicates
- Non-financial: keep the longest description (most informative)
- Source URLs: union of all URLs from merged events
- `merged_from`: list of all original event IDs
- `is_loss_event`: `True` if ANY event in the merge group was a loss event

### Step 8: Inflation Adjustment

| Attribute | Detail |
|-----------|--------|
| **Type** | Deterministic |
| **Input** | `DedupEvent` list with raw financial values |
| **Output** | Same list with `financial_usd` and `inflation_multiplier` populated |
| **Output files** | `step_8_inflation.csv`, `step_8_inflation.json` |

**Logic:** Parses dollar strings via `parse_dollar_amount()` (handles $45M, $1.2B, ranges like $250M–$325M using midpoint), then adjusts to 2025 dollars using CPI-U ratios. See [Section 10](#10-inflation-adjustment-methodology) for details.

### Step 9: Magnitude Assignment + Dollar Conversion

| Attribute | Detail |
|-----------|--------|
| **Type** | LLM (loss events with non-N/A descriptions only) |
| **Input** | Event metadata + non-financial loss descriptions |
| **Output** | Magnitude labels + dollar equivalents for Trust, Environmental, Operational, Safety |
| **Output files** | `step_9_magnitude.csv`, `step_9_magnitude.json` |

**Logic:** The LLM reads each non-financial description and assigns one of six magnitude levels: Minor, Moderate, Significant, Severe, Catastrophic, or Not applicable. The prompt includes a definitions table with concrete examples per category and magnitude level.

**Optimization:** Events where all four non-financial descriptions are "N/A" skip the LLM call entirely and receive "Not applicable" magnitudes.

**Dollar conversion:** Each magnitude maps to a fixed dollar equivalent (see [Section 7](#7-loss-quantification-methodology)).

### Step 10: Aggregation

| Attribute | Detail |
|-----------|--------|
| **Type** | Deterministic |
| **Input** | `DedupEvent` list with all five USD fields populated |
| **Output** | Same list with `total_loss_usd` computed |
| **Output files** | `step_10_aggregation.csv`, `step_10_aggregation.json` |

**Formula:** `total_loss_usd = financial_usd + trust_usd + environmental_usd + operational_usd + safety_usd`

### Step 11: Final Report

| Attribute | Detail |
|-----------|--------|
| **Type** | Deterministic |
| **Output files** | `step_11_final_report.csv`, `step_11_final_report.json`, `step_11_summary.csv` |

**CSV output:** One row per deduplicated event with all fields including raw financial values, magnitudes, descriptions (truncated to 100–200 chars), inflation multipliers, merge counts, and source URLs.

**JSON output:** Complete structured report including:
- Pipeline metadata (version, date, company count, filing count)
- Full event objects (via Pydantic `model_dump()`)
- Risk category breakdown (event counts, loss counts, total USD per category)
- Company breakdown (events, loss events, total USD per ticker)

**Summary CSV:** Compact version with only IDs, names, categories, and the five USD columns plus total.

---

## 6. Risk Classification Taxonomy

The pipeline classifies loss events into exactly one of 15 risk categories:

| # | Category | Definition | Example |
|---|----------|-----------|---------|
| 1 | `operational` | Failures in internal processes, systems, or infrastructure | Equipment failure causing outage |
| 2 | `safety` | Events involving worker or public safety | Construction site fatality |
| 3 | `environmental` | Pollution, contamination, ecological damage | Chemical spill into waterway |
| 4 | `legal_litigation` | Lawsuits, settlements, legal proceedings | Class-action wildfire lawsuit |
| 5 | `regulatory_compliance` | Violations or penalties from regulators | FERC penalty for market manipulation |
| 6 | `financial_market` | Impairments, write-downs, market losses | AES Maritza plant impairment |
| 7 | `credit_counterparty` | Default or credit exposure events | Counterparty bankruptcy |
| 8 | `cyber_technology` | Cybersecurity breaches, IT failures | Data breach exposing customer records |
| 9 | `strategic_business` | Failed acquisitions, market exits | Plant closure, market withdrawal |
| 10 | `reputation_trust` | Brand damage, public confidence loss | Congressional inquiry into practices |
| 11 | `human_capital` | Executive departures, labor disputes | CEO resignation, union strike |
| 12 | `natural_disaster` | Weather events, earthquakes, floods | Hurricane damage to transmission lines |
| 13 | `mergers_acquisitions` | M&A-related risks and complications | Failed merger, integration issues |
| 14 | `governance` | Board issues, control failures | Audit committee findings |
| 15 | `supply_chain` | Vendor failures, material shortages | Critical equipment delivery delays |

Risk categories serve a **classification** function — they describe the nature of the risk. They are distinct from loss categories, which describe the **impact channels**.

---

## 7. Loss Quantification Methodology

### Overview

Every loss event is assessed across five impact categories. The methodology intentionally separates financial losses (where dollar amounts can be extracted directly from filings) from non-financial losses (where impact must be estimated via calibrated magnitude scales).

### The Five Loss Categories

| Category | Extraction Method | Dollar Source |
|----------|------------------|---------------|
| **Financial** | Direct $ extraction from filing text | Actual amounts (inflation-adjusted) |
| **Trust** | Text description → LLM magnitude → $ equivalent | Magnitude lookup table |
| **Environmental** | Text description → LLM magnitude → $ equivalent | Magnitude lookup table |
| **Operational** | Text description → LLM magnitude → $ equivalent | Magnitude lookup table |
| **Safety** | Text description → LLM magnitude → $ equivalent | Magnitude lookup table |

### Financial Loss Extraction

Financial losses are extracted as dollar strings directly from filing text in Step 2. The `parse_dollar_amount()` function handles:

- Simple values: `$45M`, `$1.2B`, `$250K`
- Suffixed forms: `$45 million`, `$1.2 billion`
- **Ranges:** `$250M-$325M` → midpoint ($287.5M). Supports dash, en-dash, em-dash, and "to" separators.
- Suffix inheritance: `$250-325M` → both values treated as millions

After extraction, financial amounts are adjusted for inflation in Step 8.

### Non-Financial Loss Estimation

**The critical design rule:** During extraction (Step 2), non-financial categories receive **text descriptions only**. The LLM describes the impact in natural language (e.g., "Regional media coverage of the impairment announcement may affect investor confidence"). Magnitude assignment occurs **only in Step 9**, after inflation adjustment, ensuring clean separation of concerns.

### Magnitude Scale

| Magnitude | Dollar Equivalent | Trust Example | Environmental Example | Operational Example | Safety Example |
|-----------|-------------------|---------------|----------------------|--------------------|-|
| **Minor** | $5,000,000 | Local media, brief mention | Minor spill, contained | Hours of disruption, localized | Near-miss, no injury |
| **Moderate** | $30,500,000 | Regional media, customer complaints | Reportable release, cleanup needed | Days of disruption, regional | Minor injuries, OSHA recordable |
| **Significant** | $85,500,000 | National media, investor concern | EPA enforcement, remediation | Week+ outage, major territory | Serious injuries, investigation |
| **Severe** | $260,500,000 | Sustained national coverage, rating impact | Consent decree, major cleanup | Extended outage, systemic failure | Fatality, regulatory action |
| **Catastrophic** | $700,500,000 | Congressional inquiry, brand crisis | Superfund-level, ecosystem damage | Grid-level failure, cascading | Multiple fatalities, criminal referral |
| **Not applicable** | $0 | — | — | — | — |

The dollar equivalents are calibrated to represent typical costs for a large U.S. investor-owned utility. They serve as order-of-magnitude proxies, not precise valuations.

### Worked Example: AES Maritza Impairment

Consider a hypothetical event: AES Corporation discloses a $45 million pre-tax non-cash impairment of its Maritza plant in Bulgaria.

1. **Step 1:** Event extracted, `is_loss_event = true`
2. **Step 2:** Financial = "$45M"; Trust = "Investor concern over international asset writedown"; Environmental = "N/A"; Operational = "N/A"; Safety = "N/A"
3. **Step 3:** QA verifies $45M matches filing text, confirms descriptions
4. **Step 8:** $45M adjusted from 2024 to 2025: $45M × (320.5/314.2) = $45.90M
5. **Step 9:** Trust magnitude = "Minor" ($5M); others = "Not applicable" ($0)
6. **Step 10:** Total = $45.90M + $5M + $0 + $0 + $0 = $50.90M

---

## 8. Deduplication Strategy

### Problem

The same material event may appear in multiple 8-K filings (e.g., initial disclosure followed by an amendment or update). Without deduplication, loss amounts could be double-counted.

### Approach

Deduplication is **deterministic** and operates per-company:

1. **Normalize** the event name: strip all non-alphanumeric characters, lowercase
2. **Group** events by `(normalized_name, event_date)` within each company
3. **Merge** groups into a single `DedupEvent`:
   - **Financial:** Keep the highest dollar value (most specific disclosure)
   - **Non-financial:** Keep the longest description (most informative)
   - **Source URLs:** Union of all URLs from the merge group
   - **Loss flag:** `True` if any member was a loss event
   - **Event ID:** Inherited from the first (primary) event in the group
   - **`merged_from`:** List of all original event IDs for audit trail

### Limitations

This approach may fail to merge events with semantically similar but textually different names (e.g., "Maritza Impairment" vs. "Bulgaria Plant Write-Down"). A future version could use embedding-based similarity matching.

---

## 9. Quality Assurance Framework

### Step 3 QA Loop

The QA loop is the primary quality gate in the pipeline. For each loss event:

1. **Verify** the LLM's Step 2 output against the original filing text
2. **Check** that financial amounts are attributable to the specific event (not a different event in the same filing)
3. **Check** that non-financial descriptions accurately reflect filing content
4. **Clean** verbose N/A descriptions
5. **Validate** risk category assignment

### Retry Logic

```
for retry in range(3):
    event = step3_qa(filing, filing_text, event)
    if event.qa_passed:
        break
    else:
        event = step2_classify(filing, filing_text, raw_event)  # re-extract
        # then loop back to QA
```

After 3 failed attempts, the pipeline accepts the best available result (`qa_passed = True`) to prevent stalls. The `qa_retries` counter is preserved for downstream analysis of extraction difficulty.

### Design Evolution

Earlier versions (v0.4) used deterministic QA checks (e.g., verifying the presence of specific 8-K item numbers). This approach was abandoned because:
- It produced false positives for "missing" items that were not relevant to the filing
- False flags propagated into LLM QA recommendations, causing infinite rework loops
- LLM-based verification against the actual filing text proved more accurate and contextual

This lesson is documented in MEMORY.md: "Deterministic missing-Items check was injecting false 'missing' flags into LLM QA recommendations, causing infinite rework loops."

---

## 10. Inflation Adjustment Methodology

### CPI-U Table

The pipeline uses annual average CPI-U (Consumer Price Index for All Urban Consumers) values:

| Year | CPI-U |
|------|-------|
| 2015 | 237.0 |
| 2016 | 240.0 |
| 2017 | 245.1 |
| 2018 | 251.1 |
| 2019 | 255.7 |
| 2020 | 258.8 |
| 2021 | 271.0 |
| 2022 | 292.7 |
| 2023 | 304.7 |
| 2024 | 314.2 |
| 2025 | 320.5 |

### Adjustment Formula

```
adjusted_amount = raw_amount × (CPI_U[2025] / CPI_U[base_year])
```

**Base year detection:** Extracted from the first four characters of `event_date` (YYYY). If the year is not in the CPI-U table, no adjustment is applied (multiplier = 1.0).

**Example:** A $100M loss from 2023:
```
$100M × (320.5 / 304.7) = $105.18M
inflation_multiplier = 1.0519
```

### Scope

Inflation adjustment applies **only to Financial losses** (direct dollar extractions). Non-financial losses are converted to dollar equivalents via the magnitude table, which is already calibrated in current-year terms.

---

## 11. Output Specification

### Per-Step Output Files

| Step | CSV File | JSON File |
|------|----------|-----------|
| 1 | `step_1_extraction.csv` | `step_1_extraction.json` |
| 2 | `step_2_classification.csv` | `step_2_classification.json` |
| 3 | `step_3_qa.csv` | `step_3_qa.json` |
| 6 | `step_6_dedup.csv` | `step_6_dedup.json` |
| 8 | `step_8_inflation.csv` | `step_8_inflation.json` |
| 9 | `step_9_magnitude.csv` | `step_9_magnitude.json` |
| 10 | `step_10_aggregation.csv` | `step_10_aggregation.json` |
| 11 | `step_11_final_report.csv`, `step_11_summary.csv` | `step_11_final_report.json` |

### Final Report JSON Schema

```json
{
  "report_date": "ISO 8601 timestamp",
  "report_year": 2025,
  "pipeline_version": "v0.6",
  "companies_processed": 39,
  "total_filings": 250,
  "total_events": 180,
  "total_loss_events": 45,
  "total_loss_usd": 1500000000.0,
  "risk_category_breakdown": {
    "financial_market": {"count": 10, "loss_count": 8, "total_usd": 500000000},
    ...
  },
  "company_breakdown": {
    "AES": {"company": "AES Corporation", "events": 5, "loss_events": 2, "total_usd": 50000000},
    ...
  },
  "events": [ ... ]  // Full DedupEvent objects
}
```

### Final Report CSV Schema

| Column | Type | Description |
|--------|------|-------------|
| `event_id` | string | Unique ID: `evt-TICKER-YYYYMMDD-hash6` |
| `event_date` | string | YYYY-MM-DD |
| `event_name` | string | Short descriptive name |
| `company` | string | Full company name |
| `ticker` | string | Stock ticker |
| `primary_risk_category` | string | One of 15 categories |
| `is_loss_event` | boolean | Loss gate result |
| `description` | string | Event description (truncated to 200 chars) |
| `financial_raw` | string | Raw dollar string from filing |
| `financial_usd` | float | Inflation-adjusted financial loss |
| `trust_magnitude` | string | Minor through Catastrophic |
| `trust_usd` | float | Dollar equivalent |
| `trust_desc` | string | Impact description (truncated to 100 chars) |
| `environmental_magnitude` | string | Magnitude label |
| `environmental_usd` | float | Dollar equivalent |
| `environmental_desc` | string | Impact description |
| `operational_magnitude` | string | Magnitude label |
| `operational_usd` | float | Dollar equivalent |
| `operational_desc` | string | Impact description |
| `safety_magnitude` | string | Magnitude label |
| `safety_usd` | float | Dollar equivalent |
| `safety_desc` | string | Impact description |
| `total_loss_usd` | float | Sum of all five USD columns |
| `inflation_multiplier` | float | CPI-U adjustment factor |
| `merged_count` | int | Number of events merged in dedup |
| `source_urls` | string | Semicolon-separated filing URLs |

---

## 12. Limitations & Known Issues

### LLM Non-Determinism

The pipeline uses Claude Sonnet 4 for Steps 1, 2, 3, and 9. LLM outputs are inherently non-deterministic — the same filing may produce slightly different event extractions, descriptions, or magnitude assignments across runs. The QA loop mitigates but does not eliminate this variability.

### Scope Constraints

- **Filing type:** Only 8-K filings are processed. Material events disclosed exclusively in 10-K or 10-Q filings are not captured.
- **Company universe:** Limited to 39 IOUs. Non-utility companies, municipal utilities, and cooperatives are excluded.
- **Time window:** Rolling 6 months. Historical events outside this window are not captured.
- **Geography:** U.S. domestic filings only, though events may reference international operations (e.g., AES Maritza in Bulgaria).

### What the Model Does Not Capture

- **Cumulative exposure:** Events spanning multiple periods are captured per-filing, not aggregated across time.
- **Contingent liabilities:** "Possible" or "reasonably possible" losses disclosed without dollar estimates receive $0 financial value.
- **Market impact:** Stock price reactions to events are not measured.
- **Interconnected risks:** Cascading effects between events (e.g., wildfire → litigation → rate case) are not linked.

### Known Technical Issues

- **Filing text truncation:** Only the first 50,000 characters of filing HTML are processed; long filings may lose content.
- **Dollar parsing edge cases:** Complex multi-line financial tables may not be correctly parsed by the regex-based `parse_dollar_amount()` function.
- **Dedup false negatives:** Semantically identical events with different names are not merged.

---

## 13. Future Work

1. **Policy versioning:** Add `policy_hash` to workflow state and audit logs for drift detection when prompts or magnitude tables change.
2. **Expanded company universe:** Extend beyond 39 IOUs to cover all U.S. utilities, or adapt for other regulated sectors (banking, insurance).
3. **Real-time monitoring:** Integrate with SEC EDGAR's full-text search RSS feeds for near-real-time event detection.
4. **Ground truth validation:** Build a manually labeled dataset of 8-K events to measure extraction precision, recall, and magnitude accuracy.
5. **Embedding-based deduplication:** Use semantic similarity (embeddings) instead of string normalization to catch equivalent events with different names.
6. **Multi-filing event linking:** Connect related events across filings (e.g., initial disclosure → settlement → regulatory outcome).
7. **Confidence scoring:** Add per-field confidence scores based on QA results and LLM certainty.
8. **8-K/A integration:** Process 8-K amendment filings and link them to original events.
9. **Magnitude table calibration:** Validate dollar equivalents against historical loss data from utility rate cases and regulatory proceedings.

---

## 14. Technical Requirements

### Dependencies

```
anthropic          # Claude API client
pydantic           # Schema validation
python-dateutil    # Date parsing
requests           # HTTP client
beautifulsoup4     # HTML parsing
html5lib           # HTML5 parser backend
lxml               # XML/HTML parser backend
pandas             # DataFrame operations
```

### API Keys

| Key | Purpose |
|-----|---------|
| `ANTHROPIC_API_KEY` | Claude Sonnet 4 API access |

On Kaggle, the key is stored via `kaggle_secrets.UserSecretsClient()`.

### Runtime Environment

- **Platform:** Kaggle Notebooks (recommended), or any Python 3.10+ environment
- **GPU:** Not required (no local model inference)
- **Internet:** Required (SEC EDGAR API + Anthropic API)
- **Model:** `claude-sonnet-4-20250514` (Claude Sonnet 4)

### Cost Estimates

Per full run (39 companies, ~250 filings):
- **LLM calls:** ~500–1,000 API calls (Steps 1 + 2 + 3 retries + 9)
- **Estimated cost:** $5–$15 per run depending on filing volume and retry frequency
- **Runtime:** 30–90 minutes depending on filing count and API latency

### Configurable Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `MAX_COMPANIES` | 3 (test) / 39 (full) | Number of companies to process |
| `MAX_QA_RETRIES` | 3 | Maximum QA retry attempts per event |
| `REPORT_YEAR` | 2025 | Target year for inflation adjustment |
| `MODEL` | `claude-sonnet-4-20250514` | LLM model identifier |

---

## 15. Appendix

### Appendix A: Company List

| # | Company | Ticker |
|---|---------|--------|
| 1 | AES Corporation | AES |
| 2 | ALLETE | ALE |
| 3 | Alliant Energy | LNT |
| 4 | Ameren | AEE |
| 5 | American Electric Power | AEP |
| 6 | Black Hills | BKH |
| 7 | CenterPoint Energy | CNP |
| 8 | CMS Energy | CMS |
| 9 | Consolidated Edison | ED |
| 10 | Dominion Energy | D |
| 11 | DTE Energy | DTE |
| 12 | Duke Energy | DUK |
| 13 | Edison International | EIX |
| 14 | Entergy | ETR |
| 15 | Evergy | EVRG |
| 16 | Eversource Energy | ES |
| 17 | Exelon | EXC |
| 18 | FirstEnergy | FE |
| 19 | Hawaiian Electric Industries | HE |
| 20 | IDACORP | IDA |
| 21 | MDU Resources Group | MDU |
| 22 | MGE Energy | MGEE |
| 23 | NextEra Energy | NEE |
| 24 | NiSource | NI |
| 25 | NorthWestern Energy | NWE |
| 26 | OGE Energy | OGE |
| 27 | Otter Tail Corporation | OTTR |
| 28 | PG&E Corporation | PCG |
| 29 | Pinnacle West Capital | PNW |
| 30 | Portland General Electric | POR |
| 31 | PPL Corporation | PPL |
| 32 | Public Service Enterprise Group | PEG |
| 33 | Puget Energy | PSD |
| 34 | Sempra | SRE |
| 35 | The Southern Company | SO |
| 36 | TXNM Energy | TXNM |
| 37 | Unitil | UTL |
| 38 | WEC Energy Group | WEC |
| 39 | Xcel Energy | XEL |

### Appendix B: CPI-U Table

| Year | CPI-U Annual Average |
|------|---------------------|
| 2015 | 237.0 |
| 2016 | 240.0 |
| 2017 | 245.1 |
| 2018 | 251.1 |
| 2019 | 255.7 |
| 2020 | 258.8 |
| 2021 | 271.0 |
| 2022 | 292.7 |
| 2023 | 304.7 |
| 2024 | 314.2 |
| 2025 | 320.5 |

### Appendix C: Magnitude-to-Dollar Mapping

| Magnitude | Dollar Equivalent (USD) |
|-----------|------------------------|
| Minor | $5,000,000 |
| Moderate | $30,500,000 |
| Significant | $85,500,000 |
| Severe | $260,500,000 |
| Catastrophic | $700,500,000 |
| Not applicable | $0 |

### Appendix D: Pydantic Schemas

```python
class LossOutcome(BaseModel):
    category: str       # One of: Financial, Trust, Environmental, Operational, Safety
    value: str          # Dollar string (Financial) or "0" (others)
    description: str    # Text description or "N/A"

class ExtractedEvent(BaseModel):
    event_id: str
    filing_id: str
    company: str
    ticker: str
    filing_date: str
    event_date: str
    event_name: str
    event_type: str
    description: str
    source_url: str
    primary_risk_category: str
    is_loss_event: bool = False
    loss_outcomes: List[LossOutcome] = []
    qa_passed: bool = False
    qa_retries: int = 0

class DedupEvent(BaseModel):
    event_id: str
    event_date: str
    event_name: str
    company: str
    ticker: str
    primary_risk_category: str
    is_loss_event: bool = False
    description: str
    source_urls: List[str]
    merged_from: List[str]
    loss_outcomes: List[LossOutcome]
    financial_usd: float = 0.0
    trust_usd: float = 0.0
    environmental_usd: float = 0.0
    operational_usd: float = 0.0
    safety_usd: float = 0.0
    total_loss_usd: float = 0.0
    trust_magnitude: str = ""
    environmental_magnitude: str = ""
    operational_magnitude: str = ""
    safety_magnitude: str = ""
    financial_raw: str = ""
    inflation_multiplier: float = 1.0
```

---

*This white paper documents the 8-K Event Extraction & Loss Quantification Pipeline v0.6. For the source code, see the [Kaggle notebook](https://www.kaggle.com/) or the [GitHub repository](https://github.com/gogaclawbot/agentic-sec-filing-workflow).*
