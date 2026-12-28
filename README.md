# VibeVPN Python CLI

**VibeVPN** open-source Linux CLI — pure Python SOCKS5 client (TCP + UDP), no closed binaries.

A distinctive feature of this project: it is not only open-source VPN client code. It also ships with working server addresses, so you can install and connect immediately.

Website: [https://www.vibevpn.me/](https://www.vibevpn.me/)

## Install

The built packages are in `dist/`. Install the wheel directly, or rebuild it first.

Install the existing wheel. Use the real filename, or let the shell expand the wildcard:

**Windows (PowerShell)** does not expand `*`, so install the file directly:

```powershell
python -m pip install dist\vibevpn-0.2.3-py3-none-any.whl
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

`connect` prints the VibeVPN CLI banner, then the current account, Free/Premium type, remaining traffic, and selected node, then starts the local SOCKS5 proxy.

By default, request details such as `HTTP Request: POST ...` are hidden. To see them, add `-v` / `--verbose` **before** the subcommand:

```bash
vibevpn -v connect
python -m vibevpn -v connect
```

### Test the proxy

After the client is listening on `127.0.0.1:1080`, send the test request through that SOCKS5 port. Use `socks5h` / `--socks5-hostname` so DNS also goes through the proxy.

**Windows (PowerShell):**

PowerShell maps `curl` to `Invoke-WebRequest`. That cmdlet does not use a `socks5://` proxy from `$env:HTTP_PROXY` / `$env:HTTPS_PROXY` / `$env:ALL_PROXY`, so the request goes out directly. Call `curl.exe` and pass the proxy explicitly:

```powershell
curl.exe -I --socks5-hostname 127.0.0.1:1080 https://www.google.com
```

`curl.exe` can also read `ALL_PROXY` if you set it to `socks5h://`:

```powershell
$env:ALL_PROXY="socks5h://127.0.0.1:1080"
curl.exe -I https://www.google.com
```

**Linux / macOS:**

```bash
curl -I --socks5-hostname 127.0.0.1:1080 https://www.google.com
```

Or:

```bash
export ALL_PROXY=socks5h://127.0.0.1:1080
curl -I https://www.google.com
```

A successful test returns HTTP headers from the target site. Opening a domestic site such as Baidu without the proxy only shows that direct access works.

### Use git through the proxy

Git does not use `127.0.0.1:1080` unless you tell it to. This client is SOCKS5, so use `socks5h://127.0.0.1:1080`. Do not use `http://127.0.0.1:1080`.

One command, without changing git config:

```bash
git -c http.proxy=socks5h://127.0.0.1:1080 push origin main
```

Current PowerShell session only:

```powershell
$env:ALL_PROXY="socks5h://127.0.0.1:1080"
git push origin main
```

Current Linux / macOS shell only:

```bash
export ALL_PROXY=socks5h://127.0.0.1:1080
git push origin main
```

`socks5h` sends DNS through the proxy. The same `http.proxy` setting also works for other HTTPS git commands, such as `git fetch` and `git pull`.

Clear the session variable when you are done:

```powershell
Remove-Item Env:ALL_PROXY
```

```bash
unset ALL_PROXY
```

Confirm the proxy can reach GitHub before pushing:

```powershell
curl.exe -I --socks5-hostname 127.0.0.1:1080 https://github.com
```

```bash
curl -I --socks5-hostname 127.0.0.1:1080 https://github.com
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
- Default listen: `127.0.0.1:1080` (SOCKS5). Point clients at this port; on Windows PowerShell use `curl.exe --socks5-hostname 127.0.0.1:1080`. For git HTTPS remotes, use `git -c http.proxy=socks5h://127.0.0.1:1080 ...`
- Auto-reconnect on by default
- Data: `~/.config/vibevpn/` (`auth.json`, `device.json`, …)
- API: uses plaintext `*_LN` endpoints (e.g. `LoginUser_LN`)
- Logs: default output stays compact; `vibevpn -v <command>` prints request details

## License

[MIT](LICENSE) © VibeVPN — use in accordance with local law and [VibeVPN terms](https://www.vibevpn.me/).
