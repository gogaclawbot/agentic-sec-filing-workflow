"""
Data schemas for the agentic 8-K event extraction workflow.

All state and message types are defined here using Pydantic for type safety.
"""

from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from datetime import datetime


class Event(BaseModel):
    """A single material event extracted from an 8-K filing."""
    
    filing_date: str = Field(description="Date of the 8-K filing (YYYY-MM-DD)")
    event_type: str = Field(description="Type of material event (e.g., 'Material Impairment', 'Entry into Agreement')")
    description: str = Field(description="Detailed description of the event")
    impact: Optional[str] = Field(None, description="Estimated financial or operational impact")
    source_filing_url: str = Field(description="URL to the original 8-K filing")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Extraction confidence score")


class EventRegistry(BaseModel):
    """Collection of events extracted from 8-K filings."""
    
    events: List[Event] = Field(default_factory=list)
    extraction_iteration: int = Field(default=1, description="Which iteration of extraction this is")
    total_filings_processed: int = Field(default=0)
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class QAEvaluation(BaseModel):
    """Quality assessment of an event registry."""
    
    score: float = Field(ge=0.0, le=100.0, description="Completeness score (0-100)")
    issues: List[str] = Field(default_factory=list, description="Specific problems identified")
    completeness_assessment: str = Field(description="Overall evaluation narrative")
    missing_event_types: Optional[List[str]] = Field(None, description="Types of events that appear to be missing")


class ReviewDecision(BaseModel):
    """ReviewAgent's decision on whether to rework or approve."""
    
    decision: Literal["SEND_BACK_TO_AGENT_1", "APPROVE_TO_DEDUPLICATION"] = Field(
        description="Routing decision"
    )
    reasoning: str = Field(description="Why this decision was made")
    recommendations: Optional[List[str]] = Field(
        None, 
        description="Specific recommendations for Agent 1 (only if SEND_BACK)"
    )
    flagged_filings: Optional[List[str]] = Field(
        None, 
        description="URLs of 8-K filings that need re-extraction"
    )
    override_score: Optional[float] = Field(
        None, 
        ge=0.0, 
        le=100.0,
        description="Adjusted score if approving (optional)"
    )


class WorkflowState(BaseModel):
    """Current state of the workflow execution."""
    
    registry: EventRegistry
    previous_registry: Optional[EventRegistry] = Field(
        None, 
        description="Previous iteration's registry (for rollback)"
    )
    qa_evaluation: Optional[QAEvaluation] = None
    review_decision: Optional[ReviewDecision] = None
    rework_count: int = Field(default=0, ge=0, le=5)
    status: Literal[
        "extracting",
        "qa_pending", 
        "reviewing",
        "rework",
        "deduplication",
        "complete",
        "approved_with_warning",
        "best_effort"
    ] = Field(default="extracting")


class FinalOutput(BaseModel):
    """Final workflow output with metadata."""
    
    events: List[Event]
    final_qa_score: float
    rework_iterations: int
    status: str
    warnings: List[str] = Field(default_factory=list)
    material_loss_ids_assigned: bool = Field(default=False)
