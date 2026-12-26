<p align="center">
  <img src="docs/assets/companion-bot.svg" alt="VDJ Companion headphone robot" width="180">
</p>

<h1 align="center">VDJ Companion</h1>

> **New in 0.7.0** · [Enable automatic stem saving](docs/LIBRARY-PREVIEW.md#local-downloads-and-saved-stems) and play downloaded tracks in setlist order.
> [Library guide](docs/LIBRARY-PREVIEW.md) · [macOS public beta](docs/MACOS.md)

<p align="center">
  Search YouTube inside VirtualDJ. Drag a result onto a deck. Start mixing.
</p>

<p align="center">
  <a href="https://github.com/rcsy-px/vdj-stream/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/rcsy-px/vdj-stream?style=flat-square&color=e9ad32"></a>
  <img alt="Windows x64" src="https://img.shields.io/badge/Windows-x64-555?style=flat-square">
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-555?style=flat-square"></a>
</p>

<p align="center">
  <a href="https://github.com/rcsy-px/vdj-stream/releases/latest"><strong>Download for Windows</strong></a>
  &nbsp; · &nbsp; <a href="#get-started">Get started</a>
  &nbsp; · &nbsp; <a href="#troubleshooting">Troubleshooting</a>
  &nbsp; · &nbsp; <a href="https://ko-fi.com/rycsypx">Support the project</a>
</p>

VDJ Companion adds a **YouTube source to VirtualDJ's own browser**, with a local
companion service handling search and audio streaming. A retro control panel
shows component status, live logs, and available updates.

- Search and load tracks without leaving VirtualDJ; return to results with **Last search**.
- Choose **YouTube Music · Songs** for music catalogue results, or **Videos** for music videos. No additional login required.
- Save setlists, download audio for offline use, and prepare videos up to 720p.
- [Import a YouTube playlist](docs/LIBRARY-PREVIEW.md#import-a-youtube-playlist) using a shared link or a Google Takeout CSV.
- Browse played tracks from VirtualDJ History.
- Set up with one launcher; no manual plugin copying or build tools required.
- Update the YouTube engine from the control panel when a new version is available.

## Get started

**You'll need:** Windows x64, VirtualDJ with an active Pro license, and an internet connection.

1. **[Download the latest release](https://github.com/rcsy-px/vdj-stream/releases/latest).**
   Choose `vdj-companion-<version>-windows-x64.zip`, then extract it to a folder you plan to keep.
2. **Run `START.bat`.** First launch downloads the required tools, installs the
   plugin, and opens the control panel. Allow the setup to finish.
3. **Restart VirtualDJ**, then select **Online Music → VDJ Companion Source**.
4. **Search for a track and drag a result onto a deck.**

On later sessions, run `START.bat` before using the source. Keep the backend
running while searching or streaming; you can close the browser tab.

### Save space without Chromium

Chromium is an optional backup for YouTube search. To skip its download, open
PowerShell in the extracted folder and run `.\START.bat --no-chromium`.
If Companion is already installed, click **Disable** next to **Chromium** in the
control panel, choose **Shutdown backend**, then run `START.bat`. The launcher
removes Companion’s own Chromium builds. The choice survives updates.

Regular yt-dlp and YouTube Music searches still work. If yt-dlp search fails,
there is no browser fallback. To restore it, click **Enable** and restart with the
launcher, or run `.\START.bat --with-chromium` while Companion is stopped.

## Your control panel

Open **[127.0.0.1:8765](http://127.0.0.1:8765/)** whenever the backend is running.

| Control | What it does |
| --- | --- |
| Component status | Shows whether the backend and required tools are available. |
| Check again | Refreshes the application and yt-dlp update checks. |
| Update yt-dlp | Installs the latest stable YouTube engine when an update is available. |
| Run checks | Tests YouTube search, the fallback when enabled, and audio delivery. |
| Live logs | Shows activity and error details for troubleshooting. |
| Search source | Choose YouTube, YouTube Music Songs, or YouTube Music Videos; then search again in VirtualDJ. |
| Load search results as | Choose audio or prepared video up to 720p. Search again or reopen **Last search** to apply the choice. |
| Import YouTube playlist | Create a new audio or video setlist from a link or an exported playlist. |
| Save new files using | Choose ID-only or track title + ID filenames. Existing files keep their names. |
| Saved stems | [Enable automatic saving](docs/LIBRARY-PREVIEW.md#local-downloads-and-saved-stems) and load downloaded tracks from a local playlist in setlist order or from all downloads. |
| Shutdown backend | Stops the service. Use it when you're finished streaming. |

`STOP.bat` also stops the service. `START-DEBUG.bat` opens a visible console for troubleshooting.

## Keep it up to date

**YouTube engine (yt-dlp):** the panel shows installed and latest versions and
checks periodically. If **Update yt-dlp** appears, click it and wait for completion,
then reload the track in VirtualDJ. YouTube changes can break an older engine.

**VDJ Companion:** when an update is available, close VirtualDJ and click
**Install update & restart**. Companion verifies the download, backs up the old
installation and plugin, installs the update, and restarts. Keep the browser tab
open. Your setlists, downloaded media and settings stay in place. If installation
or startup fails, the updater restores the previous version.

Windows versions **0.3.0 and earlier** need one manual upgrade to a version with
the updater: stop Companion, extract the new ZIP into a permanent folder, copy
`data/library` from the old folder if needed, then run `START.bat`. Subsequent
updates can be installed from the panel. See [Windows update details](docs/WINDOWS-UPDATES.md).

Updates require your click; they are not installed silently. A skipped update
can be restored with **Show skipped update**. Use **Check again** to retry a failed check.

## Troubleshooting

| Problem | What to try |
| --- | --- |
| Source missing in VirtualDJ | Run `START.bat`, restart VirtualDJ, and check that you're signed in with an active Pro license. |
| No search results | Use **Run checks** in the control panel, then inspect **Live logs**. Network restrictions can block both search providers. |
| **Download error / 502** on a deck | Check for a yt-dlp update, install it if available, then reload the track. Use **Run checks** if it still fails. |
| Timeout / 504 or busy / 503 | Wait for an engine update or current requests to finish, then retry. Check your connection if timeouts persist. |
| Control panel won't open | Run `START.bat`, then open [127.0.0.1:8765](http://127.0.0.1:8765/) manually. Use `START-DEBUG.bat` to see startup errors. |
| Port **8765** is already in use | Run `STOP.bat` to stop an existing companion backend. If another app owns the port, close that app before restarting. |

Still stuck? [Open an issue](https://github.com/rcsy-px/vdj-stream/issues) with the
app version, yt-dlp version, and relevant error message. Remove any private data from logs before sharing.

## Privacy & project information

The backend listens only on `127.0.0.1`. No telemetry or separate companion account
is required. Search and streaming contact YouTube; update checks contact GitHub.
Logs and caches stay on your computer.

- **Developers:** [Contributing & builds](CONTRIBUTING.md) · [Architecture](docs/architecture.md) · [Portable tools](docs/portable-tools.md)
- **Releases:** [Changelog](CHANGELOG.md) · [Verify a download](docs/portable-tools.md#verify-a-release-download)
- **Security:** [Report a vulnerability](SECURITY.md)
- **Support:** [Buy me a coffee on Ko-fi](https://ko-fi.com/rycsypx)

An independent, unofficial project, not affiliated with VirtualDJ, Atomix
Productions, Google, or YouTube. Use it in accordance with applicable rights,
licenses, and platform terms. No media is bundled. Released under the [MIT License](LICENSE).
