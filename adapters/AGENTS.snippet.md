<!-- Paste into your project's AGENTS.md. For tools that read AGENTS.md but not agent skills. -->
## SchemaProof

When the task matches the following, read `.agents/skills/schemaproof/SKILL.md` first and follow it:
Compare two versions of an OpenAPI 3.x spec and report breaking changes, then list text matches for changed fields in Flutter (Dart) and TypeScript/JavaScript clients. Use when changing an API, reviewing an OpenAPI diff, or before releasing a backend change that mobile or web clients depend on. قارن ملف OpenAPI الجديد بالقديم، وراجع التغييرات اللي ممكن تكسر API، وحدد أسطر Dart وTypeScript اللي تحتاج مراجعة قبل الإصدار. Not for migration lock reviews, architecture planning, local secret masking, MENA payment flows, or spreadsheet conversion.

Copy the `schemaproof` skill folder to `.agents/skills/schemaproof/` so the paths above resolve. Run its scripts with `python3 -I` (on Windows: `py -3 -I`); never report a check as passed without the script output.
