# Architecture

```text
VirtualDJ browser → VDJ Companion Source (.dll or .bundle) → FastAPI
  Search → SQLite query cache keyed by source and query
    YouTube → yt-dlp → optional Chromium fallback
    YouTube Music → ytmusicapi worker (Songs or Videos)
  Folders → Last search, setlists, history and downloads

VirtualDJ deck → GetStreamUrl → FastAPI
  Saved audio or video → local file
  Unsaved audio → yt-dlp resolver → localhost Range proxy
  Unsaved video → download queue → verified local file
```

The Online Source plugin is intentionally thin. Search rendering, fallback,
caching, yt-dlp resolution, upstream URL refresh, and HTTP streaming remain in
FastAPI.

The backend records Last search independently of the query cache. It resolves
tracks on deck load and checks for reusable files first. The download queue
processes one job at a time and holds up to 20 jobs including the active one.
Video loads wait up to 50 seconds before returning HTTP 409. The download
continues in the background.

The library stores track metadata, setlists, download records, playback settings
and imported History in `data/library/library.sqlite3`. Playlist links use a
flat yt-dlp lookup. Takeout CSV processing runs locally unless the user opts
into title lookup. Both imports create a snapshot in a new setlist.

Setlist exports use Companion track IDs. The two generated
[local playlists](LIBRARY-PREVIEW.md#local-downloads-and-saved-stems) use
relative paths to the same media files. One covers all downloads and the
other joins ready downloads to the active setlist by the full audio or video ID.

The local panel checks the saved stem options in the VirtualDJ home directory.
The token-protected check returns only recognized options and flags. The
separate enable action requires confirmation, checks that VirtualDJ is closed,
backs up `settings.xml` and atomically updates the `stemsSavedStems` element.
VirtualDJ owns the separation process and the resulting files.

The dedicated `/stream/vdj-source/...` route defaults missing Range requests to
`bytes=0-`, which gives VirtualDJ `206 Partial Content` behavior for faster
analysis and seeking.

The backend binds only to `127.0.0.1`. No endpoint is intended to be exposed to
a LAN or the public internet.

A shared runner allows at most two yt-dlp processes. Updates wait for active
processes to drain and block new work while replacing the executable. Every
invocation ignores external yt-dlp configuration. Cancelled or timed-out calls
kill and reap their child process.

Search, audio resolution and audio proxy setup each have a 55-second deadline.
The native plugin waits up to 65 seconds for an HTTP response. Search providers
each get 20 seconds. Streaming reads have their own finite idle timeout. HTTP
503 means busy, 504 means timed out, and 502 means the upstream operation failed.
An empty successful search remains HTTP 200. Audio extensions and upstream Range
responses are preserved; upstream clients close on failure and disconnection.

Resolved URLs use a bounded 256-entry cache. Per-track locks deduplicate concurrent
resolution and are removed when no caller needs them. When enabled, Chromium
must match the revision specified by the installed Playwright package.
The launcher and updater honor the installation-local `data/chromium-disabled`
marker. Changes take effect on restart so the active search provider remains
available until shutdown.

The local, token-protected diagnostics endpoint tests yt-dlp search and the
optional Chromium fallback, resolves a sample track and requests a small
audio range without playing it. Test YouTube Music separately from VirtualDJ.
