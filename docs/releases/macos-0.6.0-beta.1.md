# VDJ Companion for macOS 0.6.0 beta 1

Public beta for **Apple Silicon and Intel** on macOS 14 or later.

## Bring your YouTube playlists into VirtualDJ

1. Open **Library & Setlists → Import YouTube playlist**.
2. Paste a public or unlisted YouTube or YouTube Music playlist link. For a private playlist, choose **Google Takeout CSV** and select one exported playlist file.
3. Choose **Audio** or **Video**, click **Import as setlist**, then reopen **VDJ Companion Source** in VirtualDJ.

Each import creates a new setlist with up to 500 tracks. It doesn't download media or sync future changes. CSV import works offline, with optional title lookup on YouTube. Companion doesn't sign in to Google, so videos that require a login remain unavailable. [Playlist guide](https://github.com/rcsy-px/vdj-stream/blob/macos-v0.6.0-beta.1/docs/LIBRARY-PREVIEW.md#import-a-youtube-playlist)

## Save disk space

Click **Disable** next to Chromium, choose **Shutdown backend**, then run **START.command**. Companion removes its own Chromium builds and remembers your choice. Regular yt-dlp and YouTube Music searches still work. Click **Enable** and restart to restore backup search.

## Install or update

- **Existing users** can quit VirtualDJ and click **Install update & restart** in Companion. Settings, downloads and setlists are preserved.
- **New users** can extract `vdj-companion-0.6.0-beta.1-macos-universal.zip` to a permanent folder and run **START.command**. To skip the browser download, run `./START.command --no-chromium` in Terminal from that folder.

This beta uses ad hoc signing and has no Apple notarization. See the [Mac guide](https://github.com/rcsy-px/vdj-stream/blob/macos-v0.6.0-beta.1/docs/MACOS.md) for setup and macOS approval steps.

Automated checks cover the universal plugin, installation, Chromium startup, removal and updates on both Mac architectures. The test machines do not run VirtualDJ itself. Feedback on deck playback and browsing imported setlists in Mac VirtualDJ is welcome.
