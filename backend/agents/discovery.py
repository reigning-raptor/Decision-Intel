from typing import List, Dict, Any
from backend.models import TradeAnalysis, DiscoveredPattern
from backend.storage import StorageEngine

class PatternDiscoveryAgent:
    """
    Agent 2: Pattern Discovery.
    Processes the trade history to discover recurring profitable and unprofitable setups
    and mistake patterns. Automatically calculates statistical expectancy.
    """

    @classmethod
    def run(cls) -> List[DiscoveredPattern]:
        """
        Loads all trades, aggregates performance statistics, saves them, and returns them.
        """
        trades = StorageEngine.load_trades()
        patterns = cls.discover_patterns(trades)
        StorageEngine.save_patterns(patterns)
        return patterns

    @classmethod
    def discover_patterns(cls, trades: List[TradeAnalysis]) -> List[DiscoveredPattern]:
        """
        Aggregates stats across setup types and mistakes.
        """
        # Dictionary structure to accumulate stats:
        # { "pattern_name": { "wins": int, "losses": int, "win_r_sum": float, "loss_r_sum": float } }
        stats: Dict[str, Dict[str, Any]] = {}

        def init_pattern(name: str):
            if name not in stats:
                stats[name] = {
                    "wins": 0,
                    "losses": 0,
                    "win_r_sum": 0.0,
                    "loss_r_sum": 0.0,
                    "is_mistake": False
                }

        for trade in trades:
            # 1. Accumulate Setup Stats
            setup_name = trade.setup_type
            if setup_name != "Unknown Setup":
                init_pattern(setup_name)
                cls._accumulate_trade(stats[setup_name], trade)

            # 2. Accumulate Mistake Stats (to discover bad execution patterns)
            for mistake in trade.mistakes:
                if mistake and mistake != "None":
                    init_pattern(mistake)
                    stats[mistake]["is_mistake"] = True
                    cls._accumulate_trade(stats[mistake], trade)

        # 3. Calculate metrics for each pattern
        discovered_patterns: List[DiscoveredPattern] = []
        for name, data in stats.items():
            wins = data["wins"]
            losses = data["losses"]
            total = wins + losses
            
            if total == 0:
                continue

            win_rate = round(wins / total, 2)
            
            avg_win_r = round(data["win_r_sum"] / wins, 2) if wins > 0 else 0.0
            avg_loss_r = round(data["loss_r_sum"] / losses, 2) if losses > 0 else 0.0
            
            # Expectancy = (Win Rate * Avg Win R) - ((1 - Win Rate) * Avg Loss R)
            expectancy = round((win_rate * avg_win_r) - ((1.0 - win_rate) * avg_loss_r), 2)
            
            # Categorize impact
            # A pattern is profitable only if it has at least 3 occurrences AND positive expectancy,
            # and is not labeled as a mistake.
            if total >= 3 and expectancy > 0.0 and not data["is_mistake"]:
                impact_type = "Profitable"
            else:
                impact_type = "Unprofitable"

            pattern_category = "Mistake" if data["is_mistake"] else "Setup"

            discovered_patterns.append(
                DiscoveredPattern(
                    pattern_name=name,
                    pattern_category=pattern_category,
                    occurrences=total,
                    win_rate=win_rate,
                    average_win_r=avg_win_r,
                    average_loss_r=avg_loss_r,
                    expectancy=expectancy,
                    impact_type=impact_type
                )
            )

        # Sort patterns: profitable first, then sorted by occurrences descending
        discovered_patterns.sort(key=lambda p: (p.impact_type == "Unprofitable", -p.occurrences))
        return discovered_patterns

    @staticmethod
    def _accumulate_trade(pattern_stat: Dict[str, Any], trade: TradeAnalysis) -> None:
        """Helper to increment wins/losses and R-multiple totals for a trade."""
        r = trade.execution_r_multiple
        if trade.is_win:
            pattern_stat["wins"] += 1
            pattern_stat["win_r_sum"] += r
        else:
            pattern_stat["losses"] += 1
            # We store loss totals as positive floats for average calculation compatibility
            pattern_stat["loss_r_sum"] += abs(r)
