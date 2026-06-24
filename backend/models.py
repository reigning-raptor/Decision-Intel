from pydantic import BaseModel, Field, field_validator
from typing import List, Dict, Optional, Literal, Any
from datetime import datetime, timezone

class TradeAnalysis(BaseModel):
    trade_id: str = Field(
        ..., 
        description="Unique identifier for the observation log entry.",
        json_schema_extra={"example": "trade_20260623_01"}
    )
    setup_type: str = Field(
        ..., 
        description="Decision Intelligence setup pattern type (e.g. Momentum Continuation, Consolidation Breakout, Support Confirmation).",
        json_schema_extra={"example": "Momentum Continuation"}
    )
    market_structure: str = Field(
        ..., 
        description="Market structure context (e.g. Strong Positive Trend, Stable Range, Transitional Environment).",
        json_schema_extra={"example": "Strong Positive Trend"}
    )
    setup_signals: List[str] = Field(
        default=[], 
        description="Specific technical signals observed (e.g. Positive Signal, Support Bounce, Second Entry).",
        json_schema_extra={"example": ["Positive Signal", "Support Bounce", "Second Entry"]}
    )
    execution_r_multiple: float = Field(
        ..., 
        description="Risk-to-reward ratio achieved. Positive for wins, negative for losses.",
        json_schema_extra={"example": 2.5}
    )
    is_win: bool = Field(
        ..., 
        description="True if the trade resulted in a net gain, False otherwise.",
        json_schema_extra={"example": True}
    )
    strengths: List[str] = Field(
        default=[], 
        description="List of positive trade execution aspects.",
        json_schema_extra={"example": ["Waited for signal bar to close", "Perfect stop placement"]}
    )
    weaknesses: List[str] = Field(
        default=[], 
        description="List of negative trade execution aspects.",
        json_schema_extra={"example": ["Slight entry slip"]}
    )
    mistakes: List[str] = Field(
        default=[], 
        description="List of specific execution errors or psychological mistakes.",
        json_schema_extra={"example": ["None"]}
    )
    lessons_learned: List[str] = Field(
        default=[], 
        description="Actionable lessons derived from the trade.",
        json_schema_extra={"example": ["Always favor momentum continuations in a strong positive trend"]}
    )
    confidence_score: float = Field(
        ..., 
        description="Confidence score for this specific setup instance (0 to 100).",
        json_schema_extra={"example": 85.0}
    )

    @field_validator("confidence_score")
    @classmethod
    def validate_confidence(cls, v: float) -> float:
        if not (0.0 <= v <= 100.0):
            raise ValueError("confidence_score must be between 0.0 and 100.0")
        return v


class DiscoveredPattern(BaseModel):
    pattern_name: str = Field(
        ..., 
        description="Name of the setup or mistake pattern discovered.",
        json_schema_extra={"example": "Momentum Continuation"}
    )
    pattern_category: Literal["Setup", "Mistake"] = Field(
        ..., 
        description="Category of the pattern (either Setup or Mistake).",
        json_schema_extra={"example": "Setup"}
    )
    occurrences: int = Field(
        ..., 
        description="Number of times this pattern has been logged in history.",
        json_schema_extra={"example": 5}
    )
    win_rate: float = Field(
        ..., 
        description="Win rate for this pattern as a decimal value between 0.0 and 1.0.",
        json_schema_extra={"example": 0.80}
    )
    average_win_r: float = Field(
        ..., 
        description="Average R-multiple achieved on winning trades of this pattern.",
        json_schema_extra={"example": 2.2}
    )
    average_loss_r: float = Field(
        ..., 
        description="Average R-multiple lost on losing trades of this pattern (positive float).",
        json_schema_extra={"example": 1.0}
    )
    expectancy: float = Field(
        ..., 
        description="Calculated trading expectancy: (Win Rate * Avg Win R) - ((1 - Win Rate) * Avg Loss R).",
        json_schema_extra={"example": 1.56}
    )
    impact_type: Literal["Profitable", "Unprofitable"] = Field(
        ..., 
        description="Categorization of the pattern based on expectancy.",
        json_schema_extra={"example": "Profitable"}
    )

    @field_validator("win_rate")
    @classmethod
    def validate_win_rate(cls, v: float) -> float:
        if not (0.0 <= v <= 1.0):
            raise ValueError("win_rate must be between 0.0 and 1.0")
        return v

    @field_validator("average_loss_r")
    @classmethod
    def validate_loss_r(cls, v: float) -> float:
        if v < 0.0:
            raise ValueError("average_loss_r must be represented as a non-negative float")
        return v


class PlaybookMetrics(BaseModel):
    occurrence_count: int = Field(
        ..., 
        description="Number of observed trades utilizing this setup.",
        json_schema_extra={"example": 5}
    )
    win_rate: float = Field(
        ..., 
        description="Win rate decimal (0.0 to 1.0).",
        json_schema_extra={"example": 0.80}
    )
    average_win_r: float = Field(
        ..., 
        description="Average R-multiple for winning trades.",
        json_schema_extra={"example": 2.2}
    )
    average_loss_r: float = Field(
        ..., 
        description="Average R-multiple for losing trades.",
        json_schema_extra={"example": 1.0}
    )
    expectancy: float = Field(
        ..., 
        description="Expectancy score of the ruleset.",
        json_schema_extra={"example": 1.56}
    )
    confidence_score: float = Field(
        ..., 
        description="Calculated rule confidence score (0 to 100).",
        json_schema_extra={"example": 82.5}
    )
    confidence_level: Literal["Low", "Medium", "High", "Very High"] = Field(
        ..., 
        description="Descriptive confidence level derived from metrics.",
        json_schema_extra={"example": "Very High"}
    )
    last_observed_date: str = Field(
        ..., 
        description="ISO timestamp of the last trade observed for this setup.",
        json_schema_extra={"example": "2026-06-23T22:40:00Z"}
    )

    @field_validator("win_rate")
    @classmethod
    def validate_win_rate(cls, v: float) -> float:
        if not (0.0 <= v <= 1.0):
            raise ValueError("win_rate must be between 0.0 and 1.0")
        return v


