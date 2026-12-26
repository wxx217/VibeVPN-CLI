# VibeVPN Python CLI

**VibeVPN** open-source Linux CLI — pure Python SOCKS5 client (TCP + UDP), no closed binaries.

A distinctive feature of this project: it is not only open-source VPN client code. It also ships with working server addresses, so you can install and connect immediately.

Website: [https://www.vibevpn.me/](https://www.vibevpn.me/)

## Install

The built packages are in `dist/`. Install the wheel directly, or rebuild it first.

Install the existing wheel. Use the real filename, or let the shell expand the wildcard:

**Windows (PowerShell)** does not expand `*`, so install the file directly:

```powershell
python -m pip install dist\vibevpn-0.2.2-py3-none-any.whl
# or:
python -m pip install (Get-ChildItem dist\vibevpn-*.whl).FullName
```

**Linux / macOS:**

```bash
python3 -m pip install dist/vibevpn-*.whl
```

Rebuild when needed:

```bash
python -m pip install -U build
python -m build
```

On Windows you can also run `.\scripts\build_release.ps1`. On Linux / macOS, `./scripts/build_release.sh`. Both write `vibevpn-<version>-py3-none-any.whl` and the source archive into `dist/`. The version comes from `vibevpn/version.py`.

From source, without building a wheel:

```bash
python -m pip install -e .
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
