# GitHub Release Checklist

This document outlines the step-by-step procedure required to certify, compile, and publish a new production release for the Decision Intelligence Workstation. Follow these tasks in sequence to guarantee zero regressions and professional release delivery.

---

## Phase 1: Pre-Release Verification & Auditing
- [ ] **Functional Test Execution:**
  - Run the backend test suite: `python verify_backend.py` (Must achieve 36/36 checks passing).
  - Run the frontend asset validator: `python verify_dashboard.py` (Must achieve 18/18 assets serving correctly).
  - Run the multi-tenant/race condition fixer suite: `python verify_fixes.py` (All checks must pass).
- [ ] **Production Settings Audit:**
  - Verify `SIMULATION_MODE=false` in the production environment variables configuration.
  - Verify that no API keys (Gemini, OpenAI) are hardcoded or checked into any configuration files.
  - Run `git status` to ensure all untracked files are correctly ignored by `.gitignore`.
- [ ] **Documentation Review:**
  - Confirm all absolute file links (e.g., `file:///e:...`) have been replaced with relative repository paths.
  - Confirm `CHANGELOG.md` is updated with version notes under the correct semantic version tag.

## Phase 2: Git Tagging & Branch Management
- [ ] **Commit Version Bump:**
  - Ensure the release version (e.g., `v1.1.2`) matches in `backend/app.py` (FastAPI initialization version parameter).
  - Commit all pending release cleanup changes: `git commit -m "chore: release preparation v1.1.2"`
- [ ] **Create and Push Git Tag:**
  - Tag the release commit: `git tag -a v1.1.2 -m "Release version 1.1.2"`
  - Push the branch and tag to the remote repository:
    ```bash
    git push origin main
    git push origin v1.1.2
    ```

## Phase 3: Create GitHub Release Draft
- [ ] **Draft the Release in GitHub UI:**
  - Navigate to the repository page on GitHub.
  - Click on **Releases** -> **Draft a new release**.
  - Choose the tag `v1.1.2` (target branch: `main`).
- [ ] **Configure Release Description:**
  - Title: `Release v1.1.2 - Hardening & Documentation`
  - Paste the release notes compiled from the corresponding section in `CHANGELOG.md`.
- [ ] **Attach Assets (Optional):**
  - If releasing a packaged distribution, compile and attach the build directory zip or docker-compose packages.

## Phase 4: Production Deployment & Smoke Testing
- [ ] **Fresh Pull Deployment:**
  - On the staging or production server, execute a fresh pull of the tagged release:
    ```bash
    git fetch --tags
    git checkout tags/v1.1.2
    ```
- [ ] **Service Startup:**
  - Run the backend service: `python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000`
  - Serve the frontend: `python -m http.server 8080 --directory frontend`
- [ ] **Manual Smoke Test Walkthrough:**
  - Verify Dashboard stats load successfully.
  - Log a test observation note to ensure the 4-agent pipeline executes.
  - Verify the Settings page enforces boundaries and rollbacks correctly.
  - Inspect browser DevTools to ensure Chart.js memory cleanups run on navigation.

## Phase 5: Publish Release
- [ ] **Publish the Release:**
  - Once smoke tests are certified, return to the GitHub release draft and click **Publish release**.
- [ ] **Team Notification:**
  - Share the published release notes link with the team or capstone judges.
