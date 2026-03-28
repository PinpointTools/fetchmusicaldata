import { handleUpload } from '@vercel/blob/client';

async function readRequestBody(request) {
  if (request?.body && typeof request.body === 'object') {
    return request.body;
  }

  if (typeof request?.json === 'function') {
    return await request.json();
  }

  return await new Promise((resolve, reject) => {
    let rawBody = '';

    request.on('data', (chunk) => {
      rawBody += chunk;
    });

    request.on('end', () => {
      try {
        resolve(JSON.parse(rawBody || '{}'));
      } catch (error) {
        reject(error);
      }
    });

    request.on('error', reject);
  });
}

function sendJson(response, statusCode, body) {
  if (response) {
    return response.status(statusCode).json(body);
  }

  return Response.json(body, { status: statusCode });
}

export default async function handler(request, response) {
  let body;

  try {
    body = await readRequestBody(request);

    const uploadResponse = await handleUpload({
      body,
      request,
      onBeforeGenerateToken: async () => {
        return {
          allowedContentTypes: [
            'audio/mpeg',
            'audio/mp4',
            'audio/x-m4a',
            'audio/flac',
            'audio/ogg',
            'audio/wav',
            'application/octet-stream',
          ],
          addRandomSuffix: true,
          maximumSizeInBytes: 100 * 1024 * 1024,
          tokenPayload: JSON.stringify({ source: 'fetch-musical-data' }),
        };
      },
    });

    return sendJson(response, 200, uploadResponse);
  } catch (error) {
    const message = error instanceof Error ? error.message : 'Blob upload setup failed.';
    return sendJson(response, 400, { error: message });
  }
}
