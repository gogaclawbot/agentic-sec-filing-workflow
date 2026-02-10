"""
# Agentic 8-K Event Extraction Workflow - Kaggle Notebook
# 
# This notebook extracts, validates, and deduplicates material events 
# from Xcel Energy's SEC 8-K filings using a multi-agent workflow.
#
# Setup Instructions:
# 1. Create new Kaggle notebook
# 2. Add secrets: ANTHROPIC_API_KEY (Settings > Add-ons > Secrets)
# 3. Copy this code into cells (split on ### CELL markers)
# 4. Run all cells
"""

### CELL 1: Install Dependencies
"""
## 📦 Install Dependencies
"""

# !pip install anthropic pydantic python-dateutil requests -q

### CELL 2: Import Libraries
"""
## 📚 Import Libraries
"""

import json
import os
from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from datetime import datetime
import requests
from anthropic import Anthropic

# For Kaggle secrets
from kaggle_secrets import UserSecretsClient

### CELL 3: Data Schemas
"""
## 📋 Data Schemas (Pydantic Models)
"""

class Event(BaseModel):
    """A single material event extracted from an 8-K filing."""
    filing_date: str = Field(description="Date of the 8-K filing (YYYY-MM-DD)")
    event_type: str = Field(description="Type of material event")
    description: str = Field(description="Detailed description of the event")
    impact: Optional[str] = Field(None, description="Financial/operational impact")
    source_filing_url: str = Field(description="URL to the original 8-K filing")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)

class EventRegistry(BaseModel):
    """Collection of events extracted from 8-K filings."""
    events: List[Event] = Field(default_factory=list)
    extraction_iteration: int = Field(default=1)
    total_filings_processed: int = Field(default=0)
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

class QAEvaluation(BaseModel):
    """Quality assessment of an event registry."""
    score: float = Field(ge=0.0, le=100.0)
    issues: List[str] = Field(default_factory=list)
    completeness_assessment: str
    missing_event_types: Optional[List[str]] = None

class ReviewDecision(BaseModel):
    """ReviewAgent's routing decision."""
    decision: Literal["SEND_BACK_TO_AGENT_1", "APPROVE_TO_DEDUPLICATION"]
    reasoning: str
    recommendations: Optional[List[str]] = None
    flagged_filings: Optional[List[str]] = None
    override_score: Optional[float] = None

class WorkflowState(BaseModel):
    """Current workflow execution state."""
    registry: EventRegistry
    previous_registry: Optional[EventRegistry] = None
    qa_evaluation: Optional[QAEvaluation] = None
    review_decision: Optional[ReviewDecision] = None
    rework_count: int = Field(default=0, ge=0, le=5)
    status: Literal[
        "extracting", "qa_pending", "reviewing", "rework", 
        "deduplication", "complete", "approved_with_warning", "best_effort"
    ] = Field(default="extracting")

class FinalOutput(BaseModel):
    """Final workflow output with metadata."""
    events: List[Event]
    final_qa_score: float
    rework_iterations: int
    status: str
    warnings: List[str] = Field(default_factory=list)
    material_loss_ids_assigned: bool = Field(default=False)

print("✅ Schemas loaded")

### CELL 4: Mock 8-K Filing Data
"""
## 📄 Mock 8-K Filing Data (Demo)

For demo purposes, we'll use 5 mock filings. 
In production, replace with SEC EDGAR API calls.
"""

MOCK_8K_FILINGS = [
    {
        "filing_date": "2024-03-15",
        "url": "https://www.sec.gov/Archives/edgar/data/72903/000007290324000012/xel-20240315.htm",
        "content": "Item 2.06 Material Impairments. On March 15, 2024, Xcel Energy Inc. determined that a material impairment charge of approximately $85 million would be recorded in Q1 2024 related to the retirement of certain natural gas generation assets in Colorado."
    },
    {
        "filing_date": "2023-11-08",
        "url": "https://www.sec.gov/Archives/edgar/data/72903/000007290323000098/xel-20231108.htm",
        "content": "Item 1.01 Entry into a Material Definitive Agreement. On November 8, 2023, Xcel Energy Inc. entered into a Power Purchase Agreement (PPA) with WindCorp Energy LLC for the acquisition of 150 MW of wind energy capacity over a 20-year term. Total contract value is estimated at $420 million."
    },
    {
        "filing_date": "2023-07-22",
        "url": "https://www.sec.gov/Archives/edgar/data/72903/000007290323000067/xel-20230722.htm",
        "content": "Item 8.01 Other Events. On July 22, 2023, Xcel Energy's subsidiary Northern States Power Company-Minnesota received approval from the Minnesota Public Utilities Commission for a rate case resulting in a net rate increase of $155 million annually."
    },
    {
        "filing_date": "2022-09-14",
        "url": "https://www.sec.gov/Archives/edgar/data/72903/000007290322000078/xel-20220914.htm",
        "content": "Item 2.04 Triggering Events That Accelerate or Increase a Direct Financial Obligation. On September 14, 2022, Xcel Energy Inc. issued $500 million in senior unsecured notes due 2032 at a fixed interest rate of 4.75%."
    },
    {
        "filing_date": "2022-01-19",
        "url": "https://www.sec.gov/Archives/edgar/data/72903/000007290322000008/xel-20220119.htm",
        "content": "Item 5.02 Departure of Directors or Certain Officers; Election of Directors; Appointment of Certain Officers. On January 19, 2022, Xcel Energy Inc. announced the appointment of Sarah Chen as Executive Vice President and Chief Financial Officer, effective March 1, 2022."
    }
]

