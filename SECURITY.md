# Security Policy — VibeVPN Python CLI

## Supported versions

| Version | Supported |
|---------|-----------|
| 0.2.x   | Yes       |
| 0.1.x   | Best-effort |

## Reporting a vulnerability

Please **do not** open a public GitHub issue for security problems that could expose VibeVPN users.

Email security reports to the maintainers via the contact channels listed on [https://www.vibevpn.me/](https://www.vibevpn.me/), and include:

- Affected version / commit
- Reproduction steps
- Impact assessment

We will acknowledge receipt and work on a fix as quickly as practical.

## Safe usage notes

- Keep `~/.config/vibevpn/auth.json` private (`0600`).
- Never use `--disable-tls` except on trusted local test networks.
- Treat node passwords and API tokens as secrets.
- This client implements a **local SOCKS5 proxy**, not a kernel TUN VPN. Applications must be configured to use the proxy.

## Open-source API transport

This open-source CLI calls backend APIs with a ``_LN`` name suffix and **plaintext**
request/response bodies. Prefer HTTPS on the server for ``*_LN`` endpoints when possible.
