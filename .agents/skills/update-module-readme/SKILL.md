name: update-module-readme
description: Ensures module README.md files stay accurate, complete and follow a common structure whenever code under src/<system>/ is modified.

# Skill: Update Module README

## When to activate

Activate this skill whenever:
- Code under `src/<system>/` is modified, added or removed.
- A new REST endpoint, CSV output, report section or configuration field is introduced for a system module.
- The user asks to review or update a module's README.

## Mandatory procedure

1. **Identify the affected module(s)**
   - Use `git status --short` or the user request to find changed files.
   - Map each changed file to its system module directory, e.g. `src/OS10/...` → `OS10`.

2. **Read the module README**
   - Open `src/<system>/README.md`.
   - If it does not exist, create it.

3. **Read the code changes**
   - Open the modified Python files and understand what changed.
   - Pay special attention to:
     - New or removed REST API calls (`OS10getinfo.py`, `<system>getinfo.py`).
     - New or changed JSON data used by processing functions.
     - New or removed CSV outputs (`dcocfg.save_dataframe_to_csv`).
     - New or changed report tables (`<system>createreportDC.py`, `<system>createreportDCI.py`).
     - New or changed `info` fields in `TEMPLATEconfig.json` or `config_encrypted.json`.

4. **Update the README to match the code**
   - Remove any information that no longer applies.
   - Add new endpoints, outputs, report tables or configuration fields.
   - Correct descriptions that have changed.
   - Preserve the language and tone of the existing README (do not switch from Spanish to English or vice versa unless asked).

5. **Follow the common README structure**

   Use this outline, adapting each section to the module:

   ```markdown
   # <System> Daily Check

   ## Description
   Brief explanation of what this module checks and why.

   ## Information collected
   For each REST endpoint / data source:
   - **Call**: `model:endpoint` (e.g. `dell-system:system`).
   - **Purpose**: why the data is collected.
   - **What it obtains**: key fields, counters, states.
   - **Notes**: optional details (naming conventions, filters, sub-port handling, descriptions).

   ## DC report (consolidated summary)
   Table with one row per aspect and its meaning.

   ## DCI report (detailed report)
   List of tables included and what each one shows.

   ## Configuration notes
   Relevant `info` fields or file mappings for this module.
   ```

6. **Keep it visual but complete**
   - Use headings and bullet points.
   - Avoid tables unless they genuinely condense information without losing meaning.
   - For dense configuration or naming rules, a small table can be helpful.

7. **Review for obsolete content**
   - Search the README for endpoint names, file names or field names that no longer exist in the code.
   - Delete or rephrase them.

8. **Final check**
   - Run `python -m py_compile` on the module scripts to ensure no syntax errors were introduced while editing.
   - Confirm the README renders correctly in a Markdown viewer.

## Example

When updating OS10 port status from `dell-port:ports` to `ietf-interfaces:interfaces-state`:

- Change the endpoint in the "Information collected" section.
- Add a "Notes" subsection for:
  - Canonical port naming (`ethernetX/Y/Z`).
  - Accepted input formats (`Eth X/Y/Z`, `eth X/Y/Z`, `phy-ethX/Y/Z`).
  - Breakout sub-port grouping.
  - Physical-only filtering and description column.
- Update the "DC report" and "DCI report" sections if their content changed.

## Important rules

- Never assume the README is up to date; always verify against code.
- Do not add unnecessary comments or verbose explanations.
- Keep the same language as the rest of the README.
- Do not commit README-only changes as a release by themselves; include them in the same commit as the code changes.
