import api from "./api";
import type { ContentType, DocumentDetail, DocumentLanguage, SurveyDocument } from "../types/document";

function base(surveyId: number) {
  return `/api/surveys/${surveyId}/documents`;
}

export const documentService = {
  list(surveyId: number) {
    return api.get<SurveyDocument[]>(base(surveyId)).then((response) => response.data);
  },
  languages(surveyId: number) {
    return api.get<DocumentLanguage[]>(`${base(surveyId)}/options`).then((response) => response.data);
  },
  upload(surveyId: number, file: File, language: string, contentType: ContentType) {
    const form = new FormData();
    form.append("file", file);
    form.append("language", language);
    form.append("content_type", contentType);
    return api.post<DocumentDetail>(base(surveyId), form, { headers: { "Content-Type": undefined } })
      .then((response) => response.data);
  },
  get(surveyId: number, id: number) {
    return api.get<DocumentDetail>(`${base(surveyId)}/${id}`).then((response) => response.data);
  },
  refresh(surveyId: number, id: number) {
    return api.post<DocumentDetail>(`${base(surveyId)}/${id}/refresh`).then((response) => response.data);
  },
  retry(surveyId: number, id: number) {
    return api.post<DocumentDetail>(`${base(surveyId)}/${id}/retry`).then((response) => response.data);
  },
  approve(surveyId: number, id: number, data: Record<string, unknown>) {
    return api.post<DocumentDetail>(`${base(surveyId)}/${id}/approve`, { data }).then((response) => response.data);
  },
  download(surveyId: number, id: number) {
    return api.get<Blob>(`${base(surveyId)}/${id}/file`, { responseType: "blob" }).then((response) => response.data);
  },
};
