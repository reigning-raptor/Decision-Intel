# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.2] - 2026-06-24

### Added
- Dynamic boundary validations in the settings configuration API to reject invalid inputs.
- UTC ISO timestamp support (`created_at`) on the `PlaybookUpdate` Pydantic model.
- Settings configuration frontend form input checks to restrict candidate and verified threshold parameters client-side.
- Chart lifecycle cleanup hooks in Chart.js initialization to destroy old instances and prevent memory leakage.
- API contract resiliency logic in `trade_pipeline.js` using optional chaining and log-parsing fallbacks to prevent frontend crashes on empty metadata.

### Changed
- Refactored `storage.py` to utilize atomic temporary file swapping and thread locking for robust Windows filesystem support.
- Updated all absolute file system documentation links to repository-relative links.
- Replaced the default `.gitignore` with a comprehensive production-ready template.

## [1.1.0] - 2026-06-15

### Added
- Interactive Research Center featuring Kanban board columns and theme classification.
- Dynamic drag-and-drop support on the Research hypotheses pipeline.
- Continuous improvement dashboard visualizing mistake frequencies and expectancy costs.
- Automation test suites `verify_backend.py` and `verify_dashboard.py`.

## [1.0.0] - 2026-05-30

### Added
- Core multi-agent pipeline: Classification Agent, Discovery Agent, Playbook Builder Agent, and Evolution Manager Agent.
- FastAPI backend server running on port 8000.
- Vanilla HTML/CSS/JS Single Page Application dashboard serving on port 8080.
- Seeding data stores `trades.json`, `patterns.json`, `playbook.json`, and `evolution.json`.
- Basic health-check endpoints and settings endpoints.