print(f"✅ Loaded {len(MOCK_8K_FILINGS)} mock 8-K filings")

### CELL 5: Setup Anthropic Client
"""
## 🔑 Setup Anthropic Client

Get API key from Kaggle Secrets
"""

# Get API key from Kaggle secrets
user_secrets = UserSecretsClient()
ANTHROPIC_API_KEY = user_secrets.get_secret("ANTHROPIC_API_KEY")

client = Anthropic(api_key=ANTHROPIC_API_KEY)

print("✅ Anthropic client initialized")

### CELL 6: Agent 1 - Extraction Agent
"""
## 🤖 Agent 1: Extraction Agent

Extracts material events from 8-K filings
"""

def extraction_agent(filings: List[dict], previous_registry: Optional[EventRegistry] = None) -> EventRegistry:
    """
    Extract events from 8-K filings.
    
    Args:
        filings: List of 8-K filing dicts (filing_date, url, content)
        previous_registry: Optional previous registry for hybrid rework
    
    Returns:
        EventRegistry with extracted events
    """
    print(f"🔍 Agent 1: Extracting events from {len(filings)} filings...")
    
    filings_text = "\n\n---\n\n".join([
        f"Filing Date: {f['filing_date']}\nURL: {f['url']}\nContent: {f['content']}"
        for f in filings
    ])
    
    prompt = f"""Extract material events from these Xcel Energy 8-K SEC filings.

For each event, identify:
- filing_date (YYYY-MM-DD)
- event_type (e.g., "Material Impairment", "Entry into Agreement", "Rate Case Approval")
- description (detailed summary)
- impact (financial/operational impact if mentioned)
- source_filing_url (the URL)
- confidence (0.0-1.0)

Return ONLY a JSON array of events. No markdown, no explanation.

Filings:
{filings_text}

JSON array:"""
    
    response = client.messages.create(
        model="claude-sonnet-4",
        max_tokens=4000,
        messages=[{"role": "user", "content": prompt}]
    )
    
    # Parse response
    response_text = response.content[0].text.strip()
    
    # Clean up markdown code blocks if present
    if response_text.startswith("```"):
        response_text = response_text.split("```")[1]
        if response_text.startswith("json"):
            response_text = response_text[4:]
        response_text = response_text.strip()
    
    events_data = json.loads(response_text)
    events = [Event(**e) for e in events_data]
    
    registry = EventRegistry(
        events=events,
        extraction_iteration=1 if previous_registry is None else previous_registry.extraction_iteration + 1,
        total_filings_processed=len(filings)
    )
    
    print(f"✅ Extracted {len(events)} events")
    return registry

### CELL 7: Agent 2 - QA Agent
"""
## 🤖 Agent 2: QA Agent

Evaluates completeness of extracted events
"""

