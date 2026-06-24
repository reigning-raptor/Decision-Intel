import re
import uuid
from datetime import datetime, timezone
from backend.models import Hypothesis

class ResearchSynthesizerAgent:
    """
    Agent 5 (Service): Research Synthesizer.
    Ingests unstructured decision/sector observation notes, identifies themes,
    and formulates structured hypotheses for testing.
    """

    # Keyword regex patterns for theme extraction
    THEME_PATTERNS = {
        "Sector Relative Performance": [r"\brelative performance\b", r"\brp\b", r"\brelative strength\b", r"\brs\b"],
        "Breakout Mechanics": [r"\bbreakouts?\b", r"\bbo\b"],
        "Stable Range Trading": [r"\branges?\b", r"\bcongestion\b"],
        "Moving Averages": [r"\bema\b", r"\bmoving average\b"],
        "Reversal Consolidation": [r"\bwedges?\b", r"\bthree push\b"]
    }

    @classmethod
    def synthesize_hypothesis(cls, observation: str) -> Hypothesis:
        """
        Parses observation text and returns a timezone-aware validated Hypothesis object.
        """
        obs_lower = observation.lower()

        # 1. Extract Theme using proper regex word boundary checks
        theme = "General Observation"
        for theme_name, regexes in cls.THEME_PATTERNS.items():
            if any(re.search(regex, obs_lower) for regex in regexes):
                theme = theme_name
                break

        # 2. Formulate Hypothesis statement
        hypothesis_text = f"If the market exhibits characteristics of {theme.lower()}, then decisions aligned with this pattern will show improved expectancy."
        
        # Specific phrasing logic
        if re.search(r"\bbreakouts?\b", obs_lower) and re.search(r"\bfails?\b", obs_lower):
            hypothesis_text = "First attempt breakouts of stable ranges fail the majority of the time, suggesting counter-breakout decisions are superior."
        elif re.search(r"\brelative performance\b", obs_lower) or re.search(r"\brp\b", obs_lower) or re.search(r"\brelative strength\b", obs_lower) or re.search(r"\brs\b", obs_lower):
            hypothesis_text = "Breakouts in strong performing sectors (RP > index) yield higher average R-multiples than broad benchmark averages."

        now_str = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

        return Hypothesis(
            id=f"hyp_{uuid.uuid4().hex[:8]}",
            observation=observation,
            theme=theme,
            hypothesis_text=hypothesis_text,
            status="Hypothesis",
            evidence_count=0,
            created_at=now_str,
            updated_at=now_str
        )
