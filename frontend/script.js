const fileInput = document.getElementById("fileInput");
const titleInput = document.getElementById("titleInput");
const artistInput = document.getElementById("artistInput");
const fetchButton = document.getElementById("fetchButton");
const logger = document.getElementById("logger");

function setLogs(lines) {
    logger.textContent = lines.join("\n");
}

async function handleFetch() {
    const logLines = ["preparing upload..."];
    setLogs(logLines);

    const file = fileInput.files[0];
    const title = titleInput.value.trim();
    const artist = artistInput.value.trim();

    if (!file) {
        setLogs(["Missing fileInput."]);
        return;
    }

    if (!title || !artist) {
        setLogs(["titleInput and artistInput are required."]);
        return;
    }

    fetchButton.disabled = true;

    try {
        logLines.push("loading vercel blob client...");
        setLogs(logLines);

        const { upload } = await import("https://esm.sh/@vercel/blob/client?bundle");

        logLines.push("uploading file to vercel blob...");
        setLogs(logLines);

        const uploadedBlob = await upload(file.name, file, {
            access: "public",
            handleUploadUrl: "/api/blob-upload",
            multipart: true
        });

        logLines.push("upload complete.");
        logLines.push("fetching metadata and lyrics...");
        logLines.push("embedding audio on the server...");
        setLogs(logLines);

        const response = await fetch("/api/embed", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                inputBlobUrl: uploadedBlob.url,
                filename: file.name,
                contentType: file.type,
                titleInput: title,
                artistInput: artist
            })
        });

        if (!response.ok) {
            let errorMessage = `request failed with status ${response.status}.`;

            try {
                const errorData = await response.json();
                if (errorData.error) {
                    errorMessage = errorData.error;
                }
            } catch {
                // Leave the default message if the body is not JSON.
            }

            logLines.push(errorMessage);
            setLogs(logLines);
            return;
        }

        const responseData = await response.json();

        if (responseData.log) {
            logLines.push(responseData.log);
        }

        if (!responseData.downloadUrl) {
            logLines.push("The server did not return a download URL.");
            setLogs(logLines);
            return;
        }

        logLines.push("opening embedded file download...");
        setLogs(logLines);

        const downloadLink = document.createElement("a");
        downloadLink.href = responseData.downloadUrl;
        downloadLink.download = file.name;
        document.body.appendChild(downloadLink);
        downloadLink.click();
        downloadLink.remove();

        if (responseData.blobUrl) {
            window.setTimeout(async () => {
                try {
                    await fetch("/api/cleanup", {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify({ blobUrl: responseData.blobUrl })
                    });
                } catch {
                    // Ignore cleanup failures on the client.
                }
            }, 60000);
        }

        logLines.push("finished!");
        if (responseData.blobUrl) {
            logLines.push("cleanup scheduled in 60 seconds.");
        }
        setLogs(logLines);
    } catch (error) {
        const errorMessage = error instanceof Error ? error.message : "Unknown error.";
        logLines.push(`request failed: ${errorMessage}`);

        try {
            const debugResponse = await fetch("/api/blob-upload", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({})
            });
            const debugData = await debugResponse.json();
            if (debugData.error) {
                logLines.push(`blob-upload says: ${debugData.error}`);
            }
        } catch {
            // Ignore follow-up debug failures.
        }

        setLogs(logLines);
    } finally {
        fetchButton.disabled = false;
    }
}

fetchButton.addEventListener("click", handleFetch);
