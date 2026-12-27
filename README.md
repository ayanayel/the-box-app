# The Box

A cozy pixel-art desktop library for two people. Keep books, shows, movies, games, videos and links in one shared place, watched over by three cats.

Built with Python and PySide6 for Windows 11.

## Features

- **Pixel room**: an animated room drawn in code, with two color themes. Click the furniture to open a collection.
- **Three cats**: Feroon (black), Mini (orange) and Spicy (orange and white) walk around, chat with each other and answer you. Their lines are predefined, not AI.
- **Collections**: books, shows, movies, games, YouTube videos, links and music links. Add, edit, delete, search, open links and mark items done.
- **Calendar**: monthly view of what was added and completed each day.
- **Shared library**: two accounts, one library, stored in Supabase (PostgreSQL) with Row Level Security.
- **Offline first**: the app works from a local SQLite database and syncs when the connection returns.
- **Spotify**: your playlists, tracks, playback queue and controls, using Authorization Code with PKCE.

## Requirements

- Windows 11 and Python 3.11 or newer
- A Supabase project (only for the shared library)
- A Spotify developer app, with Spotify Premium for its owner (only for Spotify)

## Run from source

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

## Build the Windows app

Double-click `build.bat`. The result is `dist\The Box.exe`.

## Set up the shared library

1. In Supabase, open the SQL Editor and run `supabase/schema.sql` once.
2. To use your own project, set the `SUPABASE_URL` environment variable (or edit `URL` in `pixelverse/cloud/client.py`).
3. In the app, click **Shared: log in**, paste your **publishable** (anon) key and sign up.
4. The first user chooses **Create shared library**, then **Invite my friend**.
5. The second user signs up and chooses **Join with code**.
6. When both have joined, turn off new sign-ups in Supabase Authentication.

Never put a `secret` or `service_role` key in the app or the repository.

## Set up Spotify

1. Create an app in the Spotify Developer Dashboard.
2. Add the redirect URI `http://127.0.0.1:8888/callback`.
3. Put your Client ID in `pixelverse/spotify_api.py`.
4. Add the second user under **User Management**.
5. In the app, open Music and click **Connect Spotify**.

## Your data

Data stays in `%USERPROFILE%\.pixelverse`, outside the project folder. Login tokens are kept in Windows Credential Manager. Spotify tokens are never uploaded.

## Project structure

```
main.py               start the app
build.bat             build the .exe
assets/               app icon
supabase/schema.sql   tables and security rules
pixelverse/
  store.py            local database
  spotify_api.py      Spotify login and requests
  media.py            Windows media controls (not used by the UI now)
  cloud/              Supabase login and sync
  ui/                 room, cats, windows, calendar
```

The folder and storage names still say `pixelverse`, the project's original name, so that saved data keeps working.

## Known limitations

- Sync checks every 10 seconds; Supabase Realtime is not used.
- Free Supabase projects pause after a week without activity.
- Spotify only returns the tracks of playlists you own or collaborate on.
- The app does not show who added or completed an item yet.
