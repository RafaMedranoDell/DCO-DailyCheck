name: code-review
description: Runs a structured pre-commit/pre-merge review of code, configuration and release artifacts for the DCO Daily Check repository. Checks quality, performance, convention compliance and release readiness before the final commit or merge.

# Skill: Code Review Before Commit/Merge

## When it activates

This skill activates automatically when the user says any of:

- "review the changes"
- "code review"
- "pre-merge review"
- "check before commit"
- "review before merge"
- "run code review"

It is also invoked by the `git-commit-merge-tag-semver` skill at step 7 (Review & Waiting Point) before any commit, merge or tag is created.

## Strict compliance

This skill MUST fully respect the project's strict rules:

- Analyze only the files that have changed in the current branch (`git diff --name-only main...HEAD` or `--cached` when preparing a commit).
- Respect 100% the existing code style, structure and conventions documented in `AGENTS.md` and the module `README.md` files.
- Never perform a commit, push, merge or tag automatically.
- All review output must be clear, professional and in English.
- Treat findings as **Blockers**, **Warnings** or **Suggestions**; only Blockers prevent a commit/merge.
- Do not introduce new patterns, external libraries or tooling without explicit user approval.

## Mandatory procedure (exact sequential order)

1. **Collect the change set**
   - Run `git status --short` and `git diff --name-only main...HEAD`.
   - Identify the affected system modules by mapping changed files under `src/<system>/` to `<system>`.
   - List the set of changed Python files and documentation files.

2. **Hard blockers (stop if any fail)**
   - Verify `config_encrypted.json` is not staged or present in the diff.
   - Run `python -m py_compile src/DCO-DailyCheck.py <changed system>/*.py` for each modified system. Stop if any file fails to compile.
   - Check for obvious secrets in the diff: `encrypted_password`, `auth_token`, `api_key`, `password` in plain text, customer hostnames/IPs if not already present in config templates.

3. **Convention and documentation review**
   - If any file under `src/<system>/` is modified, verify `src/<system>/README.md` is also modified. If not, flag as Blocker.
   - If a new endpoint, JSON file, CSV output, report table or `info` field is introduced, verify `src/TEMPLATEconfig.json` reflects the change. If not, flag as Warning.
   - If `AGENTS.md` is modified or a new convention is introduced, verify the convention is consistent with the rest of the file.
   - Verify the commit message draft follows Conventional Commits and is in English.
   - Verify the commit message does not contain AI/tool attribution (`Generated with`, `Co-Authored-By`, etc.).

4. **Code quality review**
   - Check for duplicated logic that should be centralized in `common/functions.py` (e.g. port/interface normalization, sort keys, date parsing helpers).
   - Check that new code uses `.get()` for dict access and handles `None`, empty list, `NaN` safely.
   - Check that logging uses `fn.get_module_logger(__name__)` and avoids `print` statements.
   - Check that sensitive API fields (e.g. `authentication_code`, `registration_code`, `password`, `api_key`) are popped before `dcocfg.save_json` or any downstream processing.
   - Check that no unnecessary comments are added; comments should be genuinely necessary.
   - Check that function and variable names follow existing module conventions (`process_*`, `create_DC`, `create_DCI`, `getinfo`, etc.).

5. **Performance and correctness review**
   - Check that time-based filtering uses the device's own `system_time` (from `system-status.json`, `version.json`, etc.) rather than `datetime.now()` or `datetime.utcnow()`.
   - Check that API endpoints are not called redundantly inside loops.
   - Check that `pd.DataFrame` conversions are not duplicated unnecessarily.
   - Check that `drop_duplicates` or similar deduplication logic preserves real events and uses the correct key set.
   - Check that fallback paths are documented and consistent with the primary path.

6. **Release readiness review (only when committing a release)**
   - Verify `__version__` in `src/DCO-DailyCheck.py` was bumped.
   - Verify `CHANGELOG` in `src/DCO-DailyCheck.py` has a new entry for the target version.
   - Verify `src/MANUAL_vX.Y.Z.md` exists for the target version and was derived from the previous manual.
   - Verify `src/files/artifacts/vX.Y.Z-*.md` exists and follows the required sections.
   - Verify `src/AGENTS.md` was updated if a new convention should persist across sessions.

7. **Generate the Review Report**
   - Produce a structured report with three sections:
     - **Blockers**: objective issues that must be fixed before commit/merge.
     - **Warnings**: issues that should be fixed but can be skipped with explicit user confirmation.
     - **Suggestions**: optional improvements (performance, style, refactoring).
   - Include the exact command or line reference when possible.

8. **Waiting point**
   - Present the report and state:
     > Code review completed. Blockers and Warnings are listed above. Please confirm how to proceed:
     > - "fix blockers" -> wait for the user to fix and re-run the review.
     > - "proceed with warnings" -> continue only if no Blockers remain.
     > - "cancel" -> stop without committing.

## Review categories

Use these categories consistently in every report:

| Category | Meaning | Examples |
|---|---|---|
| **Blocker** | Must fix before commit/merge | `py_compile` failure, `config_encrypted.json` staged, missing module README update, secrets in diff |
| **Warning** | Should fix, can be explicitly waived | `AGENTS.md` not updated for a new convention, `TEMPLATEconfig.json` out of sync, duplicated helper logic |
| **Suggestion** | Optional improvement | Refactor to avoid duplicate `DataFrame`, use device-relative time, simplify nested conditionals |

## Specific checks by file type

### Python files under `src/<system>/`

- `getinfo.py`: verify API endpoints, redaction of sensitive fields, session reuse, error handling.
- `processinfo.py`: verify DataFrame usage, time filtering, status semantics, CSV outputs.
- `createreportDC.py` / `createreportDCI.py`: verify table rendering, conditional display, color mappings.
- `common/functions.py`: if modified, verify all modules that depend on the helper still work.

### Configuration files

- `src/TEMPLATEconfig.json`: must include new `info` fields with empty/example values so `config_tool.py --modify` can edit them.
- `src/config_encrypted.json`: must NEVER be committed.

### Documentation files

- `src/<system>/README.md`: must stay aligned with code changes, same language, correct endpoints and report tables.
- `src/MANUAL_vX.Y.Z.md`: must be created per release and not reused across versions.
- `src/AGENTS.md`: must capture new conventions that should persist across sessions.
- `src/files/artifacts/vX.Y.Z-*.md`: must include Objective, Analysis, Implementation Details, Modules/Files Updated, Impact, Verification and Branch.

## Important rules

- Stop immediately if a Blocker is found and wait for user action.
- Do not re-run `git-commit-merge-tag-semver` until the user explicitly confirms the review report is acceptable.
- Keep review output concise and actionable; avoid generic clean-code sermons.
- Always cite the file and, when possible, the line or function where the finding occurs.