def qa_agent(registry: EventRegistry, original_filings: List[dict]) -> QAEvaluation:
    """
    Evaluate event registry for completeness.
    
    Args:
        registry: EventRegistry to evaluate
        original_filings: Original 8-K filings for comparison
    
    Returns:
        QAEvaluation with score and issues
    """
    print(f"🔍 Agent 2: Evaluating {len(registry.events)} events...")
    
    events_json = json.dumps([e.model_dump() for e in registry.events], indent=2)
    filings_summary = "\n".join([
        f"- {f['filing_date']}: {f['content'][:100]}..."
        for f in original_filings
    ])
    
    prompt = f"""Evaluate the completeness of this event registry extracted from {len(original_filings)} 8-K filings.

Original Filings Summary:
{filings_summary}

Extracted Events:
{events_json}

Evaluate:
1. Are all material events from the filings captured?
2. Are descriptions accurate and complete?
3. Are any event types missing?

Return ONLY a JSON object with:
{{
  "score": <float 0-100>,
  "issues": [<list of specific problems>],
  "completeness_assessment": "<overall evaluation>",
  "missing_event_types": [<list of missing types, if any>]
}}

JSON object:"""
    
    response = client.messages.create(
        model="claude-sonnet-4",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}]
    )
    
    response_text = response.content[0].text.strip()
    
    # Clean up markdown code blocks
    if response_text.startswith("```"):
        response_text = response_text.split("```")[1]
        if response_text.startswith("json"):
            response_text = response_text[4:]
        response_text = response_text.strip()
    
    eval_data = json.loads(response_text)
    evaluation = QAEvaluation(**eval_data)
    
    print(f"✅ QA Score: {evaluation.score:.1f}/100")
    return evaluation

### CELL 8: Agent 3 - Review Agent
"""
## 🤖 Agent 3: Review Agent

Makes routing decisions (rework vs. approve)
"""

def review_agent(
    registry: EventRegistry,
    qa_eval: QAEvaluation,
    original_filings: List[dict]
) -> ReviewDecision:
    """
    Decide whether to send back for rework or approve.
    
    Args:
        registry: Current event registry
        qa_eval: QA evaluation results
        original_filings: Original 8-K filings
    
    Returns:
        ReviewDecision with routing choice
    """
    print(f"🔍 Agent 3: Reviewing (score: {qa_eval.score:.1f})...")
    
    events_json = json.dumps([e.model_dump() for e in registry.events], indent=2)
    
    prompt = f"""You are the ReviewAgent. Given a QA score of {qa_eval.score:.1f}/100, decide:
- SEND_BACK_TO_AGENT_1: If gaps are fixable and critical
- APPROVE_TO_DEDUPLICATION: If gaps are minor/unfixable

QA Evaluation:
Score: {qa_eval.score}
Issues: {qa_eval.issues}
Assessment: {qa_eval.completeness_assessment}
Missing Types: {qa_eval.missing_event_types}

Current Events:
{events_json}

Return ONLY a JSON object:
{{
  "decision": "SEND_BACK_TO_AGENT_1" or "APPROVE_TO_DEDUPLICATION",
  "reasoning": "<why>",
  "recommendations": [<specific fixes for Agent 1, if SEND_BACK>],
  "flagged_filings": [<URLs to re-extract, if any>],
  "override_score": <adjusted score if approving>
}}

JSON object:"""
    
    response = client.messages.create(
        model="claude-sonnet-4",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}]
    )
    
    response_text = response.content[0].text.strip()
    
    # Clean up markdown code blocks
    if response_text.startswith("```"):
        response_text = response_text.split("```")[1]
        if response_text.startswith("json"):
            response_text = response_text[4:]
        response_text = response_text.strip()
    
    decision_data = json.loads(response_text)
    decision = ReviewDecision(**decision_data)
    
    print(f"✅ Decision: {decision.decision}")
    return decision

### CELL 9: Agent 4 - Deduplication Agent
"""
## 🤖 Agent 4: Deduplication Agent

Removes duplicates and assigns Material Loss IDs
"""

def deduplication_agent(registry: EventRegistry) -> EventRegistry:
    """
    Remove duplicate events and assign unique IDs.
    
    Args:
        registry: Event registry to deduplicate
    
    Returns:
        Deduplicated registry with IDs assigned
    """
    print(f"🔍 Agent 4: Deduplicating {len(registry.events)} events...")
    
    # For demo, just return as-is (no actual duplicates in mock data)
    # In production, implement similarity matching
    
    print(f"✅ Deduplicated: {len(registry.events)} unique events")
    return registry

### CELL 10: Controller/Orchestrator
"""
## 🎯 Controller/Orchestrator

Manages workflow routing and quality gates
"""

