# Changelog

All notable changes to the **VibeVPN** Python CLI are documented here.

## [0.2.3] — 2026-12-28

### Changed
- `vibevpn connect` now queries and prints account type and remaining traffic
- Connect proxy hints now match README: `--socks5-hostname` and `ALL_PROXY=socks5h://...`
- `connect` prints a VibeVPN CLI banner, then one combined account/node block
- Default logs hide per-request HTTP lines so startup output stays together

## [0.2.2] — 2026-11-24

### Changed
- Open-source client API path is plaintext
- All API names are sent with ``_LN`` suffix (e.g. `LoginUser_LN`)
- Default node group is `LinFree`

## [0.2.1] — 2026-11-24

### Added
- Silent guest device registration on first use (`RegisterUser`) — connect without login
- User account registration via `UpdateUserNameAndPW` (`vibevpn register`)
- `vibevpn account` — show login state, Free/Premium, remaining traffic
- Logout returns to a fresh guest device session

### Changed
- README flow: connect-first; login/register optional

## [0.2.0] — 2026-11-24

### Added
- OT UDP via SOCKS5 `UDP ASSOCIATE` (`UDP-Tunnel: true`)
- Auto-reconnect for fatal connect/session errors (default on)
- `--failover` to rotate nodes on reconnect; `--no-reconnect` to disable
- UDP WebSocket auto-heal when the tunnel drops
- Packaging: wheel/sdist build script, GitHub Actions CI + release workflow
- `examples/test_udp_dns.py` DNS smoke test

### Changed
- Local SOCKS5 now supports TCP + UDP
- Removed public group-listing CLI/API from the open-source client
- README usage flow simplified to login → connect
- Development status marked Beta

## [0.1.0] — 2026-11-24

### Added
- Initial public VibeVPN Linux CLI
- Login / nodes against VibeVPN APIs
- Pure-Python OT TCP SOCKS5 proxy
- MIT license and GitHub-oriented docs
