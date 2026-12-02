# VDJ Companion for macOS — 0.5.0 beta 1

Public beta for **Apple Silicon and Intel**, macOS 14 or later.

Companion now maintains a **local download playlist for VirtualDJ saved stems**, with title/artist metadata, portable relative paths and automatic refresh.

## Use saved stems

1. Download audio or video and wait until it is ready.
2. In Companion, open **Library & Setlists → Downloads → Open playlist folder**.
3. Browse to **Companion Downloads.m3u8** in VirtualDJ and load tracks from that list.
4. Choose VirtualDJ's **Save prepared stems** / **Prepare saved stems**, or enable **stemsSavedStems → Automatic**.
5. Reload the same local playlist entries when you want to use saved stems.

VirtualDJ handles stem processing. Online source entries remain separate, and local playlist plays are not included in Companion's provider-only played history. Deleting a download leaves VirtualDJ-created stem files untouched.

## Install or update

Existing users: quit VirtualDJ and click **Install update & restart** in Companion. Settings, setlists and saved media are preserved.

New users: extract `vdj-companion-0.5.0-beta.1-macos-universal.zip` to a permanent folder and run **START.command**. No GitHub account is required. Follow the [Mac guide](https://github.com/rcsy-px/vdj-stream/blob/macos-v0.5.0-beta.1/docs/MACOS.md) for setup and macOS security approval steps. This beta is not Developer ID signed or notarized.

## What is tested

Publication requires the test suite, universal native build, native SDK checks, clean installation, Chromium startup and automatic app-update tests on **both Apple Silicon and Intel macOS runners**, plus Windows regression checks.

The extracted Mac application is also tested with real AAC/H.264 fixtures: download validation, playlist generation, Unicode metadata, relative paths, library relocation, stem-file preservation on removal, and playlist/media persistence through an application update.

**VirtualDJ itself is not installed on those runners.** Actual stem creation and prepared-track reload were checked in Windows VirtualDJ, but have not yet been verified in Mac VirtualDJ. Real Mac feedback is still needed; automated macOS checks do not replace that acceptance test.
