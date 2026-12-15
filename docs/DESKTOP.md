# Desktop app: install, update, remove

The installed Daedalus (from a GitHub release or `./daedalus.sh package`) is
the same app as `./daedalus.sh start`, in its own window. Building it and the
release workflow are in the main [`README.md`](../README.md#desktop-app).

## Where things are

| What | Windows | Linux |
|:--|:--|:--|
| Program | `%LOCALAPPDATA%\Programs\Daedalus` | `/opt/daedalus` |
| Your data | `%LOCALAPPDATA%\Daedalus` | `~/.local/share/daedalus` |
| Ollama | `%LOCALAPPDATA%\Programs\Ollama` | `/usr/local/bin/ollama` + a `ollama` service |
| Ollama's models | `%USERPROFILE%\.ollama` | `/usr/share/ollama/.ollama` (service) or `~/.ollama` |

The data folder holds everything Daedalus writes: the databases (chat, prefs,
sensor readings, audit log, corpus), the vector store, the knowledge graph,
`secret.key` (the key for stored API keys), `desktop.json` (the port) and the logs.

## MainUI

The desktop app listens on **`http://localhost:8765`** (the dev server uses 8000).
MainUI finds either one by itself. Settings →
Rig connection shows the address for the install you have open.

## Updating

Installed apps check `github.com/No0bmazt3r/daedalus-releases` at launch and
every 6 hours. When a newer version is out, a card in the top-right corner offers it:

- **Windows:** **Update now** downloads the installer and checks it against
  `SHA256SUMS.txt`. Daedalus then closes, updates silently and opens again.
  **Later** hides that version until the next one is out.
- **Linux:** **Download** opens the release page; the card shows the
  `sudo apt install ./daedalus_x.y.z_amd64.deb` line to copy.

The data folder is never touched. Database migrations run on the next launch.
Settings → General → **Check for updates** turns the check off. When it's off,
Daedalus never contacts GitHub, and you install new versions by hand the same way.
The evaluation (`cli_eval`) runs from a source checkout, so an update to the
installed app can't change a run that's in progress.

## Publishing releases

Pushing a tag is the rollout: `.github/workflows/release.yml` tests everything,
builds and smoke-tests both installers, then publishes them on the public
releases repo. The source stays private, and only the installers and checksums
are public. One-time setup:

1. On GitHub, create the **public** repo `No0bmazt3r/daedalus-releases` with a
   README. It needs one commit, because a release needs a branch to tag.
2. Settings → Developer settings → Fine-grained tokens → **Generate new token**.
   Repository access: only `daedalus-releases`. Permissions: **Contents: Read and write**.
   Give it an expiry you will remember (it is the only thing to renew).
3. In this repo: Settings → Secrets and variables → Actions → **New repository
   secret**. Name it `RELEASES_TOKEN` and paste the token.

Then, for each release, bump `version="x.y.z"` in `backend/app/main.py`, commit,
`git tag vx.y.z && git push origin vx.y.z`. The run page's summary lists every
test suite with its count, both smoke tests and the release link.

The installers aren't code-signed, so Windows SmartScreen warns on the first run
("More info → Run anyway"). Only a code-signing certificate removes that, and even
then it shows until the certificate builds reputation.

## Removing everything

**Windows:** Settings → Apps → Installed apps → Daedalus → **Uninstall**. The
uninstaller asks two questions, and both default to **No**:

1. *Also delete your Daedalus data?* removes `%LOCALAPPDATA%\Daedalus`.
2. *Also uninstall Ollama and every model it downloaded?* stops Ollama, runs its
   uninstaller and deletes `%USERPROFILE%\.ollama`. It's only asked when Ollama is installed.

Answer Yes to both and nothing of Daedalus or Ollama is left. A silent uninstall
(`unins000.exe /VERYSILENT`, used by updates and CI) asks nothing and keeps everything.

**Linux:** one command asks before each part (data, then Ollama and its models,
then the app):

```bash
daedalus --uninstall-everything
```

**To start fresh but keep the app,** delete only the data folder. The next
launch starts empty: no documents, no graph nodes, no readings.

<details><summary>By hand, without the prompts</summary>

```powershell
# Windows (PowerShell): close Daedalus and quit Ollama from the tray first
& "$env:LOCALAPPDATA\Programs\Daedalus\unins000.exe" /VERYSILENT
Remove-Item -Recurse -Force "$env:LOCALAPPDATA\Daedalus"
& "$env:LOCALAPPDATA\Programs\Ollama\unins000.exe" /VERYSILENT
Remove-Item -Recurse -Force "$env:USERPROFILE\.ollama", "$env:LOCALAPPDATA\Ollama" -ErrorAction SilentlyContinue
```

```bash
# Linux
sudo apt remove daedalus && rm -r ~/.local/share/daedalus
sudo systemctl disable --now ollama
sudo rm -rf /etc/systemd/system/ollama.service /usr/local/bin/ollama /usr/local/lib/ollama /usr/share/ollama ~/.ollama
sudo userdel ollama; sudo groupdel ollama
```

</details>
