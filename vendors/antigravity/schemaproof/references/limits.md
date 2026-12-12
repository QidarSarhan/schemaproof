# What SchemaProof cannot see

- It reads OpenAPI 3.x only. Swagger 2, GraphQL, gRPC and AsyncAPI are not supported.
- YAML is read by a small built-in reader for the common subset. Anything unsupported (anchors, aliases, merge keys, multi-line flow collections, duplicate keys, unquoted `null` or `true` keys) stops with an error; where the reader knows the line it says which. Convert with a YAML to JSON tool instead of guessing. JSON with duplicate keys is rejected too. Specs over 20 MB are refused.
- References to other files or URLs are not followed (rule SS-90 warns). Bundle the spec into one file first.
- `oneOf` and `anyOf` are compared as sets of alternatives after references are resolved. A changed alternative is a warning, not a precise diff; dropping an accepted alternative from a request is an error. `discriminator` rules are not compared.
- Constraints on requests are compared (bounds, `pattern`, `uniqueItems`, `multipleOf`, `additionalProperties: false`, `items: false`); `prefixItems`, `if/then/else`, `not`, `dependentRequired` and conditional schemas are not.
- An explicit status code that overrides a wildcard (`200` beside `2XX`) or `default` is not compared against the wildcard it overrides.
- Heavily shared references can multiply when expanded; very large expansions stop with an error instead of hanging.
- Each spec must be a regular file of up to 20 MiB. Client tracing reads regular `.dart`, `.ts`, `.tsx` and `.js` files of up to 1 MiB each. An oversized or nonregular input, or a client file that resolves outside its scan directory, produces an input error and exit code 2.
- Client tracing matches field names in quoted keys, property declarations and (after the last class or interface declaration whose name looks like the model, even outside its scope) member access. Comments are skipped; text inside string literals still matches. It is not a compiler, so a hit is a lead and a miss is not proof of safety.
- Serialized-name mappings such as `@JsonKey(name: 'order_id') orderId` are not followed to the code that reads `orderId`. Generated files (`.g.dart`, `.freezed.dart`, a `generated` folder) are read like any other file, listed after hand-written ones and marked; there is no list cap per file, only 50 hits per finding.
- Plain multi-line YAML scalars (a long text continued on the next lines without `|` or `>`) are not supported; use a block scalar or quotes.
- snake_case and kebab-case field names are also searched in camelCase form (`order_id` and `orderId`). Fields shorter than 2 characters are not traced, and rules about added or tightened request fields (SS-04) are not traced.
- It does not know which API versions are deployed or which client versions are in the field.
- Response header changes on compared response statuses, removed or relocated request parameters, effective security requirement changes (including root inheritance and operation overrides), operation callback changes and root webhook changes produce SS-90 review warnings, not semantic compatibility verdicts. Unchanged constructs stay quiet; referenced callback/webhook payloads are not expanded for this check. Parameter additions retain the existing required-input checks. Servers, operationId and discriminator can still change without findings. Use a full OpenAPI comparator for these constructs.
- readOnly/writeOnly request/response direction is ignored: adding a required readOnly request field or removing a writeOnly response field can produce false positives.
- Media types are compared literally: adding charset=utf-8 to application/json can be reported as removal (SS-10).
- A clean run is not proof of compatibility. Keep contract tests against a real server.
