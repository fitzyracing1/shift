# Shift

**Shift** lets you use your Android phone's **Termux** through the [Model Context Protocol](https://modelcontextprotocol.io), so an MCP client (Grok Bot, Claude, Cursor, or any other) can inspect and, only when you allow it, act on the phone.

Everything is Python 3.9+ standard library only, so it installs in Termux without compilers, Rust or wheels. Everything is MIT licensed.

## The four options

| Repo | Option | What it does | Use it when |
| --- | --- | --- | --- |
| [shift-mcp](https://github.com/fitzyracing1/shift-mcp) | 1. Standalone Termux MCP server | MCP server that runs inside Termux over stdio or Streamable HTTP. Default-deny policy, sandboxed files, allowlisted shell, Termux:API wrappers, thermal reader, bearer auth, audit log. | You want the MCP server itself, used locally or over SSH. |
| [shift-connect](https://github.com/fitzyracing1/shift-connect) | 2. Connect your phone as a remote MCP now | Opens a Cloudflare quick tunnel (or prints the Tailscale Funnel command) to a local Streamable HTTP server, verifies `/health` and MCP `initialize`, and prints ready-to-paste client configs. | You want a remote client to reach the phone right now, for this session. |
| [shift-live](https://github.com/fitzyracing1/shift-live) | 3. Always-on live MCP on your phone | Supervises `shift-mcp` and the tunnel, restarts crashed or unhealthy processes with exponential backoff, writes `~/.config/shift-live/status.json`, supports Termux:Boot autostart, and runs a live MCP handshake check. | You want the phone reachable as an MCP all the time. |
| [shift-bridge](https://github.com/fitzyracing1/shift-bridge) | 4. Expose the existing Super phone bridge | MCP adapter (stdio or Streamable HTTP) that forwards to the existing Super phone bridge (`superuser --http`, `127.0.0.1:8765/mcp`) with its bearer token, passing approvals and audit through unchanged. | You already run the Super phone bridge and want it behind a stdio or adapter MCP endpoint. |

## Pick your path

Install Termux from [F-Droid](https://f-droid.org/en/packages/com.termux/), then:

~~~sh
pkg install python git
~~~

**Option 1: standalone server**

~~~sh
pkg install termux-api          # plus the Termux:API app from F-Droid
pip install git+https://github.com/fitzyracing1/shift-mcp
shift-mcp doctor
shift-mcp serve --stdio
~~~

**Option 2: remote connection now**

~~~sh
pkg install cloudflared
pip install git+https://github.com/fitzyracing1/shift-mcp git+https://github.com/fitzyracing1/shift-connect
shift-mcp serve --http --port 8765 &
shift-connect up --verify
~~~

**Option 3: always-on**

~~~sh
pip install git+https://github.com/fitzyracing1/shift-mcp git+https://github.com/fitzyracing1/shift-live
shift-live start
shift-live status
~~~

**Option 4: existing Super phone bridge**

~~~sh
pip install git+https://github.com/fitzyracing1/shift-bridge
shift-bridge status
shift-bridge serve --stdio
~~~

(Until the packages are published to PyPI, install them from GitHub as shown.)

## Helper CLI

This repo includes a small helper, `shift`:

~~~sh
pip install git+https://github.com/fitzyracing1/shift
shift list                 # show the four options
shift check                # check Termux prerequisites (--json for machine output)
shift install connect --dry-run   # print the install command for an option (mcp, connect, live, bridge or 1-4)
shift install live --method clone --dry-run
~~~

Or use the shell installer:

~~~sh
sh scripts/install.sh            # list options
sh scripts/install.sh mcp        # or connect, live, bridge
sh scripts/install.sh check
~~~

## Security overview

- **Default deny.** In `shift-mcp`, read-only tools are on; shell, file writes, notifications, clipboard writes, device actions, location, contacts and SMS are opt-in (`--enable GROUP` or `--enable-all`).
- **Sandbox.** File and shell paths are resolved with `realpath` and must stay inside `--root` (default `$HOME`), including through symlinks.
- **Shell.** Allowlisted read-only commands only, no shell interpreter, metacharacters rejected, timeouts and output limits. `--unsafe-shell` is opt-in and dangerous.
- **Network.** Streamable HTTP binds to `127.0.0.1` and requires a bearer token (stored `0600`). Non-loopback binds need `--allow-remote-bind`. A tunnel URL is public, so keep the token private and enable only the tool groups you need.
- **Bridge token.** `shift-bridge` reads the Super bridge token from `~/.superuser/token` or `SUPER_PHONE_TOKEN` and never prints it.
- **Audit.** `shift-mcp` writes a `0600` JSONL audit log with redacted arguments.

## Development

~~~sh
python3 -m unittest discover -s tests -v
~~~

## License

MIT (c) 2026 Joshua Almeida (fitzyracing1)