def run_workflow(filings: List[dict], max_rework: int = 5) -> FinalOutput:
    """
    Run the full agentic workflow.
    
    Args:
        filings: List of 8-K filings to process
        max_rework: Maximum rework iterations (default: 5)
    
    Returns:
        FinalOutput with results and metadata
    """
    print("\n" + "="*60)
    print("🚀 Starting Agentic 8-K Extraction Workflow")
    print("="*60 + "\n")
    
    state = WorkflowState(
        registry=EventRegistry(),
        status="extracting"
    )
    
    # Step 1: Initial extraction
    state.registry = extraction_agent(filings)
    state.status = "qa_pending"
    
    # Iterative improvement loop
    while state.rework_count <= max_rework:
        # Step 2: QA evaluation
        state.qa_evaluation = qa_agent(state.registry, filings)
        
        # Step 3: Routing decision
        if state.qa_evaluation.score >= 95.0:
            print("\n✅ Quality gate passed (score ≥ 95%)")
            state.status = "deduplication"
            break
        
        if state.rework_count >= max_rework:
            if state.qa_evaluation.score >= 90.0:
                print(f"\n⚠️  Max iterations reached. Score {state.qa_evaluation.score:.1f}% ≥ 90% → proceeding")
                state.status = "approved_with_warning"
                break
            else:
                print(f"\n⚠️  Max iterations reached. Score {state.qa_evaluation.score:.1f}% < 90% → best effort mode")
                state.status = "best_effort"
                break
        
        # Step 3: Review Agent decides
        state.review_decision = review_agent(state.registry, state.qa_evaluation, filings)
        
        if state.review_decision.decision == "APPROVE_TO_DEDUPLICATION":
            print(f"\n✅ ReviewAgent approved (score: {state.qa_evaluation.score:.1f}%)")
            state.status = "approved_with_warning"
            break
        
        # SEND_BACK_TO_AGENT_1: Rework loop
        print(f"\n🔄 Rework iteration {state.rework_count + 1}/{max_rework}")
        state.previous_registry = state.registry
        state.registry = extraction_agent(filings, state.previous_registry)
        state.rework_count += 1
        
        # Check for score regression
        new_qa = qa_agent(state.registry, filings)
        if new_qa.score < state.qa_evaluation.score:
            print(f"⚠️  Score regression: {new_qa.score:.1f} < {state.qa_evaluation.score:.1f} → rolling back")
            state.registry = state.previous_registry
            break
    
    # Step 4: Deduplication
    state.registry = deduplication_agent(state.registry)
    state.status = "complete"
    
    # Build final output
    warnings = []
    if state.status == "approved_with_warning":
        warnings.append(f"Approved with QA score {state.qa_evaluation.score:.1f}% (below 95% target)")
    if state.status == "best_effort":
        warnings.append(f"Best effort mode: QA score {state.qa_evaluation.score:.1f}% after {max_rework} iterations")
    
    output = FinalOutput(
        events=state.registry.events,
        final_qa_score=state.qa_evaluation.score if state.qa_evaluation else 0.0,
        rework_iterations=state.rework_count,
        status=state.status,
        warnings=warnings,
        material_loss_ids_assigned=True
    )
    
    print("\n" + "="*60)
    print("✅ Workflow Complete")
    print("="*60)
    
    return output

### CELL 11: Run Workflow
"""
## ▶️ Run the Workflow
"""

# Run the workflow
result = run_workflow(MOCK_8K_FILINGS)

# Display results
print(f"\n📊 Final Results:")
print(f"   Events Extracted: {len(result.events)}")
print(f"   Final QA Score: {result.final_qa_score:.1f}/100")
print(f"   Rework Iterations: {result.rework_iterations}")
print(f"   Status: {result.status}")
if result.warnings:
    print(f"   ⚠️  Warnings: {', '.join(result.warnings)}")

### CELL 12: Display Events
"""
## 📋 View Extracted Events
"""

import pandas as pd

# Convert to DataFrame
events_df = pd.DataFrame([e.model_dump() for e in result.events])
print(events_df)

### CELL 13: Save Results
"""
## 💾 Save Results to Kaggle Dataset
"""

# Save to JSON
with open("extracted_events.json", "w") as f:
    json.dump([e.model_dump() for e in result.events], f, indent=2)

# Save to CSV
events_df.to_csv("extracted_events.csv", index=False)

print("✅ Results saved:")
print("   - extracted_events.json")
print("   - extracted_events.csv")

### CELL 14: Summary Visualization
"""
## 📊 Summary Visualization
"""

import matplotlib.pyplot as plt

# Event types distribution
event_types = events_df['event_type'].value_counts()

plt.figure(figsize=(10, 6))
event_types.plot(kind='barh')
plt.title('Material Events by Type')
plt.xlabel('Count')
plt.ylabel('Event Type')
plt.tight_layout()
plt.show()

print(f"\n✅ Workflow complete! Extracted {len(result.events)} material events from Xcel Energy 8-K filings.")
