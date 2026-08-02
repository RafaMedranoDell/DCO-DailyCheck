name: git-commit-merge-tag-semver
description: Main orchestrator skill. Activated when the user requests to commit changes, merge to main, create a release or tag. Coordinates branch creation, version update, professional artifact generation, and waits for explicit approval before any git commit, push, merge or tag.

# Skill: Full Commit → Merge → Tag Orchestrator (SemVer)

## When it activates
When the user says: "haz commit", "commit now", "merge to main", "create release", "finalize changes", "proceed with commit", "tag this" or similar.

## Strict Compliance
This skill MUST fully respect the project's strict rules:
- Analyze the entire repository first and respect 100% the existing code style, structure and conventions.
- Never introduce new patterns or external libraries without explicit approval.
- All comments, commit messages, tag messages and artifacts must be in English.
- Generate a professional artifact BEFORE proposing any commit.
- Update version ONLY in DCO-DailyCheck.py following the exact existing format.
- NEVER perform commit, push, merge or tag automatically.
- Always stop and wait for explicit user confirmation before any destructive git operation.

## Mandatory Procedure (exact sequential order)

1. **Initial Safety Check**
   - Execute `git status` and display the result.
   - If the working tree is dirty, ask the user how to proceed.
   - Switch to `main` and run `git pull origin main`.

2. **Branch Management**
   - If currently on `main`, create a new branch with English naming convention: `feature/descriptive-kebab-case-name`.
   - Switch to the new branch and confirm.

3. **Apply Changes (if any were requested)**
   - Implement the requested modifications respecting existing code style.
   - Run existing linting and tests. Show results clearly.
   - Present diffs for review.

4. **Version Management**
   - Activate Skill `update-dco-version-changelog` (which internally uses `semver-version-detector` to propose and confirm the new semantic version).

5. **Versioned Manual & Project Notes**
   - Copy the previous `src/MANUAL_vX.Y.Z.md` to the new `src/MANUAL_vNEW.md`.
   - Update the documented version line and any sections affected by the release (new/changed modules, endpoints, JSON/CSV files, requirements, DC/DCI report contents).
   - Update `AGENTS.md` when a new convention or design decision should be remembered across sessions.

6. **Generate Professional Artifact**
   - Activate Skill `create-change-artifact`.
   - The artifact will be saved in `src/files/artifacts/vX.Y.Z-descriptive-name.md` following the exact style of existing artifacts (MISSION/PROPOSED PLAN, reasoning, design decisions, impact, verification, etc.).

7. **Review & Waiting Point**
   - Activate Skill `code-review` to perform a structured pre-merge review of the changed files.
   - Present the Code Review Report (Blockers / Warnings / Suggestions) to the user.
   - If any Blockers are reported, stop and ask the user to fix them before continuing.
   - Present a clear summary including:
     - Current branch
     - New version applied in DCO-DailyCheck.py
     - Full path of the generated artifact
     - Test/lint results
     - Code Review Report summary
     - Key changes summary
   - Explicitly state:
     > All changes have been prepared. Artifact created. Version updated. Code review completed.  
     > I am now waiting for your explicit confirmation to proceed with commit, push, merge to main and tag creation.

8. **Only on Explicit User Confirmation** (e.g. "yes, commit", "proceed with commit", "merge now")
   a. Prepare a Conventional Commit message that includes the new version.
   b. Commit all changes (including artifact, DCO-DailyCheck.py, and the versioned manual).
   c. Push the branch: `git push origin HEAD`
   d. Switch to main, pull latest, and merge with `--no-ff`.
   e. Push main to remote.
   f. Create annotated git tag with the confirmed semantic version.
   g. Push the tag: `git push origin --tags`
   h. Optionally ask if the feature branch should be deleted locally.

9. **Final Message**
   > ✅ Process completed successfully:
   > • Commit created on main
   > • Changes merged to main
   > • Tag vX.Y.Z created and pushed
   > • Professional artifact saved in src/files/artifacts/
   > Ready for the next task.

## Important Rules
- Stop after every major step and wait for confirmation when required.
- If tests fail or conflicts appear, stop immediately and inform the user.
- Keep all communication clear, professional and in English for git-related messages.
- **NEVER include AI/tool attribution in commit messages** (no "Generated with Devin", "Co-Authored-By", etc.).
- Seamlessly integrate with: semver-version-detector, update-dco-version-changelog and create-change-artifact.