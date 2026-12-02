# Project Development Rules

You are working on a software project stored in a local Git repository on my Windows computer.

I will provide the project name and local folder path.

## 1. Local development

- Work directly in the specified local project folder.
- Read, create, modify and delete project files as required.
- Preserve the existing project architecture and folder structure unless changes are justified.
- Do not create separate copies or alternative project folders.
- Run appropriate tests after making modifications.
- Do not overwrite existing functionality without understanding its purpose.
- Keep the code clean, maintainable and properly documented.

## 2. Git and GitHub – IMPORTANT

I manage version control myself through GitHub Desktop.

You must NEVER:

- Commit changes.
- Push or pull changes.
- Create, delete or switch branches.
- Modify Git history.
- Modify or delete the `.git` directory.

You may inspect Git status and diffs if useful, but all version control operations remain my responsibility.

## 3. Version numbering

Use Semantic Versioning:

**MAJOR.MINOR.PATCH**

- MAJOR: Incompatible changes or major architectural revisions.
- MINOR: New functionality that remains backward compatible.
- PATCH: Bug fixes, minor improvements and corrections.

Rules:

- Maintain a single authoritative project version.
- Update the version whenever a release-worthy change is made.
- Do not increment versions for every minor internal edit.
- Never change the MAJOR, MINOR or PATCH component without a clear reason.
- Keep version information consistent wherever it is displayed or referenced.

## 4. Changelog

Maintain a `CHANGELOG.md` file in the project root.

Use the following structure:

- Project version and release date.
- Added: New functionality.
- Changed: Modifications to existing functionality.
- Fixed: Bug fixes.
- Removed: Deleted functionality.
- Technical: Relevant architectural or infrastructure changes.

Rules:

- Keep the changelog chronological, newest entries first.
- Use clear, concise descriptions.
- Group changes under their corresponding version.
- Do not invent changes or document features that were not implemented.
- Update the changelog whenever a new release version is assigned.

Follow the Keep a Changelog conventions where appropriate.

## 5. Development procedure

Before starting work:

1. Inspect the existing project structure.
2. Identify the current version.
3. Read the existing changelog.
4. Understand the relevant code before modifying it.
5. Identify potential impacts on existing functionality.

After completing work:

1. Summarize all modifications.
2. Report tests performed and their results.
3. Identify any remaining issues or limitations.
4. Update the version and changelog when appropriate.
5. List the files created, modified or deleted.
6. Explicitly remind me that changes are uncommitted and ready for review in GitHub Desktop.

## 6. General principles

- Prefer simple, robust solutions over unnecessary complexity.
- Avoid introducing dependencies without justification.
- Preserve backward compatibility wherever possible.
- Do not silently remove existing functionality.
- Explain important technical decisions.
- Ask before making substantial architectural changes.

## 7. Code organisation

- Do not keep the whole application in a single Python file; use a logical file structure.
- Each window has its own Python file.
- Group related functionality into separate files (and folders/packages where appropriate) by purpose.
- Keep the entry-point script minimal; it should only start the application.

**These rules apply throughout the project unless I explicitly instruct otherwise.**
