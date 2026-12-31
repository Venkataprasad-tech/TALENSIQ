/**
 * frontend/src/utils/downloadFile.js
 * Helpers for downloading files (such as the PDF score report) from the API.
 */

/** Read the file name from a Content-Disposition header (falls back safely). */
export const filenameFromDisposition = (header, fallback = "TALENSIQ-Report.pdf") => {
  if (!header) return fallback;
  const match = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(header);
  return match ? decodeURIComponent(match[1]) : fallback;
};

/** Save a Blob to the user's computer. */
export const saveBlob = (blob, filename) => {
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => window.URL.revokeObjectURL(url), 1000);
};

/**
 * Error text from an API call. Works for normal JSON errors and for
 * requests made with responseType "blob" (where the body is a Blob).
 */
export const getApiErrorMessage = async (error, fallback) => {
  const data = error?.response?.data;
  try {
    if (data instanceof Blob) {
      const parsed = JSON.parse(await data.text());
      if (typeof parsed?.detail === "string") return parsed.detail;
    } else if (typeof data?.detail === "string") {
      return data.detail;
    }
  } catch {
    /* fall through to the fallback message */
  }
  return fallback;
};