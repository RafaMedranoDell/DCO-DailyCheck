name: create-change-artifact
description: Runs before every commit/merge/release. Creates a professional Markdown artifact in "src/files/artifacts/" named "vX.Y.Z-descriptive-name.md" (all in English). Follows the exact style of existing artifacts: focused on mission, analysis, design decisions, code examples, impact and verification.

# Skill: Create Change Artifact (Before Commit)

## When it activates
Automatically before any commit, merge to main or release.

## Mandatory Procedure (exact order)

1. **Ensure folder**  
   `mkdir -p src/files/artifacts` if needed.

2. **Get version**  
   Activate `semver-version-detector` to obtain the confirmed semantic version.

3. **Generate filename**  
   `vX.Y.Z-clear-english-slug.md` (e.g. v1.10.0-fix-ppcr-19.22-iam-authentication.md)

4. **Create content (strict style)**  
   Use title: `# MISSION: Brief and precise description` (or `# PROPOSED PLAN:` when architectural).  

   Required sections (adapt as needed, keep concise and professional):

   - **Objective / Mission**  
     One or two clear sentences explaining the goal and the problem solved.

   - **Analysis / Background**  
     Root cause, research findings, why the issue appeared (reference version 19.22, IAM changes, etc.).

   - **Implementation Details**  
     Explain design decisions, why this approach was chosen, centralized reuse, respect for existing patterns.  
     Include short, relevant code snippets (not full diffs).

   - **Modules / Files Updated**  
     List each file with 1-3 bullet points describing what was changed and why.

   - **Impact and Benefits**  
     - No side effects  
     - Maintainability, reliability, cleanliness  
     - How it fits the existing codebase

   - **Verification**  
     Summary of tests, syntax checks, manual validation performed.

   - **Branch**  
     `feature/xxx` or the actual branch name.

   All content in clear, professional English. Focus on reasoning and “why”, not line-by-line changes.

5. **Save and stage**  
   Path: `src/files/artifacts/vX.Y.Z-... .md`  
   `git add` the file.

6. **Confirmation**  
   Show the exact path and a short message: “Artifact created following project style.”