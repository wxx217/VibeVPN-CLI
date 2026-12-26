# VibeVPN Python CLI

**VibeVPN** open-source Linux CLI — pure Python SOCKS5 client (TCP + UDP), no closed binaries.

A distinctive feature of this project: it is not only open-source VPN client code. It also ships with working server addresses, so you can install and connect immediately.

Website: [https://www.vibevpn.me/](https://www.vibevpn.me/)

## Install

```bash
pip install vibevpn-*.whl
# or from source:
# python -m pip install -e .
# pip install -e .
```

On Windows, `pip.exe` is often not on PATH. Use `python -m pip` instead of `pip`.

## Use

First run needs **no login**. The client silently registers this device as a guest, then you can connect.

### Without PATH

If `vibevpn` is not on PATH, run the CLI through Python. The same form works for the other subcommands (`account`, `nodes`, …):

```bash
python -m vibevpn connect
```

### Set PATH

Add the install scripts directory to PATH so the shell can find `vibevpn`.

Check that directory:

```bash
python -c "import sysconfig; print(sysconfig.get_path('scripts'))"
```

- **Windows (PowerShell, current user):**

```powershell
$scripts = python -c "import sysconfig; print(sysconfig.get_path('scripts'))"
$userPath = [Environment]::GetEnvironmentVariable('PATH', 'User')
if ([string]::IsNullOrEmpty($userPath)) { $userPath = '' }
$parts = $userPath.TrimEnd(';') -split ';' | Where-Object { $_ }
if ($parts -notcontains $scripts) {
  $newPath = (($parts + $scripts) -join ';')
  [Environment]::SetEnvironmentVariable('PATH', $newPath, 'User')
}
$env:PATH = "$env:PATH;$scripts"
```

- **Linux / macOS:** add the scripts directory to PATH, then open a new shell. A common location is `~/.local/bin`:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

### With PATH

After PATH includes the scripts directory, run:

```bash
vibevpn connect
```

### Set proxy

After the client is listening on `127.0.0.1:1080`, set the proxy in the shell:

**Windows (PowerShell):**

```powershell
$env:HTTP_PROXY="socks5://127.0.0.1:1080"
$env:HTTPS_PROXY="socks5://127.0.0.1:1080"
$env:ALL_PROXY="socks5://127.0.0.1:1080"
curl https://www.google.com
```

**Linux / macOS:**

```bash
export HTTP_PROXY=socks5://127.0.0.1:1080
export HTTPS_PROXY=socks5://127.0.0.1:1080
export ALL_PROXY=socks5://127.0.0.1:1080
curl https://www.google.com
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
