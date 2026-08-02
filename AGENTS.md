# DCO Daily Check - Project Notes for AI Assistants

This file captures important project conventions, design decisions, and workflows learned during development. Keep it updated so future conversations can build on prior work without re-discovering it.

## Project Overview

- **Name:** DCO Daily Check automation
- **Language:** Python 3
- **Main entry:** `src/DCO-DailyCheck.py`
- **Supported systems:** Data Domain (DD), PowerProtect Data Manager (PPDM), Elastic Cloud (ECS), PowerProtect Cyber Recovery (PPCR), Dell Switches (OS10), SonicWall Firewalls (FW-SONICWALL).
- **Configuration:** `config_encrypted.json` (local, gitignored) plus `TEMPLATEconfig.json` (tracked template).
- **Outputs:** JSON/CSV files under `src/files/`, HTML/Excel reports.

## Repository Skills and Conventions

- Repository skills live under `.agents/skills/` (e.g. `git-commit-merge-tag-semver`, `create-change-artifact`, `semver-version-detector`, `git-nuevo-branch-automatico`, `update-module-readme`, `code-review`). Prefer using them when they match the task.
- All git commit messages, tag messages, and artifact contents should be in English.
- Do **not** include AI attribution in commit messages.
- Before any final commit/merge, run the `code-review` skill to surface blockers, warnings and suggestions on the changed code.

## Module README Maintenance

- Whenever a system module under `src/<system>/` is modified, review and update `src/<system>/README.md` to match the code changes.
- Use the `update-module-readme` skill as a guide.
- Keep a common structure: Description, Information collected, DC report, DCI report, Configuration notes.
- Preserve the language of the existing README (e.g. `src/OS10/README.md` is in Spanish).
- Remove obsolete endpoints, file mappings, report tables or configuration fields.
- Add notes for naming conventions, filters or special behavior when they exist (as done for OS10 port status).
- Document the condition that produces each DC summary status value (`OK`, `Warning`, `Critical`, `n/a`) in the DC report section, so users can interpret the report without reading code.
- README updates should be part of the same commit as the code changes, not a separate release.

## Release and Versioning Workflow

1. **Branch:**
   - Start from `main`.
   - Pull latest: `git checkout main && git pull origin main`.
   - Create a dedicated branch: `feature/descriptive-kebab-case-name` for features, `fix/...` for bugs, `refactor/...`, `chore/...`, `docs/...`.
2. **Develop and verify:**
   - Implement changes.
   - Run `python -m py_compile src/DCO-DailyCheck.py src/<system>/<system>*.py` for syntax checks.
   - Use `src/files/json/` sample files for manual function-level testing with a mocked `DCOconfig`.
3. **Version and changelog:**
   - Version lives in `src/DCO-DailyCheck.py` (`__version__` and `CHANGELOG`).
   - Update `CHANGELOG` with new entries grouped under the target version.
   - Use `semver-version-detector` / `update-dco-version-changelog` skills when applicable.
4. **Review central documentation (versioned manuals):**
   - For each release, create/update the corresponding `src/MANUAL_vX.Y.Z.md` file. Do **not** reuse the same `src/MANUAL.md` file across releases; the old manual is preserved as `src/MANUAL_vX.Y.Z.md` for the previous version.
   - Start from the previous versioned manual (e.g. `src/MANUAL_v1.18.0.md` → `src/MANUAL_v1.19.0.md`), update the `**Versión documentada:**` line, and add/modify/remove sections for the changed modules, endpoints, generated JSON/CSV files, requirements, and DC/DCI report contents.
   - Remove or modify obsolete sections; keep the same module/endpoint/report structure used for existing systems.
   - Update `AGENTS.md` when new conventions are discovered that should persist across sessions.
5. **Artifact:**
   - Create or update a Markdown artifact in `src/files/artifacts/` named `vX.Y.Z-descriptive-slug.md`.
   - Use `# MISSION:` for implemented changes or `# PROPOSED PLAN:` for architectural plans.
   - Required sections: Objective / Mission, Analysis / Background, Implementation Details, Modules / Files Updated, Impact and Benefits, Verification, Branch.
6. **Commit, merge and tag:**
   - Stage only tracked/relevant files (`config_encrypted.json` is gitignored and should not be committed).
   - Commit with a Conventional Commit message in English.
   - Push the feature branch.
   - Merge to `main` with `--no-ff`: `git checkout main && git pull origin main && git merge --no-ff feature/...`.
   - Push `main`.
   - Create an annotated tag: `git tag -a vX.Y.Z -m "Release vX.Y.Z"`.
   - Push tags: `git push origin --tags`.

## Code Review

