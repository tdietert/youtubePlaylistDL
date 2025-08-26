# youtubePlaylistDL

[![CI/CD Pipeline](https://github.com/sujay1599/youtubePlaylistDL/workflows/CI/CD%20Pipeline/badge.svg)](https://github.com/sujay1599/youtubePlaylistDL/actions)

A simple script to download all videos in a youtube playlist (720p quality)

## Requirements:


#####**This script needs Python 3.4.1+**

```bash
$ pip3 install pytube
```

### Usage:

```bash
$ python ytPlaylistDL.py <playlistURL>
```
```bash
$ python ytPlaylistDL.py <playlistURL> <destinationPath>
```

### Example:
---
Say I'd like to download all videos in the playlist "FOMH 2015" (a music channel I like on youtube), found at URL 
https://www.youtube.com/playlist?list=PLVJcUspOFG-Np-YotXlPviRUK_MKyvwId, and put them in a music folder named
~/Music/FOMH. This is how I would do that:

```bash
$ python ytPlaylistDL.py https://www.youtube.com/playlist?list=PLVJcUspOFG-Np-YotXlPviRUK_MKyvwId ~/Music/FOMH
```

## Development

This repository includes a comprehensive CI/CD pipeline that runs automated tests, code quality checks, and security scans. See [`.github/README.md`](.github/README.md) for details about the GitHub Actions workflow.

### Running Tests

```bash
# Install dependencies
pip install -r requirements.txt

# Run unit tests
python test_ytPlaylistDL.py

# Run code quality checks
flake8 ytPlaylistDL.py
black --check ytPlaylistDL.py
bandit -r ytPlaylistDL.py
```
