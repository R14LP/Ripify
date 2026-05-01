# Ripify

A desktop app to download your Spotify playlists as MP3 files. Built with Python, Flask, and PyWebView.

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)

## Features

- Paste any Spotify playlist URL and fetch track list
- Select which tracks to download
- Parallel downloads (1 / 3 / 5 / 10 / 15 simultaneous)
- MP3 output with embedded cover art
- Skips already downloaded tracks automatically
- Saves download folder preference
- TR / EN language support
- Real-time progress bar via SSE

## Requirements

- Python 3.11+
- FFmpeg (see below)

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/R14LP/ripify.git
cd ripify
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Install FFmpeg

FFmpeg is required for MP3 conversion. Download it from https://ffmpeg.org/download.html and add it to your system PATH.

To verify:
```bash
ffmpeg -version
```

### 4. Create a Spotify Developer App

1. Go to https://developer.spotify.com/dashboard
2. Click **Create app**
3. Fill in any name and description
4. Add `http://127.0.0.1:9900/` as the **Redirect URI**
5. Check **Web API**
6. Save and copy your **Client ID** and **Client Secret**

### 5. Run

```bash
python app.py
```

On first launch, a setup screen will appear asking for your Spotify Client ID and Client Secret. Enter them and click Save. You will be redirected to Spotify to authorize the app.

## Build (Windows .exe)

```bash
pip install pyinstaller
pyinstaller --clean --onefile --noconsole --add-data "templates;templates" --icon "ripify.ico" --name "Ripify" app.py
```

Output: `dist/Ripify.exe`

## Notes

- Your credentials are stored locally at `~/.ripify_config.json` and never sent anywhere
- Spotify auth token is cached at `~/.ripify_cache`
- Downloads are sourced from YouTube via yt-dlp

## License

MIT
