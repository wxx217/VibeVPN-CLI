# VibeVPN Python CLI

**VibeVPN** open-source Linux CLI — pure Python SOCKS5 client (TCP + UDP), no closed binaries.

A distinctive feature of this project: it is not only open-source VPN client code. It also ships with working server addresses, so you can install and connect immediately.

Website: [https://www.vibevpn.me/](https://www.vibevpn.me/)

## Install

```bash
pip install vibevpn-*.whl
# or from source:
# pip install -e .
```

If pip prints that `vibevpn` was installed into a directory that is **not on PATH**, the shell cannot find the command. Installation still succeeded.

Check the install directory:

```bash
python -c "import sysconfig; print(sysconfig.get_path('scripts'))"
```

Until PATH is updated, run the CLI with Python:

```bash
python -m vibevpn connect
```

To use `vibevpn` directly:

- **Windows (PowerShell, current user):**

```powershell
$scripts = python -c "import sysconfig; print(sysconfig.get_path('scripts'))"
[Environment]::SetEnvironmentVariable(
  'PATH',
  [Environment]::GetEnvironmentVariable('PATH', 'User').TrimEnd(';') + ';' + $scripts,
  'User'
)
```

Close the terminal and open a new one, then run `vibevpn connect`.

- **Linux / macOS:** add the scripts directory to PATH, then open a new shell. A common location is `~/.local/bin`:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

## Use

First run needs **no login**. The client silently registers this device as a guest, then you can connect:

```bash
vibevpn connect
export ALL_PROXY=socks5://127.0.0.1:1080
curl -I --socks5-hostname 127.0.0.1:1080 https://www.google.com/
```

Optional account commands:

```bash
vibevpn account                          # guest / logged-in user, Free|Premium, traffic left
vibevpn register -u NAME -p PASS         # create a user account on this device
vibevpn login -u NAME -p PASS            # login existing account
vibevpn logout                           # back to guest device session
vibevpn nodes                            # list LinFree nodes
```

## Notes

- Ready to use out of the box: default API and node list are built in
- Default node group: `LinFree`
- Default listen: `127.0.0.1:1080`
- Auto-reconnect on by default
- Data: `~/.config/vibevpn/` (`auth.json`, `device.json`, …)
- API: uses plaintext `*_LN` endpoints (e.g. `LoginUser_LN`)

## License

[MIT](LICENSE) © VibeVPN — use in accordance with local law and [VibeVPN terms](https://www.vibevpn.me/).
