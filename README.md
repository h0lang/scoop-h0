# Project H0 Scoop bucket

Install the H0 compiler and standalone tools on Windows x64 with [Scoop](https://scoop.sh/).

```powershell
scoop bucket add h0 https://github.com/h0lang/scoop-h0
scoop install h0/h0
scoop install h0/h0-jq
scoop install h0/h0-grep
scoop install h0/h0-sql h0/h0-wasm h0/h0-zip
```

| Package | Command | Purpose |
| --- | --- | --- |
| `h0/h0` | `h0` | Native compiler, CLI, and examples |
| `h0/h0-grep` | `h0-grep` | Basic and extended regex, fixed strings and context output |
| `h0/h0-jq` | `h0-jq` | JSON queries and transformations |
| `h0/h0-mcp` | `h0-mcp` | Five local MCP tools over stdio |
| `h0/h0-md` | `h0-md` | Markdown to HTML |
| `h0/h0-redis` | `h0-redis` | RESP2 key-value server |
| `h0/h0-sql` | `h0-sql` | SQL queries over in-memory tables |
| `h0/h0-wasm` | `h0-wasm` | WebAssembly execution and module inspection |
| `h0/h0-zip` | `h0-zip` | ZIP creation, listing, testing and extraction |

The `h0-grep` package now installs [v0.2.3](https://github.com/h0lang/h0-grep/releases/tag/v0.2.3), accepting a literal closing bracket as the first bracket-expression item for BRE and ERE. Installed-command smoke checks cover negation, POSIX classes and incomplete-class rejection while retaining the existing search and whole-word checks. The exact-limit EOF correction from 0.2.2 is retained. Existing users can refresh the bucket and upgrade with `scoop update`, then `scoop update h0-grep`.

The `h0-md` package installs [v0.1.3](https://github.com/h0lang/h0-md/releases/tag/v0.1.3). Installed-command smoke preserves the UTF-8 BOM checks and verifies that an exactly 64 MiB document renders completely from stdin and a file, while one additional byte is rejected in both modes. This is a bounded package check, separate from the native full regression harness. Existing users can run `scoop update`, then `scoop update h0-md`.

The `h0` package version `0.1.1.4` installs the [v0.1.1 native bundle r4](https://github.com/h0lang/h0/releases/download/v0.1.1/h0-native-windows-x64-2026-12-09-r4.zip) from [source 1e06f564](https://github.com/h0lang/h0/tree/1e06f5645d43384cc023d668a67312fc46a072d1). This packaging revision includes available native check diagnostics on failed `h0 build` and `h0 run` compilations while preserving the original exit status. R4 also rejects invalid native check arguments with exit 2 and exact option/target spellings. Installed-shim regressions cover unsupported options, missing operands and a bad target followed by a valid one, in addition to the selected unknown-call E103 case and hint; it is not a new compiler semantic version. Existing users can run `scoop update`, then `scoop update h0`.

Run `h0 --help` after installing the compiler. See the [H0 CLI starter](https://github.com/h0lang/h0-cli-starter) for a project that checks and builds H0 source.

The manifests pin versioned GitHub release URLs and SHA256 hashes. Visit each tool's repository for usage and platform details. The [release inventory](https://github.com/h0lang/h0/releases/download/v0.1.1/h0-current-release-facts-2026-12-02.md) also links Linux downloads.

The `h0-mcp` package installs [native v0.1.11](https://github.com/h0lang/h0-mcp/releases/tag/v0.1.11), exposing SHA-256, Base64 encoding, canonical Base64 decoding into UTF-8 text, H0 source Merkle roots and C ABI layout. The installed-command smoke checks five-tool discovery, a decode reference, invalid pad-bit rejection and same-session recovery. It retains the initialization, input-limit, envelope and C ABI checks, plus an exactly 65,536-byte token-rich valid frame and recovery ping. Existing users can refresh the bucket with `scoop update`, then run `scoop update h0-mcp`.

The `h0-redis` package installs [v0.2.0](https://github.com/h0lang/h0-redis/releases/tag/v0.2.0). The installed-command smoke covers Hash fields and selection between isolated databases in addition to PING/SET/GET. Existing users can refresh the bucket with `scoop update`, then run `scoop update h0-redis`.

For MCP, point your client's stdio command to the installed executable using the [client setup guide](https://github.com/h0lang/h0-mcp#connect-an-mcp-client).

The `h0-jq` package installs [v0.2.5](https://github.com/h0lang/h0-jq/releases/tag/v0.2.5). Installed-command checks cover exact decoded duplicate keys and length behavior through stdin and files, retaining earlier smoke checks. Existing users can run `scoop update`, then `scoop update h0-jq`.

This project-owned bucket provides eight native utilities plus the compiler, nine packages in total. It is separate from Scoop's official buckets. Packages here target Windows x64.

The SQL, WebAssembly and ZIP packages install their versioned v0.1.0 executables. Installed-shim checks create and query SQL rows through command arguments and stdin, execute and inspect a WebAssembly export, and create a DEFLATE ZIP verified against Python's independent ZIP reader and CRC-32 implementation. These bounded package checks do not claim complete SQL, WASI or archive-format compatibility. Native binaries are standalone; Python is a CI test dependency.
