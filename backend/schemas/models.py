from typing import Annotated, Optional, TypedDict

from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field


class HandoffMessage(BaseModel):
    """Explicit handoff every agent emits naming its successor node."""

    target_node: str
    reason: str
    payload: dict = Field(default_factory=dict)
    loop_depth: int = 0


class ResearchResult(BaseModel):
    summary: str = ""
    assumptions: dict = Field(default_factory=dict)
    sources: list[str] = Field(default_factory=list)
    snippets: list[str] = Field(default_factory=list)


class AnalysisResult(BaseModel):
    npv: Optional[float] = None
    irr: Optional[float] = None
    payback_years: Optional[float] = None
    co2_offset_tons: Optional[float] = None
    resilience_note: str = ""
    risks: list[dict] = Field(default_factory=list)
    finance: dict = Field(default_factory=dict)


class GapRequest(BaseModel):
    missing_facts: list[str] = Field(default_factory=list)
    note: str = ""


class AnalyzeRequest(BaseModel):
    query: str


class SolarState(TypedDict, total=False):
    query: str
    research_result: Optional[ResearchResult]
    analysis: Optional[AnalysisResult]
    gap_request: Optional[GapRequest]
    handoff: Optional[HandoffMessage]
    report: Optional[str]
    loop_depth: int
    messages: Annotated[list, add_messages]
