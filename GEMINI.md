# SchemaProof

This extension bundles the `schemaproof` agent skill in `skills/schemaproof/`.

Activate the skill when: Compare two versions of an OpenAPI 3.x spec and report breaking changes, then list text matches for changed fields in Flutter (Dart) and TypeScript/JavaScript clients. Use when changing an API, reviewing an OpenAPI diff, or before releasing a backend change that mobile or web clients depend on. قارن ملف OpenAPI الجديد بالقديم، وراجع التغييرات اللي ممكن تكسر API، وحدد أسطر Dart وTypeScript اللي تحتاج مراجعة قبل الإصدار. Not for migration lock reviews, architecture planning, local secret masking, MENA payment flows, or spreadsheet conversion.

Its scripts live in `skills/schemaproof/scripts/` inside this extension's directory. Run them with `python3 -I` from the skill directory (on Windows: `py -3 -I`). They need Python 3.8+ and the standard library only, and make no network calls.

Never report a check as passed unless the script printed that result for the current files.
