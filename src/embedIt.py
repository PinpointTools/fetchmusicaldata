import base64
import os

import requests
from mutagen.flac import FLAC, Picture
from mutagen.id3 import APIC, ID3, ID3NoHeaderError, TIT2, TPE1, USLT
from mutagen.mp4 import MP4, MP4Cover
from mutagen.oggvorbis import OggVorbis

class UnsupportedAudioFormatError(Exception):
    pass

def embedFile(filePath, metadataItem, lyricsText):
    artworkBytes = None
    artworkMime = None

    if metadataItem and metadataItem.get("artworkUrl512"):
        artworkBytes, artworkMime = fetchArtwork(metadataItem["artworkUrl512"])

    fileExtension = os.path.splitext(filePath)[1].lower()

    if fileExtension == ".mp3":
        embedMp3(filePath, metadataItem, lyricsText, artworkBytes, artworkMime)
    elif fileExtension == ".flac":
        embedFlac(filePath, metadataItem, lyricsText, artworkBytes, artworkMime)
    elif fileExtension in {".m4a", ".mp4"}:
        embedMp4(filePath, metadataItem, lyricsText, artworkBytes, artworkMime)
    elif fileExtension in {".ogg", ".oga"}:
        embedOgg(filePath, metadataItem, lyricsText, artworkBytes, artworkMime)
    else:
        raise UnsupportedAudioFormatError(f"unsupported file type: {fileExtension}")

    return {
        "metadataFound": metadataItem is not None,
        "lyricsFound": lyricsText is not None,
        "artworkFound": artworkBytes is not None
    }

def fetchArtwork(artworkUrl):
    response = requests.get(artworkUrl, timeout=10)
    response.raise_for_status()
    artworkMime = response.headers.get("Content-Type", "image/jpeg").split(";")[0]
    return response.content, artworkMime

def embedMp3(filePath, metadataItem, lyricsText, artworkBytes, artworkMime):
    try:
        tags = ID3(filePath)
    except ID3NoHeaderError:
        tags = ID3()

    tags.delall("TIT2")
    tags.delall("TPE1")
    tags.delall("USLT")
    tags.delall("APIC")

    if metadataItem and metadataItem.get("trackName"):
        tags.add(TIT2(encoding=3, text=metadataItem["trackName"]))

    if metadataItem and metadataItem.get("artistName"):
        tags.add(TPE1(encoding=3, text=metadataItem["artistName"]))

    if lyricsText:
        tags.add(USLT(encoding=3, lang="eng", desc="", text=lyricsText))

    if artworkBytes:
        tags.add(
            APIC(
                encoding=3,
                mime=artworkMime or "image/jpeg",
                type=3,
                desc="Cover",
                data=artworkBytes
            )
        )

    tags.save(filePath)

def embedFlac(filePath, metadataItem, lyricsText, artworkBytes, artworkMime):
    tags = FLAC(filePath)

    if metadataItem and metadataItem.get("trackName"):
        tags["title"] = [metadataItem["trackName"]]

    if metadataItem and metadataItem.get("artistName"):
        tags["artist"] = [metadataItem["artistName"]]

    if lyricsText:
        tags["lyrics"] = [lyricsText]

    if artworkBytes:
        picture = Picture()
        picture.type = 3
        picture.mime = artworkMime or "image/jpeg"
        picture.data = artworkBytes
        tags.clear_pictures()
        tags.add_picture(picture)

    tags.save()

def embedMp4(filePath, metadataItem, lyricsText, artworkBytes, artworkMime):
    tags = MP4(filePath)

    if metadataItem and metadataItem.get("trackName"):
        tags["\xa9nam"] = [metadataItem["trackName"]]

    if metadataItem and metadataItem.get("artistName"):
        tags["\xa9ART"] = [metadataItem["artistName"]]

    if lyricsText:
        tags["\xa9lyr"] = [lyricsText]

    if artworkBytes:
        coverFormat = MP4Cover.FORMAT_JPEG
        if artworkMime == "image/png":
            coverFormat = MP4Cover.FORMAT_PNG
        tags["covr"] = [MP4Cover(artworkBytes, imageformat=coverFormat)]

    tags.save()

def embedOgg(filePath, metadataItem, lyricsText, artworkBytes, artworkMime):
    tags = OggVorbis(filePath)

    if metadataItem and metadataItem.get("trackName"):
        tags["title"] = [metadataItem["trackName"]]

    if metadataItem and metadataItem.get("artistName"):
        tags["artist"] = [metadataItem["artistName"]]

    if lyricsText:
        tags["lyrics"] = [lyricsText]

    if artworkBytes:
        picture = Picture()
        picture.type = 3
        picture.mime = artworkMime or "image/jpeg"
        picture.data = artworkBytes
        encodedPicture = base64.b64encode(picture.write()).decode("ascii")
        tags["metadata_block_picture"] = [encodedPicture]

    tags.save()