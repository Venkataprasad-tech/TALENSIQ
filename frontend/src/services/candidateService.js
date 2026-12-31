import api from "./api";
import { filenameFromDisposition } from "../utils/downloadFile";

export const getMyProfile = async () => {
  const response = await api.get("/candidates/me");
  return response.data;
};

export const updateMyProfile = async (profile) => {
  const response = await api.patch("/candidates/me", profile);
  return response.data;
};

export const getMyResults = async () => {
  const response = await api.get("/candidates/results");
  return response.data;
};

export const getMyResult = async (interviewId) => {
  const response = await api.get(`/candidates/results/${encodeURIComponent(interviewId)}`);
  return response.data;
};

/** Download my PDF score report. */
export const downloadMyResultPdf = async (interviewId) => {
  const response = await api.get(
    `/candidates/results/${encodeURIComponent(interviewId)}/pdf`,
    { responseType: "blob" }
  );
  return {
    blob: response.data,
    filename: filenameFromDisposition(response.headers?.["content-disposition"]),
  };
};