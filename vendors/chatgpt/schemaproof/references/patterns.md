# Safe ways to change an API contract

- **Rename a field:** ship both names for at least one client release cycle, mark the old one deprecated, remove it only after the clients stopped reading it.
- **Remove a field:** deprecate first (`deprecated: true`), watch real traffic or client versions, then remove in a new API version.
- **Change a type:** add a new field with the new type instead of changing the old one.
- **Make an input required:** keep it optional, apply a server-side default, and require it only in a new version.
- **Narrow a request enum:** keep accepting the old values (map them server-side) and stop documenting them.
- **Expand a response enum:** clients with exhaustive switches may fail; add an `unknown` fallback in clients before the server sends new values.
- **Remove an operation or a success status:** version the endpoint (`/v2/...`) and keep the old one running during migration.
- **Always:** publish a migration note and a removal date before any breaking change.
