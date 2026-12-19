# Library, setlists and video

The macOS build remains a public beta. Real-device VirtualDJ testing is still needed.

## Prepare a Windows test session

1. Quit VirtualDJ and stop the previously installed Companion backend.
2. Keep the stable Companion folder. Back up the existing
   `VDJ Companion Source.dll` from your VirtualDJ home's
   `Plugins64/OnlineSources` folder before installing this version.
3. Extract the release ZIP to a **new permanent folder**, then run its
   `START.bat`. The launcher installs the source plugin.
4. Confirm the panel shows **0.5.0**, then open VirtualDJ.

The new installation uses its own data folder. Do not run two Companion backends on port
8765 at once. To roll back, quit VirtualDJ, stop the new backend, restore the
backed-up DLL and start the stable Companion again. Your existing VirtualDJ
database and History are not modified by the history importer.

## Returning to search results

In **Library & Setlists → Search source**, choose:

- **YouTube:** the original broad search, including remixes and other uploads.
- **YouTube Music · Songs:** search the public music catalogue with artist, duration and cover metadata.
- **YouTube Music · Videos:** search YouTube Music's video results.

The choice persists across restarts and works on Windows and macOS without an
additional login. Search again in VirtualDJ after changing it. Existing Last
search results stay available until the next successful search. Cached results
are kept separate by source; a Music error does not silently switch to YouTube.
Retry or select YouTube if Music is unavailable.

**Search source** and **Load search results as** are independent: either source
can load audio or prepare video. Songs may only have a still cover; choose Videos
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
**Add to active Companion setlist** context-menu action.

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

Each import creates a separate active setlist with up to 500 entries in playlist
order. Repeated tracks appear once. Split larger lists before importing.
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

Right-click a result and choose **Download audio for offline use**. The panel
shows `queued`, `downloading`, `ready` or the failure reason. Completed files
appear in **Downloaded audio**. The original search/history/setlist entry will
also use the saved audio when available.

The Companion backend must keep running, but playing a saved file does not
require YouTube. Files are kept in `data/library/media`; the library index and
setlists live in `data/library/library.sqlite3`. Keep this folder when backing up
your library. Runtime logs are under `data/logs`.

One download runs at a time, with up to 20 queued and no library or per-file size
limit. The panel shows saved download size and free disk space; **Open download
folder** opens the media folder in Explorer or Finder. At least 2 GB of free disk
space is required. Downloads stop if free space drops below that reserve; free up
space and retry. The panel supports cancel, retry and remove. Unload
a track from VirtualDJ before removing its saved file. Interrupted downloads are
marked for retry on restart; partial files are never offered as ready media.

## Saved files and filenames (0.4.0)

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

Companion maintains `data/library/playlists/Companion Downloads.m3u8` with local
file references to completed audio and video downloads. It refreshes after
downloads, recovery, removal and startup, and checks for external file changes
every 30 seconds while Companion runs. Missing, empty and unfinished files are
excluded. **Refresh playlist** retries immediately if the file is temporarily busy.

1. In **Library & Setlists → Downloads**, click **Open playlist folder**.
2. Browse to `Companion Downloads.m3u8` in VirtualDJ and load songs from that
   playlist. Reopen the playlist after its contents change.
3. Right-click a track and choose **Save prepared stems** (called **Prepare saved
   stems** in some versions), or enable **stemsSavedStems → Automatic**
   to save stems after VirtualDJ separates them. See the
   [VirtualDJ stems guide](https://virtualdj.com/manuals/virtualdj/interface/stems2.html).
4. On subsequent plays, use the same local playlist entries.

VirtualDJ performs the separation and manages its saved stems. Companion does not
generate stem files, change VirtualDJ settings, or claim that online search
entries reuse the stems of their local counterparts. Existing online setlist
exports retain their original behavior. Tracks played from this local playlist
are not currently included in Companion's provider-only **Played in VirtualDJ**
history import.

Paths are relative: keep the entire `data/library` folder together when moving
or backing it up. This generated playlist is for this local library, not a way
to share downloaded media. Manual edits are replaced at the next refresh.
Removing a download makes its playlist entry disappear; VirtualDJ-created stem
files are left alone. Title and artist metadata are included for VirtualDJ's
first import; existing VirtualDJ database entries may retain their previous tags.

Windows acceptance testing on VirtualDJ 2025 b8472 verified manual stem saving,
automatic saving for local MP4 and M4A files, and loading the prepared video after
restarting VirtualDJ. The saved-stems indicator and Stems 2.0 controls were
available; the existing stem file was not rewritten on that reload. The stem
files were also checked for five audio streams. This was a functional UI/file
check, not an assessment of audible separation quality. macOS still needs the
same real-device acceptance test.

## Video

Choose **Download video (720p maximum)**, wait for `ready`, then load the track
from **Downloaded videos**. You can also add that video entry to a setlist.
The ordinary search results continue to load audio.

Video preparation selects MP4/H.264 up to 720p, with audio, and merges separate
streams when necessary. Both streams are verified before the file becomes
available. If the source has no matching format, preparation reports a failure;
it does not silently substitute an audio-only file.

Use VirtualDJ's video mixer/output to view the picture. This preview prepares
the complete file before use; it does not promise immediate live video streaming.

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

## Default search playback (Windows 0.3.3 / macOS 0.3.3 beta 1)

In **Library & Setlists**, choose **Load search results as → Audio / Video**.
The preference is saved across restarts and applies on Windows and macOS.
Search again or reopen **Last search** in VirtualDJ after changing it; existing
deck loads, saved audio, setlists and history retain their track type.

In video mode, loading a search result automatically downloads and prepares an
MP4 video with audio, up to 720p. The file is saved for reuse and appears under
**Downloaded videos**. It is not an instant video stream: if preparation takes
longer than 50 seconds, VirtualDJ asks you to retry after the download completes.
The download continues in the background; progress and errors appear in Companion.
No audio-only fallback is substituted for a failed video download.
