from typing import List, Dict, Any
from datetime import datetime
from backend.models import PlaybookEntry, PlaybookMetrics, DiscoveredPattern, TradeAnalysis
from backend.storage import StorageEngine
from backend.config import Config

class PlaybookGeneratorAgent:
    """
    Agent 3: Knowledge Builder Agent.
    Processes discovered patterns and trade history to build, refine,
    and promote entries in the knowledge base.
    """

    # Static default rules for setups in Simulation Mode
    DEFAULT_RULE_TEMPLATES = {
        "Momentum Continuation": {
            "description": "A second attempt to enter in the direction of a positive trend. Statistically represents high probability institutional re-entry.",
            "market_conditions": ["Strong Positive Trend", "Price trading above Support", "Clearly defined higher highs and higher lows"],
            "entry_rules": [
                "Wait for a consolidation to form two distinct legs down.",
                "Place an entry order above the high of the signal that completes the consolidation."
            ],
            "exit_rules": [
                "Take profit at 2R target.",
                "Exit immediately if a strong negative signal closes against the position."
            ],
            "risk_management_rules": [
                "Place stop loss below the signal low.",
                "Reduce risk sizing by 50% if the signal bar is exceptionally large."
            ]
        },
        "Trend Reversal": {
            "description": "A second attempt to short a pullback during a negative trend or at stable range resistance.",
            "market_conditions": ["Negative Trend or Stable Range Resistance", "Price below Resistance"],
            "entry_rules": [
                "Wait for a pullback leg up in a negative trend or range high.",
                "Identify the second leg attempts.",
                "Place an entry order below the reversal signal low."
            ],
            "exit_rules": [
                "Take profit at 1.5R target or range support.",
                "Exit if positive reversal occurs."
            ],
            "risk_management_rules": [
                "Place stop loss above the signal high."
            ]
        },
        "Consolidation Breakout": {
            "description": "A three-push correction during a positive trend, signaling a high reward-to-risk breakout point.",
            "market_conditions": ["Transitional Environment or Strong Positive Trend"],
            "entry_rules": [
                "Identify a pullback containing 3 distinct downward pushes.",
                "Wait for a positive reversal to form near support.",
                "Enter above the reversal signal high."
            ],
            "exit_rules": [
                "Aim for target at range boundary (typically 3R+)."
            ],
            "risk_management_rules": [
                "Place stop loss below the consolidation low."
            ]
        },
        "Support Confirmation": {
            "description": "Entering a trade on a test of a prior breakout point, confirming that resistance has turned into support (or vice-versa).",
            "market_conditions": ["Active Trend breakout or Stable Range breakout"],
            "entry_rules": [
                "Wait for a strong breakout of a key level (e.g. range high).",
                "Wait for a minor pullback that tests the broken level.",
                "Enter on a reversal signal showing rejection of the breakout point."
            ],
            "exit_rules": [
                "Aim for a minimum of 1.5R profit target."
            ],
            "risk_management_rules": [
                "Place stop loss beyond the reversal extreme."
            ]
        }
    }

    GENERIC_TEMPLATE = {
        "description": "Auto-extracted decision pattern under evaluation.",
        "market_conditions": ["Defined trend or horizontal key levels"],
        "entry_rules": [
            "Wait for a clear signal bar to close.",
            "Enter 1 tick above/below signal bar high/low."
        ],
        "exit_rules": [
            "Exit at 1.5R target or on clear opposite structural shift."
        ],
        "risk_management_rules": [
            "Stop loss goes at signal bar extreme.",
            "Maintain strict 1% account risk maximum per trade."
        ]
    }

    @classmethod
    def run(cls) -> List[PlaybookEntry]:
        """
        Loads patterns and trades, updates playbook entries, and saves the playbook.
        """
        patterns = StorageEngine.load_patterns()
        trades = StorageEngine.load_trades()
        playbook = StorageEngine.load_playbook()
        
        updated_playbook = cls.generate_playbook(patterns, trades, playbook)
        StorageEngine.save_playbook(updated_playbook)
        return updated_playbook

    @classmethod
    def generate_playbook(
        cls, 
        patterns: List[DiscoveredPattern], 
        trades: List[TradeAnalysis], 
        current_playbook: List[PlaybookEntry]
    ) -> List[PlaybookEntry]:
        """
        Processes setups to build/update PlaybookEntry lists.
        Filters out mistake patterns.
        """
        playbook_map = {entry.setup_name: entry for entry in current_playbook}
        
        for pattern in patterns:
            # 1. EXCLUSION RULE: Only Setup patterns can enter the playbook.
            if pattern.pattern_category != "Setup":
                continue
                
            setup_name = pattern.pattern_name
            
            # 2. Gather Examples (Trade IDs) from trade logs
            examples = [t.trade_id for t in trades if t.setup_type == setup_name]
            
            # 3. Determine Promotion Status
            status = "Draft"
            if pattern.occurrences >= Config.THRESHOLD_CANDIDATE_OCCURRENCES:
                status = "Candidate"
            
            # Verified check: Occurrences >= 5, Positive Expectancy, Avg Win R >= threshold
            is_verified = (
                pattern.occurrences >= Config.THRESHOLD_VERIFIED_OCCURRENCES and
                pattern.expectancy >= Config.THRESHOLD_VERIFIED_EXPECTANCY and
                pattern.average_win_r >= Config.THRESHOLD_VERIFIED_AVG_WIN_R
            )
            if is_verified:
                status = "Verified"

            # 4. Calculate Confidence Score and Level
            # Formula: min(100, (Occurrences * 10) + (Expectancy * 20))
            # If expectancy is negative, (Expectancy * 20) will subtract from the score.
            conf_score = round(min(100.0, max(0.0, (pattern.occurrences * 10) + (pattern.expectancy * 20))), 2)
            
            # Confidence Level mapping based on Config thresholds
            if conf_score < Config.CONFIDENCE_LOW_BOUND:
                conf_level = "Low"
            elif conf_score < Config.CONFIDENCE_MEDIUM_BOUND:
                conf_level = "Medium"
            elif conf_score < Config.CONFIDENCE_HIGH_BOUND:
                conf_level = "High"
            else:
                conf_level = "Very High"

            metrics = PlaybookMetrics(
                occurrence_count=pattern.occurrences,
                win_rate=pattern.win_rate,
                average_win_r=pattern.average_win_r,
                average_loss_r=pattern.average_loss_r,
                expectancy=pattern.expectancy,
                confidence_score=conf_score,
                confidence_level=conf_level,
                last_observed_date="2026-06-23T22:30:00Z"  # Static for MVP
            )

            # 5. Create or Update PlaybookEntry
            if setup_name in playbook_map:
                # Update metrics, status, and examples while preserving rules & descriptions
                entry = playbook_map[setup_name]
                entry.status = status
                entry.examples = examples
                entry.metrics = metrics
            else:
                # Create a new entry from static templates or fallback generic rules
                template = cls.DEFAULT_RULE_TEMPLATES.get(setup_name, cls.GENERIC_TEMPLATE)
                
                new_entry = PlaybookEntry(
                    setup_name=setup_name,
                    description=template["description"],
                    status=status,
                    market_conditions=template["market_conditions"],
                    entry_rules=template["entry_rules"],
                    exit_rules=template["exit_rules"],
                    risk_management_rules=template["risk_management_rules"],
                    examples=examples,
                    metrics=metrics
                )
                playbook_map[setup_name] = new_entry

        return list(playbook_map.values())
