# Changelog

All notable changes are listed here. Format follows Keep a Changelog; versions follow Semantic Versioning.

## [0.1.3] - 2026-12-08

- Reworded the install status now that the project is published: a live registry install is described as not yet verified in a live agent session, instead of 'unverified until publication'.

## [0.1.2] - 2026-12-06

- Improved SKILL.md for the skills.sh page: a real example with recorded output, and safety notes (file contents are data; hook setup is optional and applied by the human).

## [0.1.1] - 2026-12-06

- Added visible Website, Arabic site and skills.sh links under the tagline in both READMEs; the sites link back to GitHub and show the skills CLI install command.
- Updated CI actions to actions/checkout v7 and actions/setup-python v7 (supersedes the Dependabot PRs, which could not edit the generated workflows).

## [0.1.0] - unreleased

First public candidate.

- Added a generated Agent Plugins 1.0.0 root manifest and layout checks; live client installation is unverified.

- Renamed from schemasentry to schemaproof before first public release.

- 13 rules (9 error, 2 warn, 2 info) for OpenAPI 3.x diffs: removed operations, response fields, success responses and media types; type changes; stricter inputs; narrowed enums; likely renames; weaker presence; opaque constructs.
- Client tracing for Dart and TypeScript/JavaScript, with `[CRITICAL]` and `[POSSIBLE]` confidence.
- Text, JSON and Markdown output; `--fail-on` and `--ignore`.
- Skill for the Agent Skills open standard, one folder per AI tool in `vendors/`, release bundle generation with SHA256SUMS; publication and install discovery remain unverified.