- The `code-review` skill runs before the final commit/merge and produces a structured report with three categories:
  - **Blockers**: objective issues that must be fixed before commit/merge (e.g. `py_compile` failure, `config_encrypted.json` staged, missing module README update, secrets in diff).
  - **Warnings**: issues that should be fixed but can be explicitly waived by the user (e.g. `AGENTS.md` not updated for a new convention, duplicated helper logic).
  - **Suggestions**: optional improvements such as avoiding redundant API calls, using device-relative time, or removing unnecessary comments.
- Keep findings actionable and cite the file/line when possible.
- Only Blockers prevent a commit/merge; Warnings and Suggestions require explicit user confirmation to waive.

## Verification (General)

- **Syntax:** `python -m py_compile src/DCO-DailyCheck.py src/<module>/*.py`
- **Manual module tests:** Import the module from `src/`, mock `DCOconfig` with `filePath`, `save_json`, `save_dataframe_to_csv`, `load_json`, `instanceInfo`, etc., and feed JSON samples from `src/files/json/`.
- **End-to-end:** Run `python src/DCO-DailyCheck.py` with the desired logging level and limit options.

## Configuration Files

- `src/TEMPLATEconfig.json`: Tracked template. New file mappings and instance info examples go here.
  - When a system needs per-instance configuration such as `ports_up`, include an `info` block with an empty list in the instance template (e.g. `"info": {"ports_up": []}`) so `config_tool.py --modify` can edit it immediately.
- `src/config_encrypted.json`: Real per-environment configuration, gitignored. It is generated/updated from `TEMPLATEconfig.json`.
- **Known issue:** `config_tool.py --update` does **not** propagate changed values for existing scalar keys or lists (it only adds/removes keys). Until fixed, update `config_encrypted.json` manually or delete and regenerate from the template.
- **Interactive `--modify` prompts:** Preserve existing values when the user presses Enter. For example, `set_password()` accepts a `keep_current` flag so that an empty password input in `--modify` does not overwrite the stored `encrypted_password`.
- `src/config_encrypted.json` must keep the mapping `interfaces-state -> interfaces_state.json` for OS10 port status.

## OS10 Module Conventions

### Port Status (v1.17.1 onwards)

- **Source of truth:** `ietf-interfaces:interfaces-state` RESTCONF endpoint.
- **Legacy source removed:** `dell-port:ports` is no longer fetched or used for port status.
- **Canonical port name format:** `ethernetX/Y/Z` (matches the API and is close to the CLI `Eth X/Y/Z`).
- **Accepted input formats in `ports_up`:** `ethernetX/Y/Z`, `Eth X/Y/Z`, `eth X/Y/Z`, `phy-ethX/Y/Z` (legacy). All are normalized internally.
- **Breakout sub-ports:** Names like `ethernetX/Y/Z:N` are mapped to the base port `ethernetX/Y/Z`; the base port is considered up if any sub-interface is `oper-status == up`.
- **Output CSV (`port_status.csv`) columns:** `Port name`, `Description`, `Status`, `Expected Status`.
- **Port ordering:** Numeric by slot/port (`1/1/9` before `1/1/10`, `1/1/24` after `1/1/8`).
- **Shared helpers:** Port name normalization and sorting are centralized in `common/functions.py` as `normalize_os10_port_name()` and `os10_port_sort_key()`. Import them from `common.functions` instead of duplicating the logic in `OS10processinfo.py` or `config_tool.py`.
- **Filtering:** Only `iana-if-type:ethernetCsmacd` interfaces are processed; VLANs (`l2vlan`) and LAGs (`ieee8023adLag`) are ignored.

### Files

- `src/OS10/OS10getinfo.py`: Collects data from OS10 switches. Saves `interfaces_state.json` for port status.
- `src/OS10/OS10processinfo.py`: Processes collected JSON into summary CSVs (`systemSummary.csv`, `port_status.csv`, etc.).
- `src/OS10/OS10createreportDCI.py` and `OS10createreportDC.py`: Generate DCI and DC HTML reports from CSVs.
- `src/OS10/README.md`: Documents OS10 calls, reports, and naming conventions.

## FW-SONICWALL Module Conventions

### Port Status (`info.ports_up`)

- **Valid interface identifiers:** `X<n>` (e.g. `X0`, `X22`), `U<n>` (e.g. `U0`), and `MGMT`.
- **API names with labels:** the SonicOS interface names returned by the API include a parenthetical label (`X0(LAN)`, `U0(WAN)`, `MGMT(MGMT)`). `normalize_sonicwall_port_name()` strips the label, trims and uppercases the base name; the original name is preserved as `Display Name` for reporting.
- **Strict validation:** `config_tool.py --modify` rejects arbitrary strings that do not match the valid identifier pattern.
- **Shared helpers:** `normalize_sonicwall_port_name()` and `sonicwall_port_sort_key()` are centralized in `common/functions.py` and reused by `FW-SONICWALLprocessinfo.py` and `config_tool.py`.
- **Generic port editor:** `config_tool.py` uses a `PORT_EDITORS` mapping so `OS10` and `FW-SONICWALL` share the same interactive `ports_up` editor; only the normalizer, sort key and accepted-format hints differ.

