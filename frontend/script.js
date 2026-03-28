const fileInput = document.getElementById("fileInput");
const titleInput = document.getElementById("titleInput");
const artistInput = document.getElementById("artistInput");
const fetchButton = document.getElementById("fetchButton");
const logger = document.getElementById("logger");

function setLogs(lines) {
    logger.textContent = lines.join("\n");
}

function getDownloadName(response) {
    const disposition = response.headers.get("Content-Disposition");

    if (!disposition) {
        return "embedded-file";
    }

    const utf8Match = disposition.match(/filename\*=UTF-8''([^;]+)/i);
    if (utf8Match) {
        return decodeURIComponent(utf8Match[1]);
    }

    const asciiMatch = disposition.match(/filename="?([^"]+)"?/i);
    if (asciiMatch) {
        return asciiMatch[1];
    }

    return "embedded-file";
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
        const formData = new FormData();
        formData.append("fileInput", file);
        formData.append("titleInput", title);
        formData.append("artistInput", artist);

        logLines.push("uploading file to server...");
        logLines.push("fetching metadata and lyrics...");
        setLogs(logLines);

        const response = await fetch("/api/embed", {
            method: "POST",
            body: formData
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

        const serverLog = response.headers.get("X-Embed-Log");
        if (serverLog) {
            logLines.push(serverLog);
        }

        logLines.push("downloading embedded file...");
        setLogs(logLines);

        const responseBlob = await response.blob();
        const downloadUrl = URL.createObjectURL(responseBlob);
        const downloadLink = document.createElement("a");
        downloadLink.href = downloadUrl;
        downloadLink.download = getDownloadName(response);
        document.body.appendChild(downloadLink);
        downloadLink.click();
        downloadLink.remove();
        URL.revokeObjectURL(downloadUrl);

        logLines.push("finished!");
        setLogs(logLines);
    } catch (error) {
        const errorMessage = error instanceof Error ? error.message : "Unknown error.";
        logLines.push(`request failed: ${errorMessage}`);
        setLogs(logLines);
    } finally {
        fetchButton.disabled = false;
    }
}

fetchButton.addEventListener("click", handleFetch);
