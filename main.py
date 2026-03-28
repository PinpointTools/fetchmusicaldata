import os
import shutil
import tempfile

import flask as f
import requests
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
    uploadedFile = f.request.files.get("fileInput")
    title = f.request.form.get("titleInput", "").strip()
    artist = f.request.form.get("artistInput", "").strip()

    if uploadedFile is None or uploadedFile.filename == "":
        return f.jsonify({"error": "fileInput is required."}), 400

    if not title or not artist:
        return f.jsonify({"error": "titleInput and artistInput are required."}), 400

    tempDirectory = tempfile.mkdtemp(prefix="fetch-musical-data-")
    safeFilename = secure_filename(uploadedFile.filename) or "embedded-audio"
    filePath = os.path.join(tempDirectory, safeFilename)
    uploadedFile.save(filePath)

    metadataItem = None
    lyricsText = None
    fetchWarnings = []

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
    except UnsupportedAudioFormatError as error:
        shutil.rmtree(tempDirectory, ignore_errors=True)
        return f.jsonify({"error": str(error)}), 415
    except Exception:
        shutil.rmtree(tempDirectory, ignore_errors=True)
        return f.jsonify({"error": "Embedding failed."}), 500

    response = f.send_file(
        filePath,
        as_attachment=True,
        download_name=safeFilename,
        mimetype=uploadedFile.mimetype or "application/octet-stream"
    )

    response.headers["X-Embed-Log"] = "; ".join(
        fetchWarnings + [
            f"Metadata embedded: {'yes' if embedSummary['metadataFound'] else 'no'}",
            f"Lyrics embedded: {'yes' if embedSummary['lyricsFound'] else 'no'}",
            f"Artwork embedded: {'yes' if embedSummary['artworkFound'] else 'no'}"
        ]
    )
    response.call_on_close(lambda: shutil.rmtree(tempDirectory, ignore_errors=True))
    return response


if __name__ == "__main__":
    app.run(debug=True)