### Audit Logs

- **Time window:** filter audit-log entries to the last 7 days relative to the firewall's own `system_time` (read from `system-status.json` or `version.json`), not the local machine clock.
- **Status semantics:** `Critical` if any recent entry has `Status != "Succeeded"`; `Warning` if there are recent successful entries (operator notice); `OK` if no recent entries; `n/a` if no audit data.

### System Logs

- **Primary source:** `GET /api/sonicos/export/log/csv` is the GUI-equivalent export and returns all rows visible in `MONITOR > Logs > System Logs`. Parse the CSV and store the rows as `system_logs.json`.
- **Fallback:** if `export/log/csv` is unavailable or returns an error, fall back to `GET /api/sonicos/reporting/log/view` (which returns a collapsed live view with one recent entry per active event id).
- **Time window:** filter system-log entries to the last 3 days relative to the firewall's `system_time` (audit logs keep 7 days).
- **Timestamps:** SonicWall system-log timestamps may include fractional seconds (`%m/%d/%Y %H:%M:%S.%f`); parse robustly and fall back to `%m/%d/%Y %H:%M:%S` when no fractional part is present.
- **Deduplication:** when using the live view fallback, drop duplicates based on `time`, `id`, `category`, `priority` and `message` before saving `system_logs.csv`. Exported CSV rows are treated as distinct events.
- **Output columns:** `system_logs.csv` and the DCI `System Logs` table contain only `Time`, `ID`, `Category`, `Priority` and `Message`. The raw `system_logs.json` keeps all exported fields.
- **Status semantics:** `Critical` if any log has `Priority == "Error"`; `Warning` if any log has `Priority` in (`"Alert"`, `"Warning"`); otherwise `OK`/`n/a` depending on data.

### Sensitive-Data Redaction

- The `reporting/status/system` endpoint returns `authentication_code` and `registration_code`.
- These fields are popped from the response in `getinfo` before `dcocfg.save_json` is called, and also popped in `process_system_status` as defense in depth, so they are never written to disk or used downstream.

### DC Summary (`systemSummary.csv`)

- Row order: `Firewall Name`, `Serial Number` (from `version.json`), `Firmware Version`, `Uptime`, `Restart Required`, then status rows (`Ports`, `System Logs`, `Audit Logs`).

### DCI Report Tables

- Tables are added only when their CSV is non-empty.
- **Port Status:** rows colored by expected vs actual status (red = expected up / actual down; yellow = expected down / actual up; green = both up).
- **System Logs:** rows colored by `Priority` (`Error` red, `Alert`/`Warning` yellow, `Information`/`Notice`/`Debug` green).
- **Audit Logs:** rows colored by `Status` (`Succeeded` green, any other value red).

### Files

- `src/FW-SONICWALL/FW-SONICWALLgetinfo.py`: Collects data from SonicOS API endpoints.
- `src/FW-SONICWALL/FW-SONICWALLprocessinfo.py`: Processes collected JSON into CSVs (`systemSummary.csv`, `port_status.csv`, `system_logs.csv`, `audit_logs.csv`, etc.).
- `src/FW-SONICWALL/FW-SONICWALLcreatereportDC.py` and `FW-SONICWALLcreatereportDCI.py`: Generate DC and DCI HTML reports from CSVs.
- `src/FW-SONICWALL/README.md`: Documents SonicOS calls, reports, naming conventions and redaction rules.

## General Code Conventions

- Use existing libraries only (pandas, requests, etc.); check `src/` before adding dependencies.
- Avoid introducing new comments unless requested or genuinely necessary.
- Prefer compact code and existing patterns in `common/functions.py`, `common/DCOconfig.py`, and `common/DCOreport.py`.
- Keep secrets and customer credentials out of tracked files.
- Redact sensitive or unnecessary API fields before calling `dcocfg.save_json` so they are never persisted to disk (e.g. SonicWall `authentication_code` / `registration_code`).
- When filtering logs or events by age, prefer the device's own `system_time` (from `system-status.json` or `version.json`) over `datetime.now()` to avoid mismatches caused by clock skew or stale samples.

## Useful Commands

```bash
# Syntax check
python -m py_compile src/DCO-DailyCheck.py src/OS10/OS10getinfo.py src/OS10/OS10processinfo.py

# Run manually with debug logging and limited scope
python src/DCO-DailyCheck.py --log debug --limit OS10/<hostname>

# Check latest tag
git describe --tags --abbrev=0
```

## Notes for Future Work

- `config_tool.py --update` bug: add to fix list when touching configuration tooling.
- Consider a migration path to move legacy `phy-eth` entries in existing `config_encrypted.json` to `ethernet` format (normalization currently handles both).
- When adding new data types, update both `TEMPLATEconfig.json` and the user's `config_encrypted.json` mapping.
