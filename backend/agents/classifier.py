import re
import uuid
import json
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from backend.models import TradeAnalysis, GeminiLogEntry
from backend.config import Config
from backend.storage import StorageEngine

class SetupClassifierAgent:
    """
    Agent 1: Pattern Classification Agent.
    Analyzes raw observation logs to classify decision patterns and market structure.
    Currently runs in Simulation Mode using keyword matching and heuristics.
    """

    # Keyword patterns for setup classification (ordered by matching priority)
    SETUP_PATTERNS = {
        "Reversal Compression": [r"reversal compression\b", r"wedge bear\b", r"wedge flag short\b", r"bear wedge\b"],
        "Consolidation Breakout": [r"consolidation breakout\b", r"consolidation\b", r"wedge bull\b", r"wedge flag\b", r"three-push\b", r"three pushes", r"wedge pullback"],
        "Momentum Entry - First": [r"momentum entry first\b", r"first momentum entry\b", r"\bh1\b", r"high 1\b", r"first high\b", r"first buy pullback"],
        "Momentum Continuation": [r"momentum continuation\b", r"momentum\b", r"\bh2\b", r"high 2\b", r"second high\b", r"second buy pullback"],
        "Momentum Entry - Third": [r"momentum entry third\b", r"third momentum entry\b", r"\bh3\b", r"third high\b"],
        "Momentum Entry - Fourth": [r"momentum entry fourth\b", r"fourth momentum entry\b", r"\bh4\b", r"fourth high\b"],
        "Reversal Entry - First": [r"reversal entry first\b", r"first reversal entry\b", r"\bl1\b", r"low 1\b", r"first low\b", r"first sell pullback"],
        "Trend Reversal": [r"trend reversal\b", r"\bl2\b", r"low 2\b", r"second low\b", r"second sell pullback"],
        "Reversal Entry - Third": [r"reversal entry third\b", r"third reversal entry\b", r"\bl3\b", r"third low\b"],
        "Reversal Entry - Fourth": [r"reversal entry fourth\b", r"fourth reversal entry\b", r"\bl4\b", r"fourth low\b"],
        "Support Confirmation Buy": [r"support confirmation buy\b", r"support test buy\b", r"resistance test buy\b"],
        "Support Confirmation": [r"support confirmation\b", r"support test\b", r"resistance test\b", r"bo test\b", r"prior high test", r"prior low test", r"test of resistance"],
        "Double Top": [r"double top", r"db top\b", r"dble top\b", r"doubletop\b"],
        "Double Bottom": [r"double bottom", r"db bottom\b", r"dble bottom\b", r"doublebottom\b"]
    }

    # Keyword patterns for market structures (ordered by matching priority)
    MARKET_STRUCTURE_PATTERNS = {
        "Strong Positive Trend": [r"strong positive\b", r"positive trend\b", r"strong bull\b", r"bull breakout\b", r"strong uptrend\b", r"bull spike\b", r"surging bull\b"],
        "Strong Negative Trend": [r"strong negative\b", r"negative trend\b", r"strong bear\b", r"bear breakout\b", r"strong downtrend\b", r"bear spike\b", r"panicked sell\b"],
        "Stable Range": [r"stable range\b", r"stable\b", r"trading range\b", r"range\b", r"sideways\b", r"bracket\b", r"chop\b", r"congestion\b", r"flat\b"],
        "Transitional Environment": [r"transitional environment\b", r"transitional\b", r"broad channel\b", r"channel\b", r"slanted range\b", r"broad bull channel\b", r"broad bear channel\b"]
    }

    # Keyword patterns for signal bars and triggers
    SIGNAL_PATTERNS = {
        "Support Bounce": [r"support bounce\b", r"ema bounce\b", r"ema touch\b", r"20 ema\b", r"moving average\b"],
        "Positive Signal": [r"positive signal\b", r"bull bar\b", r"bull signal\b", r"strong bull close\b", r"reversal bar\b"],
        "Negative Signal": [r"negative signal\b", r"bear bar\b", r"bear signal\b", r"strong bear close\b", r"reversal bar\b"],
        "Second Entry": [r"second entry\b", r"h2\b", r"l2\b", r"double top\b", r"double bottom\b"],
        "Breakout Bar": [r"breakout bar\b", r"spike bar\b", r"gap bar\b"]
    }

    # Strengths, weaknesses, and mistakes extraction dictionary
    DIAGNOSTIC_KEYWORDS = {
        "strengths": {
            "Waited for signal bar to close": [r"waited for close", r"bar closed", r"patience", r"disciplined"],
            "Perfect stop placement": [r"stop placement", r"stop below", r"stop above", r"correct stop"],
            "Target exit executed": [r"target hit", r"exit target", r"scaled out", r"rule followed"]
        },
        "weaknesses": {
            "Slight entry slippage": [r"slip", r"slippage", r"bad fill", r"late fill"],
            "Felt minor hesitation": [r"hesitated", r"hesitation", r"scared", r"nervous"],
            "Wide risk profile": [r"wide stop", r"large risk", r"large bar"]
        },
        "mistakes": {
            "Shorted strong positive trend breakout": [r"shorted positive\b", r"shorted bull", r"shorted breakout", r"faded trend", r"against trend"],
            "Faded strong negative breakout": [r"faded negative\b", r"bought bear", r"faded bear", r"caught falling knife"],
            "FOMO chaser entry": [r"fomo", r"chasing", r"chased", r"entered late"],
            "Premature profit exit": [r"exited early", r"took profit early", r"chickened out", r"early exit"]
        }
    }

    @classmethod
    def classify_trade(cls, journal_text: str, r_multiple: float, trade_id: Optional[str] = None) -> TradeAnalysis:
        """
        Ingests unstructured journal text and R-multiple and outputs a validated TradeAnalysis object.
        Calls Gemini API when SIMULATION_MODE is False and fallback to heuristics if it fails.
        """
        fallback_used = True
        fallback_reason = None
        raw_response = None
        parsed_output = None
        timestamp_str = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        model_name = Config.GEMINI_MODEL

        # Check if we should attempt live Gemini classification
        if not Config.SIMULATION_MODE and Config.GEMINI_API_KEY:
            try:
                import google.generativeai as genai
                genai.configure(api_key=Config.GEMINI_API_KEY)
                
                # Detailed instruction prompt for structured response
                prompt = f"""
                You are a professional decision intelligence coach specializing in generic decision intelligence patterns.
                Analyze the following observation log entry and classify the decision.
                
                Observation text: "{journal_text}"
                Achieved R-multiple: {r_multiple}
                
                You must respond with a single valid JSON object containing exactly the following keys:
                 - "setup_type": Must be one of the following decision patterns:
                  "Reversal Compression", "Consolidation Breakout", "Momentum Entry - First", "Momentum Continuation", "Momentum Entry - Third", "Momentum Entry - Fourth", "Reversal Entry - First", "Trend Reversal", "Reversal Entry - Third", "Reversal Entry - Fourth", "Support Confirmation Buy", "Support Confirmation", "Double Top", "Double Bottom", or "Unknown Setup".
                - "market_structure": Must be one of the following:
                  "Strong Positive Trend", "Strong Negative Trend", "Stable Range", "Transitional Environment", or "Unknown Structure".
                - "setup_signals": A list of decision signals. Supported examples: "Support Bounce", "Positive Signal", "Negative Signal", "Second Entry", "Breakout Bar", "Standard Signal Bar".
                - "is_win": Boolean. Set to true if the r_multiple is greater than 0.
                - "execution_r_multiple": Float. Set to {r_multiple}.
                - "strengths": A list of strings identifying execution strengths (e.g. "Waited for signal bar to close", "Perfect stop placement", "Target exit executed").
                - "weaknesses": A list of strings identifying execution weaknesses (e.g. "Slight entry slippage", "Felt minor hesitation", "Wide risk profile").
                - "mistakes": A list of strings identifying execution mistakes (e.g. "Shorted strong positive trend breakout", "Faded strong negative breakout", "FOMO chaser entry", "Premature profit exit"). If none, return an empty list [].
                - "lessons_learned": A list of actionable lessons.
                - "confidence_score": Float. A confidence score between 0.0 and 100.0. Start at 75.0, add 5.0 for each strength, subtract 10.0 for each weakness, and subtract 15.0 for each mistake.
                
                Do not include any markdown styling like ```json or any other text before or after the JSON object.
                """
                
                model = genai.GenerativeModel(model_name)
                response = model.generate_content(
                    prompt,
                    generation_config={"response_mime_type": "application/json"}
                )
                
                raw_response = response.text
                
                # Parse JSON response
                parsed_data = json.loads(raw_response)
                
                # Inject guaranteed properties
                parsed_data["trade_id"] = trade_id or f"trade_{uuid.uuid4().hex[:8]}"
                parsed_data["execution_r_multiple"] = float(r_multiple)
                parsed_data["is_win"] = r_multiple > 0.0
                
                # Validate with Pydantic model
                analysis = TradeAnalysis.model_validate(parsed_data)
                
                # Success
                fallback_used = False
                parsed_output = analysis.model_dump()
                
                # Log successful attempt
                cls._log_gemini_attempt(
                    timestamp=timestamp_str,
                    journal_text=journal_text,
                    model_used=model_name,
                    raw_response=raw_response,
                    parsed_output=parsed_output,
                    fallback_used=fallback_used,
                    fallback_reason=fallback_reason
                )
                
                return analysis
                
            except Exception as e:
                fallback_reason = str(e)
                import sys
                print(f"Warning: Gemini classification failed, falling back to heuristics: {e}", file=sys.stderr)
        else:
            if not Config.SIMULATION_MODE and not Config.GEMINI_API_KEY:
                fallback_reason = "SIMULATION_MODE is False but GEMINI_API_KEY is not configured."
            else:
                fallback_reason = "SIMULATION_MODE is enabled."

        # Run heuristics as fallback
        analysis = cls._classify_heuristics(journal_text, r_multiple, trade_id)
        
        # Log attempt if Gemini was the active target mode
        if not Config.SIMULATION_MODE:
            cls._log_gemini_attempt(
                timestamp=timestamp_str,
                journal_text=journal_text,
                model_used=model_name,
                raw_response=raw_response,
                parsed_output=None,
                fallback_used=True,
                fallback_reason=fallback_reason
            )
            
        return analysis

    @classmethod
    def _log_gemini_attempt(
        cls, 
        timestamp: str, 
        journal_text: str, 
        model_used: str, 
        raw_response: Optional[str], 
        parsed_output: Optional[Dict[str, Any]], 
        fallback_used: bool, 
        fallback_reason: Optional[str]
    ) -> None:
        """Saves a new Gemini audit log entry to gemini_logs.json."""
        try:
            log_entry = GeminiLogEntry(
                timestamp=timestamp,
                journal_text=journal_text,
                model_used=model_used,
                raw_response=raw_response,
                parsed_output=parsed_output,
                fallback_used=fallback_used,
                fallback_reason=fallback_reason
            )
            logs = StorageEngine.load_gemini_logs()
            logs.append(log_entry.model_dump())
            StorageEngine.save_gemini_logs(logs)
        except Exception as e:
            import sys
            print(f"Warning: Failed to write Gemini log entry: {e}", file=sys.stderr)

    @classmethod
    def _classify_heuristics(cls, journal_text: str, r_multiple: float, trade_id: Optional[str] = None) -> TradeAnalysis:
        """
        Runs the local heuristic regex classifier.
        """
        text_lower = journal_text.lower()
        
        # 1. Classify Setup Type
        setup_type = "Unknown Setup"
        for setup, regexes in cls.SETUP_PATTERNS.items():
            if any(re.search(regex, text_lower) for regex in regexes):
                setup_type = setup
                break
        
        # 2. Classify Market Structure
        market_structure = "Unknown Structure" # Default fallback
        for structure, regexes in cls.MARKET_STRUCTURE_PATTERNS.items():
            if any(re.search(regex, text_lower) for regex in regexes):
                market_structure = structure
                break
 
        # 3. Extract setup signals
        signals = []
        for signal_name, regexes in cls.SIGNAL_PATTERNS.items():
            if any(re.search(regex, text_lower) for regex in regexes):
                signals.append(signal_name)
 
        # 4. Extract Strengths, Weaknesses, and Mistakes
        strengths = []
        for strength_name, regexes in cls.DIAGNOSTIC_KEYWORDS["strengths"].items():
            if any(re.search(regex, text_lower) for regex in regexes):
                strengths.append(strength_name)
        if not strengths:
            strengths.append("Waited for signal bar to close")  # Default positive execution note
 
        weaknesses = []
        for weakness_name, regexes in cls.DIAGNOSTIC_KEYWORDS["weaknesses"].items():
            if any(re.search(regex, text_lower) for regex in regexes):
                weaknesses.append(weakness_name)
 
        mistakes = []
        for mistake_name, regexes in cls.DIAGNOSTIC_KEYWORDS["mistakes"].items():
            if any(re.search(regex, text_lower) for regex in regexes):
                mistakes.append(mistake_name)
        
        # 5. Determine Win State
        is_win = r_multiple > 0.0
 
        # 6. Calculate Confidence Heuristic
        # Starts at 75, adds 10 per strength, subtracts 10 per weakness, subtracts 15 per mistake
        confidence = 75.0
        confidence += len(strengths) * 5.0
        confidence -= len(weaknesses) * 10.0
        confidence -= len(mistakes) * 15.0
        confidence = max(0.0, min(100.0, confidence))
 
        # 7. Generate default lessons learned
        lessons = []
        if is_win:
            lessons.append(f"Followed plan on {setup_type} setup in {market_structure} structure.")
        else:
            if mistakes:
                lessons.append(f"Avoid mistake: {mistakes[0]} on future {setup_type} entries.")
            else:
                lessons.append(f"Loss was within statistical expectations for a standard {setup_type}.")
 
        return TradeAnalysis(
            trade_id=trade_id or f"trade_{uuid.uuid4().hex[:8]}",
            setup_type=setup_type,
            market_structure=market_structure,
            setup_signals=signals or ["Standard Signal Bar"],
            execution_r_multiple=r_multiple,
            is_win=is_win,
            strengths=strengths,
            weaknesses=weaknesses,
            mistakes=mistakes or [],
            lessons_learned=lessons,
            confidence_score=confidence
        )
