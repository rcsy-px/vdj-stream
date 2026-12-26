# Library, setlists and video

The macOS build remains a public beta. Real-device VirtualDJ testing is still needed.

## Open your library

Start the copy of Companion that holds your downloads and setlists. Use
`START.bat` on Windows or [`START.command` on macOS](MACOS.md#download-and-start-companion).
Open **Library & Setlists** at [127.0.0.1:8765](http://127.0.0.1:8765/).
Only one backend can use this port at a time.

An in-app update keeps your library. If moving to a fresh installation,
stop Companion and copy the whole `data/library` folder into the new
installation's `data` folder before first launch.

## Search source and Last search

In **Library & Setlists → Search source**, choose:

- **YouTube:** the original broad search, including remixes and other uploads.
- **YouTube Music · Songs:** search the public music catalogue with artist, duration and cover metadata.
- **YouTube Music · Videos:** search YouTube Music's video results.

The choice persists across restarts and works on Windows and macOS without an
additional login. Search again in VirtualDJ after changing it. Existing Last
search results stay available until the next successful search. Cached results
are kept separate by source; a Music error does not silently switch to YouTube.
Retry or select YouTube if Music is unavailable.

**Search source** and **Load search results as** are independent. Any source
can load audio or prepare video. Songs may only have a still cover. Choose Videos
when looking for music videos. Search access does not guarantee that every
result is available for playback in your region.

The **Last search** source folder restores the latest successful search results
without repeating the online search, even after a backend restart. Switching to
downloads or setlists does not clear them. A successful search with no matches
replaces the saved list with an empty list; a failed search leaves it intact.
The plugin also returns this list when VirtualDJ requests an empty search or the
root folder. Whether returning to the source root triggers this callback depends
on VirtualDJ. The search box text itself is controlled by VirtualDJ.

## Setlists

In the control panel's **Library & Setlists** section, create a named setlist or
select an existing one. This becomes the active destination for VirtualDJ's
**Companion: Add to active setlist** context-menu action.

Search inside **VDJ Companion Source**, right-click a result and add it. The
source's subfolders include **Setlist: …** folders containing your saved tracks.
Reopen a folder after changes if VirtualDJ still shows the previous contents.
The same track is added only once per list; audio and video versions are distinct.

The panel can remove entries, delete a custom setlist and export an M3U8 playlist.
The export stores stable Companion track IDs, not expiring YouTube URLs. Reloading
it requires the Companion plugin/backend; an unsaved track also needs internet.
Deleting a setlist does not remove downloaded media.

## Import a YouTube playlist

Open **Library & Setlists → Import YouTube playlist** in the control panel.

1. For a **public or unlisted** YouTube or YouTube Music playlist, choose
   **Playlist link**. Open your playlists on YouTube in your regular browser and
   paste the full playlist link containing `list=`. Dynamic mixes are unsupported.
2. For a **private** playlist, export your YouTube playlists with
   [Google Takeout](https://takeout.google.com/). Extract the archive and select
   **Google Takeout CSV**. Choose the CSV for one playlist with a **Video ID**
   column, up to 256 KB. Keep the ZIP and the other files on your computer.
   The import works offline. Check **Look up titles on YouTube** only if you
   want Companion to send individual video IDs to YouTube for titles and artists.
   Unknown titles appear as IDs.
3. Choose **Audio** or **Video**, optionally enter a name and click
   **Import as setlist**. Reopen **Online Music → VDJ Companion Source** in
   VirtualDJ and select the new **Setlist** folder.

Each import creates a separate active setlist in playlist order. Split lists
larger than 500 entries before importing. The limit applies before skipping
duplicates or invalid rows. The library holds up to 100 setlists including
the default one.
Changes on YouTube do not sync automatically. Importing does not download media.
Companion never needs a Google password or browser cookies. Playback still
requires videos to be accessible without signing in.

## Played tracks

VirtualDJ already records played tracks in its **History** folder. This build
reads the last 60 history files every 30 seconds and shows Companion entries in
**Played in VirtualDJ**, both in the source folders and the panel. It understands
VirtualDJ's `#EXTVDJ` metadata as well as `#EXTINF` playlists.

History determines what counts as played. Loading a deck or downloading a track
does not mark it played. VirtualDJ normally records a track after 45 seconds;
the `historyDelay` setting controls this. Use the native History folders for
date-by-date sets, or add a track from the panel's played list to a named setlist.
Set `VDJ_HOME` when using a custom VirtualDJ home that cannot be detected.

## Offline audio

Right-click a result and choose **Companion: Download audio for offline use**. The panel
shows `queued`, `downloading`, `ready` or the failure reason. Completed files
appear in **Downloaded audio**. The original search/history/setlist entry will
also use the saved audio when available.

The Companion backend must keep running, but playing a saved file does not
require YouTube. Files are kept in `data/library/media`; the library index and
setlists live in `data/library/library.sqlite3`. Keep this folder when backing up
your library. Runtime logs are under `data/logs`.

One download runs at a time, with up to 20 active and waiting jobs combined.
There is no library or per-file size limit. The panel shows saved download
size and free disk space. **Open download
folder** opens the media folder in Explorer or Finder. At least 2 GB of free disk
space is required. Downloads stop if free space drops below that reserve; free up
space and retry. The panel supports cancel, retry and remove. Cancel the audio
or video row separately when both formats are queued. Unload a track from
VirtualDJ before removing its saved file. Interrupted downloads are
marked for retry on restart; partial files are never offered as ready media.

## Saved files and filenames

Under **Library & Setlists → Downloads → Save new files using**, choose
**Video ID** (the existing default) or **Track title + ID**. The latter creates
names such as `video-Track title [abcdefghijk].mp4`. The ID prevents collisions
between tracks with the same title; unsupported filename characters are replaced.
This preference applies to new downloads on Windows and macOS. Existing files
keep their names and continue to work.

Before downloading again, Companion checks for a matching saved file if its
library entry is missing or stale. It verifies the required media streams and
restores the entry without contacting YouTube. Keep the ID and audio/video prefix
in the filename so it can be recovered even without its database entry. Partial
files in the staging folder are never reused. Continue backing up the whole
`data/library` folder to preserve setlists and metadata too.

VirtualDJ can still show a loading bar while buffering a saved file through
Companion's local server. This alone does not mean YouTube is being downloaded again.

## Local downloads and saved stems

To reuse stems across sessions, **load the same local file each time**.
VirtualDJ treats search results, online source folders and exported online
setlists as separate entries, even if Companion has downloaded the track.

1. Download the audio or video version you want. For an imported setlist,
   match the version you chose at import. Wait for the download to show as ready.
2. In **Library & Setlists → Downloads → Saved stems**, check the saving mode.
   If it shows **Manual**, close VirtualDJ, click **Enable automatic saving**
   and confirm. If the button is unavailable, choose **stemsSavedStems → Automatic**
   in VirtualDJ Options. **Check settings** reads the last saved settings on disk.
3. Click **Open playlist folder**. In VirtualDJ, browse to one of the local
   playlists below, load a track and let VirtualDJ finish separating it.
4. Next time, load that track from either local playlist. Reopen the playlist
   in VirtualDJ after your downloads or active setlist change.

| Local playlist | Contents |
| --- | --- |
| `Companion Setlist.m3u8` | Downloaded tracks from the active setlist in order. Switching setlists updates this same file. |
| `Companion Downloads.m3u8` | All completed audio and video downloads. |

Automatic saving applies to **all eligible tracks in VirtualDJ** and uses
additional disk space. Companion backs up the original settings as
`settings.xml.companion-*.bak` beside `settings.xml` before applying the change.
To stop automatic saving, choose **stemsSavedStems → Manual** in VirtualDJ.
You can still right-click a local track and choose **Save prepared stems**
(**Prepare saved stems** in some versions).

VirtualDJ controls when separation starts. **stemsRealtimeSeparation → Always**
starts it on load. **On-Demand** waits until you use stems. Companion leaves
this setting alone. See the [VirtualDJ options guide](https://virtualdj.com/manuals/virtualdj/appendix/optionslist.html)
and [stems guide](https://virtualdj.com/manuals/virtualdj/interface/stems2.html).

**Stem file found** indicates a nonempty `.vdjstems` file beside the download.
VirtualDJ checks whether it can use that file. Companion doesn't scan a custom
**stemsSavedFolder** or delete stem files when removing downloads. Local plays
are outside the provider-only **Played in VirtualDJ** history.

Companion updates both playlists in `data/library/playlists` and checks for
external changes every 30 seconds. **Refresh playlists** retries immediately.
Missing, empty and unfinished files are excluded. Manual playlist edits are
replaced at the next refresh. Keep the whole `data/library` folder together
when moving or backing it up so the relative paths keep working.

Windows acceptance testing on VirtualDJ 2025 b8472 verified manual stem saving,
automatic saving for local MP4 and M4A files, and loading the prepared video after
restarting VirtualDJ. The saved-stems indicator and Stems 2.0 controls were
available; the existing stem file was not rewritten on that reload. The stem
files were also checked for five audio streams. This was a functional UI/file
check, not an assessment of audible separation quality. macOS still needs the
same real-device acceptance test.

## Video

Choose **Companion: Download video (720p maximum)**, wait for `ready`, then load
the track from **Downloaded videos**. You can also add that video entry to a
setlist. To load video directly from search results, change the playback
preference below.

Video preparation selects MP4/H.264 up to 720p, with audio, and merges separate
streams when necessary. Both streams are verified before the file becomes
available. If the source has no matching format, preparation reports a failure;
it does not silently substitute an audio-only file.

Use VirtualDJ's video mixer/output to view the picture. Companion prepares the
complete file before playback.

### Default search playback

In **Library & Setlists**, choose **Load search results as → Audio / Video**.
Audio is the initial setting. The preference persists across restarts.
Search again or reopen **Last search** in VirtualDJ after changing it. Existing
deck loads, saved audio, setlists and history retain their track type.

In video mode, loading a search result automatically prepares the video and
saves it for reuse under **Downloaded videos**. After 50 seconds VirtualDJ
asks you to retry while the download continues. Wait for `ready` in the
Companion panel, then load the track again.

## Local acceptance checks

- Create a setlist, add two tracks from VirtualDJ, restart both apps and reload
  the saved entries. Export and reopen the playlist.
- Play a track beyond `historyDelay`; verify it appears in native History and
  **Played in VirtualDJ**. A track only loaded onto a deck must not appear.
- Download audio, disconnect the network, and load/seek it from the saved folder.
- Cancel a download and retry it; confirm no incomplete track is offered.
- Prepare a video, check picture/audio sync, seeking, cue points and two decks.
- Check removal of a saved file and restoring normal online playback afterward.

Automated checks cover persistence, history parsing, authorization, cancellation,
file ranges, storage limits, stream validation, the web panel and the Windows
native DLL interface. Actual VirtualDJ deck behavior remains a manual test.
