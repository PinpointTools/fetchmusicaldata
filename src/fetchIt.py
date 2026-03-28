import requests
import re

# uses itunes to fetch metadata such as
    # song name title
    # artist name
    # album artwork url
def metadata(title, artist):
    url = "https://itunes.apple.com/search"
    params = {"term": f"{title} - {artist}", "entity": "song", "limit": 5}
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    responseData = response.json()

    tracks = []
    for track in responseData["results"]:
        item = {
            "artistName": track.get("artistName"),
            "trackName": track.get("trackName"),
            "artworkUrl512": None
        }

        if "artworkUrl100" in track:
            artwork = track["artworkUrl100"]
            item["artworkUrl512"] = re.sub(r"100x100(-\d+)?", "512x512", artwork)

        tracks.append(item)
    return tracks

# uses lrclib to fetch synced/unsynced lyrics for a given song
def lyrics(title, artist):
    url = "https://lrclib.net/api/get"
    params = {
        "track_name": title,
        "artist_name": artist
    }

    response = requests.get(url, params=params, timeout=10)

    if response.status_code == 404:
        return None

    response.raise_for_status()
    responseData = response.json()

    syncedLyrics = responseData.get("syncedLyrics")
    plainLyrics = responseData.get("plainLyrics")
    
    if not syncedLyrics and not plainLyrics:
        return None
    return syncedLyrics or plainLyrics
