import os
import json
import time
import threading
from pathlib import Path
from typing import List, Dict, Any
from backend.config import Config
from backend.models import (
    TradeAnalysis, DiscoveredPattern, PlaybookEntry, 
    PlaybookUpdate, Hypothesis, PlaybookMetrics
)

# Threading Lock to prevent write collisions across parallel requests
_storage_lock = threading.Lock()

class StorageEngine:
    """
    Thread-safe local JSON file storage engine.
    Automatically creates data files and populates them with Decision Intelligence demo data.
    """

    @staticmethod
    def _read_file(filename: str) -> List[Dict[str, Any]]:
        """Reads raw JSON list from a file, returning empty list if file is empty or corrupted."""
        filepath = Config.get_data_filepath(filename)
        if not filepath.exists() or filepath.stat().st_size == 0:
            return []
        
        with _storage_lock:
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError as e:
                import sys
                print(f"Warning: JSONDecodeError reading {filename}. File may be corrupted. Error: {e}", file=sys.stderr)
                return []

    @staticmethod
    def _write_file(filename: str, data: List[Dict[str, Any]]) -> None:
        """Writes raw JSON list to a file thread-safely and atomically."""
        filepath = Config.get_data_filepath(filename)
        temp_path = filepath.with_suffix(".tmp")
        with _storage_lock:
            try:
                # Ensure parent directory exists
                filepath.parent.mkdir(parents=True, exist_ok=True)
                with open(temp_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=4, ensure_ascii=False)
                    f.flush()
                    os.fsync(f.fileno())
                
                # Retry loop for os.replace to handle transient Windows filesystem locks
                max_retries = 10
                for attempt in range(max_retries):
                    try:
                        os.replace(temp_path, filepath)
                        break
                    except OSError as replace_err:
                        if attempt == max_retries - 1:
                            raise replace_err
                        time.sleep(0.01)  # Sleep 10ms
            except Exception as e:
                if temp_path.exists():
                    try:
                        temp_path.unlink()
                    except Exception:
                        pass
                raise e

    # ==========================================
    # Model Ingestion Helpers (Read / Write)
    # ==========================================

    @classmethod
    def load_trades(cls) -> List[TradeAnalysis]:
        data = cls._read_file("trades.json")
        return [TradeAnalysis.model_validate(item) for item in data]

    @classmethod
    def save_trades(cls, trades: List[TradeAnalysis]) -> None:
        data = [trade.model_dump() for trade in trades]
        cls._write_file("trades.json", data)

    @classmethod
    def load_patterns(cls) -> List[DiscoveredPattern]:
        data = cls._read_file("patterns.json")
        return [DiscoveredPattern.model_validate(item) for item in data]

    @classmethod
    def save_patterns(cls, patterns: List[DiscoveredPattern]) -> None:
        data = [pattern.model_dump() for pattern in patterns]
        cls._write_file("patterns.json", data)

    @classmethod
    def load_playbook(cls) -> List[PlaybookEntry]:
        data = cls._read_file("playbook.json")
        return [PlaybookEntry.model_validate(item) for item in data]

    @classmethod
    def save_playbook(cls, playbook: List[PlaybookEntry]) -> None:
        data = [entry.model_dump() for entry in playbook]
        cls._write_file("playbook.json", data)

    @classmethod
    def load_evolution(cls) -> List[PlaybookUpdate]:
        data = cls._read_file("evolution.json")
        return [PlaybookUpdate.model_validate(item) for item in data]

    @classmethod
    def save_evolution(cls, evolution: List[PlaybookUpdate]) -> None:
        data = [update.model_dump() for update in evolution]
        cls._write_file("evolution.json", data)

    @classmethod
    def load_hypotheses(cls) -> List[Hypothesis]:
        data = cls._read_file("hypotheses.json")
        return [Hypothesis.model_validate(item) for item in data]

    @classmethod
    def save_hypotheses(cls, hypotheses: List[Hypothesis]) -> None:
        data = [hyp.model_dump() for hyp in hypotheses]
        cls._write_file("hypotheses.json", data)

    @classmethod
    def load_gemini_logs(cls) -> List[Dict[str, Any]]:
        return cls._read_file("gemini_logs.json")

    @classmethod
    def save_gemini_logs(cls, logs: List[Dict[str, Any]]) -> None:
        cls._write_file("gemini_logs.json", logs)

    # ==========================================
    # Database Initialization & Demo Data Seed
    # ==========================================

    @classmethod
    def initialize_database(cls, force_clear: bool = False) -> None:
        """
        Initializes the JSON storage. 
        If force_clear is True, or if the files are missing, seeds realistic Decision Intelligence demo data.
        """
        if force_clear:
            cls.save_trades(cls._get_demo_trades())
            cls.save_patterns(cls._get_demo_patterns())
            cls.save_playbook(cls._get_demo_playbook())
            cls.save_evolution(cls._get_demo_evolution())
            cls.save_hypotheses(cls._get_demo_hypotheses())
            
            # Delete gemini_logs.json if it exists to satisfy E2E tests
            gemini_logs_file = Config.get_data_filepath("gemini_logs.json")
            if gemini_logs_file.exists():
                max_retries = 10
                for attempt in range(max_retries):
                    try:
                        gemini_logs_file.unlink()
                        break
                    except OSError as unlink_err:
                        if attempt == max_retries - 1:
                            # Fallback if unlinking fails
                            cls.save_gemini_logs([])
                        else:
                            time.sleep(0.01)
            return

        # Seed Trades
        trades_file = Config.get_data_filepath("trades.json")
        if not trades_file.exists() or trades_file.stat().st_size == 0:
            cls.save_trades(cls._get_demo_trades())

        # Seed Patterns
        patterns_file = Config.get_data_filepath("patterns.json")
        if not patterns_file.exists() or patterns_file.stat().st_size == 0:
            cls.save_patterns(cls._get_demo_patterns())

        # Seed Playbook
        playbook_file = Config.get_data_filepath("playbook.json")
        if not playbook_file.exists() or playbook_file.stat().st_size == 0:
            cls.save_playbook(cls._get_demo_playbook())

        # Seed Evolution
        evolution_file = Config.get_data_filepath("evolution.json")
        if not evolution_file.exists() or evolution_file.stat().st_size == 0:
            cls.save_evolution(cls._get_demo_evolution())

        # Seed Hypotheses
        hypotheses_file = Config.get_data_filepath("hypotheses.json")
        if not hypotheses_file.exists() or hypotheses_file.stat().st_size == 0:
            cls.save_hypotheses(cls._get_demo_hypotheses())

    @staticmethod
    def _get_demo_trades() -> List[TradeAnalysis]:
        return [
            # 5 Trades for Momentum Continuation (Verified)
            TradeAnalysis(
                trade_id="trade_01",
                setup_type="Momentum Continuation",
                market_structure="Strong Positive Trend",
                setup_signals=["Positive Signal", "Support Bounce", "Second Entry"],
                execution_r_multiple=2.0,
                is_win=True,
                strengths=["Excellent patience waiting for the second leg", "Placed stop strictly below signal level"],
                weaknesses=[],
                mistakes=[],
                lessons_learned=["Momentum continuation setups have high follow-through in strong trends"],
                confidence_score=90.0
            ),
            TradeAnalysis(
                trade_id="trade_02",
                setup_type="Momentum Continuation",
                market_structure="Strong Positive Trend",
                setup_signals=["Support Bounce", "Positive Signal Bar"],
                execution_r_multiple=2.5,
                is_win=True,
                strengths=["Entered on signal high", "Kept stop wide"],
                weaknesses=[],
                mistakes=[],
                lessons_learned=["Support acts as strong dynamic structure during positive trends"],
                confidence_score=92.0
            ),
            TradeAnalysis(
                trade_id="trade_03",
                setup_type="Momentum Continuation",
                market_structure="Transitional Environment",
                setup_signals=["Support Touch"],
                execution_r_multiple=-1.0,
                is_win=False,
                strengths=["Followed rules"],
                weaknesses=["Entered on weak signal bar"],
                mistakes=["None"],
                lessons_learned=["Avoid momentum continuation setups if signal has a large tail against trend"],
                confidence_score=65.0
            ),
            TradeAnalysis(
                trade_id="trade_04",
                setup_type="Momentum Continuation",
                market_structure="Strong Positive Trend",
                setup_signals=["Support Bounce", "Second Entry"],
                execution_r_multiple=1.5,
                is_win=True,
                strengths=["Great execution on close of signal bar"],
                weaknesses=[],
                mistakes=[],
                lessons_learned=["Consistent execution brings consistent statistics"],
                confidence_score=88.0
            ),
            TradeAnalysis(
                trade_id="trade_05",
                setup_type="Momentum Continuation",
                market_structure="Strong Positive Trend",
                setup_signals=["Support Bounce"],
                execution_r_multiple=2.0,
                is_win=True,
                strengths=["Held target to 2R"],
                weaknesses=[],
                mistakes=[],
                lessons_learned=["Letting winning continuations run builds expectancy"],
                confidence_score=90.0
            ),
            # 3 Trades for Trend Reversal (Candidate)
            TradeAnalysis(
                trade_id="trade_06",
                setup_type="Trend Reversal",
                market_structure="Stable Range",
                setup_signals=["Second Entry Short", "Resistance Touch"],
                execution_r_multiple=1.8,
                is_win=True,
                strengths=["Identified stable range correctly"],
                weaknesses=[],
                mistakes=[],
                lessons_learned=["Trend reversals work best near the top of stable ranges"],
                confidence_score=78.0
            ),
            TradeAnalysis(
                trade_id="trade_07",
                setup_type="Trend Reversal",
                market_structure="Stable Range",
                setup_signals=["Double Top Flag", "Resistance Touch"],
                execution_r_multiple=1.5,
                is_win=True,
                strengths=["Great patient execution at range high"],
                weaknesses=[],
                mistakes=[],
                lessons_learned=["Wait for double top confirmation before counter-trend entry in ranges"],
                confidence_score=80.0
            ),
            TradeAnalysis(
                trade_id="trade_08",
                setup_type="Trend Reversal",
                market_structure="Strong Positive Trend",
                setup_signals=["Second Entry Short"],
                execution_r_multiple=-1.2,
                is_win=False,
                strengths=["Rules followed for entry"],
                weaknesses=["Entered against a strong positive breakout"],
                mistakes=["Shorted strong positive trend breakout"],
                lessons_learned=["Never enter trend reversals in a strong positive trend; wait for stable range transition"],
                confidence_score=45.0
            ),
            # 1 Trade for Consolidation Breakout (Draft)
            TradeAnalysis(
                trade_id="trade_09",
                setup_type="Consolidation Breakout",
                market_structure="Transitional Environment",
                setup_signals=["Three push correction", "Positive Reversal Bar"],
                execution_r_multiple=3.0,
                is_win=True,
                strengths=["Caught a massive reversal at consolidation support"],
                weaknesses=[],
                mistakes=[],
                lessons_learned=["Consolidation breakouts offer outstanding risk-reward multiples"],
                confidence_score=82.0
            ),
            # 1 Trade for Support Confirmation (Draft)
            TradeAnalysis(
                trade_id="trade_10",
                setup_type="Support Confirmation",
                market_structure="Stable Range",
                setup_signals=["Prior High Test", "Negative reversal bar"],
                execution_r_multiple=1.2,
                is_win=True,
                strengths=["Entered exactly at support confirmation point"],
                weaknesses=[],
                mistakes=[],
                lessons_learned=["Support confirmations are reliable setups with tight stop options"],
                confidence_score=75.0
            )
        ]

    @staticmethod
    def _get_demo_patterns() -> List[DiscoveredPattern]:
        return [
            DiscoveredPattern(
                pattern_name="Momentum Continuation",
                pattern_category="Setup",
                occurrences=5,
                win_rate=0.80,
                average_win_r=2.0,
                average_loss_r=1.0,
                expectancy=1.40,
                impact_type="Profitable"
            ),
            DiscoveredPattern(
                pattern_name="Trend Reversal",
                pattern_category="Setup",
                occurrences=3,
                win_rate=0.67,
                average_win_r=1.65,
                average_loss_r=1.2,
                expectancy=0.71,
                impact_type="Profitable"
            ),
            DiscoveredPattern(
                pattern_name="Shorted strong positive trend breakout",
                pattern_category="Mistake",
                occurrences=1,
                win_rate=0.0,
                average_win_r=0.0,
                average_loss_r=1.2,
                expectancy=-1.20,
                impact_type="Unprofitable"
            )
        ]

    @staticmethod
    def _get_demo_playbook() -> List[PlaybookEntry]:
        return [
            # 1 Verified Setup
            PlaybookEntry(
                setup_name="Momentum Continuation",
                description="A second attempt to enter in the direction of a positive trend. Statistically represents high probability institutional re-entry.",
                status="Verified",
                market_conditions=["Strong Positive Trend", "Price trading above Support", "Clearly defined higher highs and higher lows"],
                entry_rules=[
                    "Wait for a consolidation to form two distinct legs down.",
                    "Place an entry order above the high of the signal that completes the consolidation."
                ],
                exit_rules=[
                    "Take profit at 2R target.",
                    "Exit immediately if a strong negative signal closes against the position."
                ],
                risk_management_rules=[
                    "Place stop loss below the signal low.",
                    "Reduce risk sizing by 50% if the signal bar is exceptionally large."
                ],
                examples=["trade_01", "trade_02", "trade_04", "trade_05"],
                metrics=PlaybookMetrics(
                    occurrence_count=5,
                    win_rate=0.80,
                    average_win_r=2.0,
                    average_loss_r=1.0,
                    expectancy=1.40,
                    confidence_score=88.0,
                    confidence_level="Very High",
                    last_observed_date="2026-06-23T22:30:00Z"
                )
            ),
            # 1 Candidate Setup
            PlaybookEntry(
                setup_name="Trend Reversal",
                description="A second attempt to short a pullback during a negative trend or at stable range resistance.",
                status="Candidate",
                market_conditions=["Negative Trend or Stable Range Resistance", "Price below Resistance"],
                entry_rules=[
                    "Wait for a pullback leg up in a negative trend or range high.",
                    "Identify the second leg attempts.",
                    "Place an entry order below the reversal signal low."
                ],
                exit_rules=[
                    "Take profit at 1.5R target or range support.",
                    "Exit if positive reversal occurs."
                ],
                risk_management_rules=[
                    "Place stop loss above the signal high."
                ],
                examples=["trade_06", "trade_07", "trade_08"],
                metrics=PlaybookMetrics(
                    occurrence_count=3,
                    win_rate=0.67,
                    average_win_r=1.65,
                    average_loss_r=1.2,
                    expectancy=0.71,
                    confidence_score=52.0,
                    confidence_level="Medium",
                    last_observed_date="2026-06-23T21:15:00Z"
                )
            ),
            # 1 Draft Setup
            PlaybookEntry(
                setup_name="Consolidation Breakout",
                description="A three-push correction during a positive trend, signaling a high reward-to-risk breakout point.",
                status="Draft",
                market_conditions=["Transitional Environment or Strong Positive Trend"],
                entry_rules=[
                    "Identify a pullback containing 3 distinct downward pushes.",
                    "Wait for a positive reversal to form near support.",
                    "Enter above the reversal signal high."
                ],
                exit_rules=[
                    "Aim for target at range boundary (typically 3R+)."
                ],
                risk_management_rules=[
                    "Place stop loss below the consolidation low."
                ],
                examples=["trade_09"],
                metrics=PlaybookMetrics(
                    occurrence_count=1,
                    win_rate=1.0,
                    average_win_r=3.0,
                    average_loss_r=0.0,
                    expectancy=3.0,
                    confidence_score=25.0,
                    confidence_level="Low",
                    last_observed_date="2026-06-23T19:40:00Z"
                )
            )
        ]

    @staticmethod
    def _get_demo_evolution() -> List[PlaybookUpdate]:
        return [
            PlaybookUpdate(
                version="v1.0.0",
                changes=["Initial knowledge base initialization", "Added Momentum Continuation and Trend Reversal as Draft patterns"],
                rationale="System baseline created using historic decision observations.",
                supporting_evidence="Conceptual designs based on Decision Intelligence rules.",
                created_at="2026-06-21T18:00:00Z"
            ),
            PlaybookUpdate(
                version="v1.0.1",
                changes=["Added Consolidation Breakout as a Draft pattern ruleset"],
                rationale="Consolidation breakouts offer high-multiple outcomes and have been added to track evidence.",
                supporting_evidence="Logged Observation 09 showing a Consolidation Breakout win of +3.0R.",
                created_at="2026-06-22T19:40:00Z"
            ),
            PlaybookUpdate(
                version="v1.1.0",
                changes=["Promoted Momentum Continuation to Verified", "Added position sizing reduction rule for large signal bars"],
                rationale="Momentum Continuation has accumulated 5 occurrences, achieving a positive expectancy of +1.40R.",
                supporting_evidence="5 logged trades: 4 wins (Avg R +2.0) and 1 loss (Avg R -1.0). Win rate: 80%.",
                created_at="2026-06-23T22:30:00Z"
            )
        ]

    @staticmethod
    def _get_demo_hypotheses() -> List[Hypothesis]:
        return [
            Hypothesis(
                id="hyp_01",
                observation="Noticed that breakout entries show significantly higher success rates when their specific sector has positive relative performance (RP) against the benchmark.",
                theme="Relative Performance Filter",
                hypothesis_text="Breakouts have higher success rates when the sector has a higher relative performance index than the benchmark.",
                status="Hypothesis",
                evidence_count=0,
                created_at="2026-06-23T22:00:00Z",
                updated_at="2026-06-23T22:00:00Z"
            ),
            Hypothesis(
                id="hyp_02",
                observation="Entering momentum continuation orders during tight, low-volume stable ranges leads to consecutive losses, as breakouts usually fail on first attempt.",
                theme="Stable Range Breakouts",
                hypothesis_text="Second entry breakouts (Momentum Continuation/Trend Reversal) fail when the system is in a tight stable range.",
                status="Hypothesis",
                evidence_count=0,
                created_at="2026-06-23T22:15:00Z",
                updated_at="2026-06-23T22:15:00Z"
            ),
            Hypothesis(
                id="hyp_03",
                observation="Attempting to trade against the first consolidation after a very strong negative breakout leads to immediate failures.",
                theme="Strong Trend Consolidations",
                hypothesis_text="Entering counter-trend after strong negative breakouts results in high failure rates.",
                status="Hypothesis",
                evidence_count=0,
                created_at="2026-06-23T22:20:00Z",
                updated_at="2026-06-23T22:20:00Z"
            )
        ]
