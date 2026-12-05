# Changelog

All notable changes are listed here. Format follows Keep a Changelog; versions follow Semantic Versioning.

## [0.1.0] - unreleased

First public candidate.

- Added a generated Agent Plugins 1.0.0 root manifest and layout checks; live client installation is unverified.

- Renamed from schemasentry to schemaproof before first public release.

- 13 rules (9 error, 2 warn, 2 info) for OpenAPI 3.x diffs: removed operations, response fields, success responses and media types; type changes; stricter inputs; narrowed enums; likely renames; weaker presence; opaque constructs.
- Client tracing for Dart and TypeScript/JavaScript, with `[CRITICAL]` and `[POSSIBLE]` confidence.
- Text, JSON and Markdown output; `--fail-on` and `--ignore`.
- Skill for the Agent Skills open standard, one folder per AI tool in `vendors/`, release bundle generation with SHA256SUMS; publication and install discovery remain unverified.