class PlaybookEntry(BaseModel):
    setup_name: str = Field(
        ..., 
        description="Formal name of the setup.",
        json_schema_extra={"example": "Momentum Continuation"}
    )
    description: str = Field(
        ..., 
        description="Functional description of the setup pattern.",
        json_schema_extra={"example": "A second attempt to enter in the direction of a positive trend."}
    )
    status: Literal["Draft", "Candidate", "Verified"] = Field(
        default="Draft", 
        description="Ruleset status based on threshold validation.",
        json_schema_extra={"example": "Verified"}
    )
    market_conditions: List[str] = Field(
        default=[], 
        description="Target market conditions (e.g. Positive Trend, Above Support).",
        json_schema_extra={"example": ["Strong Positive Trend", "Market trading above Support"]}
    )
    entry_rules: List[str] = Field(
        default=[], 
        description="Precise technical entry criteria.",
        json_schema_extra={"example": ["Wait for a minor consolidation forming two legs", "Place entry order above signal high"]}
    )
    exit_rules: List[str] = Field(
        default=[], 
        description="Precise profit target exit criteria.",
        json_schema_extra={"example": ["Exit at profit target or on a strong negative reversal signal"]}
    )
    risk_management_rules: List[str] = Field(
        default=[], 
        description="Risk rules, stop loss guidelines, and sizing.",
        json_schema_extra={"example": ["Stop loss goes below signal low", "Reduce size if variance is unusually high"]}
    )
    examples: List[str] = Field(
        default=[], 
        description="List of trade IDs that serve as historical evidence.",
        json_schema_extra={"example": ["trade_20260623_01", "trade_20260623_02"]}
    )
    metrics: PlaybookMetrics = Field(
        ..., 
        description="Performance metrics gathered across historical evidence trades."
    )


class PlaybookUpdate(BaseModel):
    version: str = Field(
        ..., 
        description="Version identifier (e.g., v1.0.0, v1.1.0).",
        json_schema_extra={"example": "v1.1.0"}
    )
    changes: List[str] = Field(
        ..., 
        description="Bullet list of rule/status changes implemented in this version.",
        json_schema_extra={"example": ["Promoted Momentum Continuation to Verified", "Added risk rule to reduce position size on large bars"]}
    )
    rationale: str = Field(
        ..., 
        description="Why these rules were updated or promoted.",
        json_schema_extra={"example": "Momentum Continuation pattern met positive expectancy threshold over 5 observed cases."}
    )
    supporting_evidence: str = Field(
        ..., 
        description="Summary of supporting trade outcomes or research notes.",
        json_schema_extra={"example": "5 trades logged: 4 wins, 1 loss. Average Win R: 2.2, Average Loss R: 1.0. Expectancy: 1.56."}
    )
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        description="ISO UTC timestamp of when the knowledge base version was created.",
        json_schema_extra={"example": "2026-06-23T22:30:00Z"}
    )


class Hypothesis(BaseModel):
    id: str = Field(
        ..., 
        description="Unique identifier for the hypothesis.",
        json_schema_extra={"example": "hyp_20260623_01"}
    )
    observation: str = Field(
        ..., 
        description="Raw market observation that generated this hypothesis.",
        json_schema_extra={"example": "Defense sector RS is strongly positive during index pullbacks."}
    )
    theme: str = Field(
        ..., 
        description="Key market theme/concept identified (e.g. Sector RS, Failed Breakouts).",
        json_schema_extra={"example": "Relative Strength"}
    )
    hypothesis_text: str = Field(
        ..., 
        description="Calculated hypothesis statement being tested.",
        json_schema_extra={"example": "Breakout trades have higher win rates when the sector has a higher relative strength index than SPY."}
    )
    status: Literal["Hypothesis", "Candidate", "Verified"] = Field(
        default="Hypothesis", 
        description="Status of the hypothesis in the knowledge evolution lifecycle.",
        json_schema_extra={"example": "Hypothesis"}
    )
    evidence_count: int = Field(
        default=0, 
        description="Number of matching trades logged to support or refute this hypothesis.",
        json_schema_extra={"example": 2}
    )
    created_at: str = Field(
        ..., 
        description="ISO timestamp of when the hypothesis was created.",
        json_schema_extra={"example": "2026-06-23T22:45:00Z"}
    )
    updated_at: str = Field(
        ..., 
        description="ISO timestamp of the last update to this hypothesis.",
        json_schema_extra={"example": "2026-06-23T22:45:00Z"}
    )


class GeminiLogEntry(BaseModel):
    timestamp: str = Field(..., description="ISO timestamp of the attempt.")
    journal_text: str = Field(..., description="Raw observation log text.")
    model_used: str = Field(..., description="The Gemini model used.")
    raw_response: Optional[str] = Field(None, description="Raw text response returned by Gemini.")
    parsed_output: Optional[Dict[str, Any]] = Field(None, description="Parsed TradeAnalysis dict if successful.")
    fallback_used: bool = Field(..., description="True if the heuristic classification fallback was triggered.")
    fallback_reason: Optional[str] = Field(None, description="Reason for the fallback (if any).")

