# VDJ Companion for macOS 0.7.0 beta 1

Public beta for **Apple Silicon and Intel** on macOS 14 or later.

VirtualDJ can save stems after the first separation and reuse them the next time you load the same local track. Companion now lets you enable this setting and keeps your downloaded tracks in setlist order.

## Use saved stems

1. Download the audio or video versions in your setlist. Wait for them to show as **ready**.
2. Quit VirtualDJ. In Companion, open **Library & Setlists → Downloads → Saved stems**. If saving is **Manual**, click **Enable automatic saving** and confirm. You can also set **stemsSavedStems → Automatic** in VirtualDJ Options.
3. Click **Open playlist folder**. In VirtualDJ, browse to **Companion Setlist.m3u8** for your active setlist or **Companion Downloads.m3u8** for all downloads.
4. Load a track and let separation finish. For future plays, load the same file from either local playlist. **Online search and source entries stay separate.**

Automatic saving applies across VirtualDJ and uses extra disk space. Companion backs up the settings file before making a change. To start separation on load, set **stemsRealtimeSeparation → Always** in VirtualDJ. Companion leaves this option alone.

**Stem file found** means a stem file exists beside the download. Companion doesn't scan custom stems folders. [Saved stems guide](https://github.com/rcsy-px/vdj-stream/blob/macos-v0.7.0-beta.1/docs/LIBRARY-PREVIEW.md#local-downloads-and-saved-stems)

## Other fixes

- Retry empty downloads and cancel the right job when both audio and video are queued.
- Import Takeout playlists when the video ID is in a different column.
- Show the panel logo when using a custom data folder.

## Install or update

- **Existing users** can quit VirtualDJ and click **Install update & restart** in Companion.
- **New users** can extract `vdj-companion-0.7.0-beta.1-macos-universal.zip` to a permanent folder and run **START.command**.

This beta uses ad hoc signing and has no Apple notarization. See the [Mac guide](https://github.com/rcsy-px/vdj-stream/blob/macos-v0.7.0-beta.1/docs/MACOS.md) for setup and approval steps. Automated checks cover both Mac architectures. The runners do not have VirtualDJ installed, so feedback on saving and reloading stems in Mac VirtualDJ is welcome.
