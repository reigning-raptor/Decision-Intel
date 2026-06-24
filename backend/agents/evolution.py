from typing import List, Optional, Tuple
from backend.models import PlaybookEntry, PlaybookUpdate
from backend.storage import StorageEngine

class PlaybookEvolutionManager:
    """
    Agent 4: Knowledge Evolution Agent.
    Compares old and new knowledge base states, handles version tracking (vX.Y.Z),
    compiles changelogs, and saves evolution updates.
    """

    @classmethod
    def run(cls, old_playbook: List[PlaybookEntry], new_playbook: List[PlaybookEntry]) -> Optional[PlaybookUpdate]:
        """
        Runs the evolution comparison, updates the version history if changes exist, and returns the update.
        """
        update = cls.track_evolution(old_playbook, new_playbook)
        if update:
            history = StorageEngine.load_evolution()
            history.append(update)
            StorageEngine.save_evolution(history)
        return update

    @classmethod
    def track_evolution(cls, old_playbook: List[PlaybookEntry], new_playbook: List[PlaybookEntry]) -> Optional[PlaybookUpdate]:
        """
        Compares old and new playbook entries to detect promotions, new setups, or metric patches.
        """
        old_map = {entry.setup_name: entry for entry in old_playbook}
        changes: List[str] = []
        rationales: List[str] = []
        evidence_pieces: List[str] = []
        
        # Determine bump category: 0 = None, 1 = Patch, 2 = Minor
        bump_level = 0 

        for new_entry in new_playbook:
            name = new_entry.setup_name
            new_status = new_entry.status
            new_metrics = new_entry.metrics

            if name not in old_map:
                # 1. New Playbook Setup (Minor Bump)
                changes.append(f"Added new setup '{name}' as {new_status}")
                rationales.append(f"Discovered new setup pattern '{name}' from trade history.")
                evidence_pieces.append(f"Seeded from first trade examples: {new_entry.examples}")
                bump_level = max(bump_level, 2)
            else:
                old_entry = old_map[name]
                old_status = old_entry.status
                old_metrics = old_entry.metrics

                if old_status != new_status:
                    # 2. Promotion Detected (Minor Bump)
                    changes.append(f"Promoted '{name}' from {old_status} to {new_status}")
                    rationales.append(
                        f"'{name}' promoted to {new_status} after reaching {new_metrics.occurrence_count} occurrences, "
                        f"with expectancy of {new_metrics.expectancy}R and average win R of {new_metrics.average_win_r}R."
                    )
                    evidence_pieces.append(f"Supporting trades: {new_entry.examples}")
                    bump_level = max(bump_level, 2)
                else:
                    # 3. Status is same. Check if metrics or examples changed (Patch Bump)
                    metrics_changed = (
                        old_metrics.occurrence_count != new_metrics.occurrence_count or
                        old_metrics.expectancy != new_metrics.expectancy or
                        old_metrics.win_rate != new_metrics.win_rate
                    )
                    examples_changed = len(old_entry.examples) != len(new_entry.examples)
                    
                    # Wording check
                    rules_changed = (
                        old_entry.entry_rules != new_entry.entry_rules or
                        old_entry.exit_rules != new_entry.exit_rules or
                        old_entry.risk_management_rules != new_entry.risk_management_rules
                    )

                    if metrics_changed or examples_changed or rules_changed:
                        changes.append(f"Updated metrics and examples for '{name}'")
                        rationales.append(f"Logged new trades for '{name}' without changing playbook status.")
                        evidence_pieces.append(
                            f"Occurrences: {old_metrics.occurrence_count} -> {new_metrics.occurrence_count}, "
                            f"Expectancy: {old_metrics.expectancy} -> {new_metrics.expectancy}"
                        )
                        bump_level = max(bump_level, 1)

        # If no changes are detected, return None
        if bump_level == 0:
            return None

        # 4. Resolve Version
        current_version = cls._get_current_version()
        next_version = cls._increment_version(current_version, bump_level)

        return PlaybookUpdate(
            version=next_version,
            changes=changes,
            rationale="; ".join(rationales),
            supporting_evidence=" | ".join(evidence_pieces)
        )

    @staticmethod
    def _get_current_version() -> str:
        """Loads evolution history and reads the latest version string."""
        history = StorageEngine.load_evolution()
        if not history:
            return "v1.0.0"
        return history[-1].version

    @staticmethod
    def _increment_version(version_str: str, bump_level: int) -> str:
        """
        Increments vX.Y.Z version string:
        bump_level = 1 -> Patch bump (Z)
        bump_level = 2 -> Minor bump (Y)
        """
        # Clean 'v' prefix if present
        clean_str = version_str[1:] if version_str.startswith("v") else version_str
        parts = clean_str.split(".")
        
        # Parse major, minor, patch integers
        major = int(parts[0]) if len(parts) > 0 else 1
        minor = int(parts[1]) if len(parts) > 1 else 0
        patch = int(parts[2]) if len(parts) > 2 else 0

        if bump_level == 2:
            # Minor bump (v1.0.0 -> v1.1.0)
            minor += 1
            patch = 0
        elif bump_level == 1:
            # Patch bump (v1.0.0 -> v1.0.1)
            patch += 1
        
        return f"v{major}.{minor}.{patch}"
