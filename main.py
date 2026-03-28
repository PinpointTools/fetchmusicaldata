import os
import shutil
import tempfile

import flask as f
import requests
from vercel.blob import BlobClient, delete as deleteBlob
from werkzeug.utils import secure_filename

from src.embedIt import UnsupportedAudioFormatError, embedFile
from src.fetchIt import lyrics, metadata

app = f.Flask(
    __name__,
    template_folder="frontend",
    static_folder="frontend"
)

@app.route("/")
def index():
    return f.render_template("index.html")

@app.route("/simple")
def simple():
    return f.render_template("special/simple.html")

@app.route("/weuse")
def weuse():
    return f.render_template("special/weuse.html")

@app.post("/api/embed")
def embed():
    requestData = f.request.get_json(silent=True) or {}
    inputBlobUrl = requestData.get("inputBlobUrl", "").strip()
    filename = requestData.get("filename", "").strip()
    contentType = requestData.get("contentType", "").strip()
    title = requestData.get("titleInput", "").strip()
    artist = requestData.get("artistInput", "").strip()

    if not inputBlobUrl:
        return f.jsonify({"error": "inputBlobUrl is required."}), 400

    if not filename:
        return f.jsonify({"error": "filename is required."}), 400

    if not title or not artist:
        return f.jsonify({"error": "titleInput and artistInput are required."}), 400

    tempDirectory = tempfile.mkdtemp(prefix="fetch-musical-data-")
    safeFilename = secure_filename(filename) or "embedded-audio"
    filePath = os.path.join(tempDirectory, safeFilename)

    metadataItem = None
    lyricsText = None
    fetchWarnings = []
    blobClient = BlobClient()

    try:
        inputResponse = requests.get(inputBlobUrl, timeout=60, stream=True)
        inputResponse.raise_for_status()

        with open(filePath, "wb") as outputFile:
            for chunk in inputResponse.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    outputFile.write(chunk)
    except requests.RequestException as error:
        shutil.rmtree(tempDirectory, ignore_errors=True)
        return f.jsonify({"error": f"Could not download the uploaded file from Blob: {error}"}), 502

    try:
        metadataResults = metadata(title, artist)
        if metadataResults:
            metadataItem = metadataResults[0]
        else:
            fetchWarnings.append("Metadata: null")
    except requests.RequestException:
        fetchWarnings.append("Metadata: null")

    try:
        lyricsText = lyrics(title, artist)
        if lyricsText is None:
            fetchWarnings.append("Lyrics: null")
    except requests.RequestException:
        fetchWarnings.append("Lyrics: null")

    try:
        embedSummary = embedFile(filePath, metadataItem, lyricsText)

        with open(filePath, "rb") as embeddedFile:
            embeddedBlob = blobClient.put(
                f"embedded/{safeFilename}",
                embeddedFile.read(),
                access="public",
                add_random_suffix=True,
                content_type=contentType or "application/octet-stream",
                multipart=True
            )

        try:
            deleteBlob(inputBlobUrl)
        except Exception:
            fetchWarnings.append("Original upload cleanup: skipped")
    except UnsupportedAudioFormatError as error:
        shutil.rmtree(tempDirectory, ignore_errors=True)
        return f.jsonify({"error": str(error)}), 415
    except Exception as error:
        shutil.rmtree(tempDirectory, ignore_errors=True)
        return f.jsonify({"error": f"Embedding failed: {error}"}), 500
    finally:
        shutil.rmtree(tempDirectory, ignore_errors=True)

    return f.jsonify(
        {
            "downloadUrl": getattr(embeddedBlob, "download_url", None) or getattr(embeddedBlob, "url", None),
            "blobUrl": getattr(embeddedBlob, "url", None),
            "log": "; ".join(
                fetchWarnings + [
                    f"Metadata embedded: {'yes' if embedSummary['metadataFound'] else 'no'}",
                    f"Lyrics embedded: {'yes' if embedSummary['lyricsFound'] else 'no'}",
                    f"Artwork embedded: {'yes' if embedSummary['artworkFound'] else 'no'}"
                ]
            )
        }
    )


@app.post("/api/cleanup")
def cleanup():
    requestData = f.request.get_json(silent=True) or {}
    blobUrl = requestData.get("blobUrl", "").strip()

    if not blobUrl:
        return f.jsonify({"error": "blobUrl is required."}), 400

    try:
        deleteBlob(blobUrl)
    except Exception as error:
        return f.jsonify({"error": f"Cleanup failed: {error}"}), 500

    return f.jsonify({"ok": True})


if __name__ == "__main__":
    app.run(debug=True)
