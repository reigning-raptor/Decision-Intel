import os
import json
import threading
from pathlib import Path
from typing import Optional, Any
from dotenv import load_dotenv

# 1. Load Environment Variables from a .env file (if it exists)
load_dotenv()

# Portability: Define the project base directory dynamically
BASE_DIR = Path(__file__).resolve().parent.parent

def parse_bool(value: Any) -> bool:
    """
    Parses various representations of boolean values.
    Returns the boolean directly if already a bool.
    Accepts (case-insensitive, whitespace-stripped) 'true', '1', 'yes', 'on' as True.
    Accepts (case-insensitive, whitespace-stripped) 'false', '0', 'no', 'off' as False.
    Raises ValueError for unsupported values.
    """
    if isinstance(value, bool):
        return value
    val_str = str(value).strip().lower()
    if val_str in ("true", "1", "yes", "on"):
        return True
    if val_str in ("false", "0", "no", "off"):
        return False
    raise ValueError(f"Value '{value}' cannot be parsed as a boolean.")

class Config:
    """
    Centralized configuration manager for the Decision Intelligence Platform.
    All properties load from environment variables with safe defaults.
    """
    _settings_lock = threading.Lock()
    
    # ==========================================
    # Operating Mode Configuration
    # ==========================================
    # If True, the application uses local heuristic mocks instead of live LLM calls.
    # Set to False to run live calls via Gemini or OpenAI.
    SIMULATION_MODE: bool = parse_bool(os.getenv("SIMULATION_MODE", "true"))

    # The preferred LLM Provider ("gemini" or "openai")
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "gemini").lower()

    # ==========================================
    # API Provider Settings
    # ==========================================
    # Gemini (Google GenAI) Configurations
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

    # OpenAI Configurations
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # ==========================================
    # Knowledge Pattern Promotion Thresholds
    # ==========================================
    # Minimum observation logs needed to promote a pattern to 'Candidate'
    THRESHOLD_CANDIDATE_OCCURRENCES: int = int(os.getenv("THRESHOLD_CANDIDATE_OCCURRENCES", "3"))

    # Minimum trade logs needed to promote a setup ruleset to 'Verified'
    THRESHOLD_VERIFIED_OCCURRENCES: int = int(os.getenv("THRESHOLD_VERIFIED_OCCURRENCES", "5"))

    # Minimum calculated expectancy needed for a Verified setup
    # Expectancy = (WinRate * AvgWinR) - ((1 - WinRate) * AvgLossR)
    THRESHOLD_VERIFIED_EXPECTANCY: float = float(os.getenv("THRESHOLD_VERIFIED_EXPECTANCY", "0.0"))

    # Minimum average Winning R multiple required for a Verified setup
    THRESHOLD_VERIFIED_AVG_WIN_R: float = float(os.getenv("THRESHOLD_VERIFIED_AVG_WIN_R", "1.0"))

    # ==========================================
    # Rule Confidence Boundaries
    # ==========================================
    # Confidence Score is calculated between 0 and 100.
    # These bounds separate levels: Low (<35), Medium (35-59), High (60-79), Very High (>=80).
    CONFIDENCE_LOW_BOUND: float = float(os.getenv("CONFIDENCE_LOW_BOUND", "35.0"))
    CONFIDENCE_MEDIUM_BOUND: float = float(os.getenv("CONFIDENCE_MEDIUM_BOUND", "60.0"))
    CONFIDENCE_HIGH_BOUND: float = float(os.getenv("CONFIDENCE_HIGH_BOUND", "80.0"))

    # ==========================================
    # Local Storage Configuration
    # ==========================================
    # Path where JSON storage files will be stored.
    DATA_DIR: Path = BASE_DIR / os.getenv("DATA_DIR", "data")

    @classmethod
    def get_data_filepath(cls, filename: str) -> Path:
        """Helper to get the absolute path for data files, ensuring directory exists."""
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        return cls.DATA_DIR / filename

    @classmethod
    def get_summary(cls) -> dict:
        """
        Returns a safe dictionary summary of the configuration.
        Does not expose API keys.
        """
        return {
            "simulation_mode": cls.SIMULATION_MODE,
            "llm_provider": cls.LLM_PROVIDER,
            "gemini_model": cls.GEMINI_MODEL,
            "openai_model": cls.OPENAI_MODEL,
            "data_dir": str(cls.DATA_DIR),
            "threshold_candidate_occurrences": cls.THRESHOLD_CANDIDATE_OCCURRENCES,
            "threshold_verified_occurrences": cls.THRESHOLD_VERIFIED_OCCURRENCES,
            "threshold_verified_expectancy": cls.THRESHOLD_VERIFIED_EXPECTANCY,
            "threshold_verified_avg_win_r": cls.THRESHOLD_VERIFIED_AVG_WIN_R,
        }

    @classmethod
    def update_runtime_config(cls, updates: dict) -> None:
        """
        Allows updating settings at runtime (e.g. from the settings API).
        Validates all configuration constraints before applying updates.
        If validation fails, rejects the update atomically (leaving existing values unchanged).
        """
        # 1. Determine hypothetical resulting state
        cand_val = cls.THRESHOLD_CANDIDATE_OCCURRENCES
        if "threshold_candidate_occurrences" in updates:
            try:
                cand_val = int(updates["threshold_candidate_occurrences"])
            except (ValueError, TypeError):
                raise ValueError("Candidate occurrences threshold must be a valid integer.")

        ver_val = cls.THRESHOLD_VERIFIED_OCCURRENCES
        if "threshold_verified_occurrences" in updates:
            try:
                ver_val = int(updates["threshold_verified_occurrences"])
            except (ValueError, TypeError):
                raise ValueError("Verified occurrences threshold must be a valid integer.")

        exp_val = cls.THRESHOLD_VERIFIED_EXPECTANCY
        if "threshold_verified_expectancy" in updates:
            try:
                exp_val = float(updates["threshold_verified_expectancy"])
            except (ValueError, TypeError):
                raise ValueError("Verified expectancy threshold must be a valid float.")

        win_r_val = cls.THRESHOLD_VERIFIED_AVG_WIN_R
        if "threshold_verified_avg_win_r" in updates:
            try:
                win_r_val = float(updates["threshold_verified_avg_win_r"])
            except (ValueError, TypeError):
                raise ValueError("Verified average win R-multiple threshold must be a valid float.")

        # 2. Validate hypothetical state against business rules
        if cand_val <= 0 or ver_val <= 0:
            raise ValueError("Occurrences thresholds must be positive integers.")
        
        if cand_val >= ver_val:
            raise ValueError("Candidate occurrences threshold must be strictly less than Verified occurrences threshold.")
            
        if exp_val < 0.0:
            raise ValueError("Verified expectancy threshold must be greater than or equal to 0.0.")
            
        if win_r_val <= 0.0:
            raise ValueError("Verified average win R-multiple threshold must be strictly greater than 0.0.")

        if "llm_provider" in updates:
            provider = str(updates["llm_provider"]).lower()
            if provider not in ("gemini", "openai"):
                raise ValueError("LLM_PROVIDER must be 'gemini' or 'openai'")

        # 3. Apply changes atomically after successful validation
        if "simulation_mode" in updates:
            cls.SIMULATION_MODE = parse_bool(updates["simulation_mode"])
        if "llm_provider" in updates:
            cls.LLM_PROVIDER = provider
        if "gemini_api_key" in updates:
            cls.GEMINI_API_KEY = str(updates["gemini_api_key"]) or None
        if "openai_api_key" in updates:
            cls.OPENAI_API_KEY = str(updates["openai_api_key"]) or None
        
        cls.THRESHOLD_CANDIDATE_OCCURRENCES = cand_val
        cls.THRESHOLD_VERIFIED_OCCURRENCES = ver_val
        cls.THRESHOLD_VERIFIED_EXPECTANCY = exp_val
        cls.THRESHOLD_VERIFIED_AVG_WIN_R = win_r_val
        
        # Persist changes to settings.json
        cls.save_settings()

    @classmethod
    def load_settings(cls) -> None:
        """Loads settings from settings.json if it exists, overriding defaults."""
        filepath = cls.DATA_DIR / "settings.json"
        if not filepath.exists() or filepath.stat().st_size == 0:
            return
        
        with cls._settings_lock:
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if "simulation_mode" in data:
                    cls.SIMULATION_MODE = parse_bool(data["simulation_mode"])
                if "llm_provider" in data:
                    cls.LLM_PROVIDER = str(data["llm_provider"])
                if "gemini_api_key" in data:
                    cls.GEMINI_API_KEY = str(data["gemini_api_key"]) or None
                if "openai_api_key" in data:
                    cls.OPENAI_API_KEY = str(data["openai_api_key"]) or None
                if "threshold_candidate_occurrences" in data:
                    cls.THRESHOLD_CANDIDATE_OCCURRENCES = int(data["threshold_candidate_occurrences"])
                if "threshold_verified_occurrences" in data:
                    cls.THRESHOLD_VERIFIED_OCCURRENCES = int(data["threshold_verified_occurrences"])
                if "threshold_verified_expectancy" in data:
                    cls.THRESHOLD_VERIFIED_EXPECTANCY = float(data["threshold_verified_expectancy"])
                if "threshold_verified_avg_win_r" in data:
                    cls.THRESHOLD_VERIFIED_AVG_WIN_R = float(data["threshold_verified_avg_win_r"])
            except Exception as e:
                import sys
                print(f"Warning: Failed to load settings from {filepath}: {e}", file=sys.stderr)

    @classmethod
    def save_settings(cls) -> None:
        """Saves current configuration attributes to settings.json thread-safely."""
        filepath = cls.DATA_DIR / "settings.json"
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        
        with cls._settings_lock:
            try:
                config_data = {
                    "simulation_mode": cls.SIMULATION_MODE,
                    "llm_provider": cls.LLM_PROVIDER,
                    "gemini_api_key": cls.GEMINI_API_KEY,
                    "openai_api_key": cls.OPENAI_API_KEY,
                    "threshold_candidate_occurrences": cls.THRESHOLD_CANDIDATE_OCCURRENCES,
                    "threshold_verified_occurrences": cls.THRESHOLD_VERIFIED_OCCURRENCES,
                    "threshold_verified_expectancy": cls.THRESHOLD_VERIFIED_EXPECTANCY,
                    "threshold_verified_avg_win_r": cls.THRESHOLD_VERIFIED_AVG_WIN_R
                }
                # Atomic write using temp file
                temp_path = filepath.with_suffix(".tmp")
                with open(temp_path, "w", encoding="utf-8") as f:
                    json.dump(config_data, f, indent=4)
                import os
                os.replace(temp_path, filepath)
            except Exception as e:
                import sys
                print(f"Warning: Failed to save settings to {filepath}: {e}", file=sys.stderr)

# Load settings automatically on import
Config.load_settings()
