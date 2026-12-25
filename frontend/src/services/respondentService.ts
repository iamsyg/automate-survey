import api from "./api";
import type {
  Respondent, RespondentCreate, RespondentUpdate,
  RespondentGroup, GroupCreate, AddMemberRequest,
} from "../types/respondent";

export const respondentService = {
  list(surveyId: number): Promise<Respondent[]> {
    return api.get<Respondent[]>(`/api/surveys/${surveyId}/respondents`).then((r) => r.data);
  },

  create(surveyId: number, data: RespondentCreate): Promise<Respondent> {
    return api.post<Respondent>(`/api/surveys/${surveyId}/respondents`, data).then((r) => r.data);
  },

  update(id: number, data: RespondentUpdate): Promise<Respondent> {
    return api.patch<Respondent>(`/api/respondents/${id}`, data).then((r) => r.data);
  },

  delete(id: number): Promise<void> {
    return api.delete(`/api/respondents/${id}`).then(() => undefined);
  },

  listGroups(surveyId: number): Promise<RespondentGroup[]> {
    return api.get<RespondentGroup[]>(`/api/surveys/${surveyId}/groups`).then((r) => r.data);
  },

  createGroup(surveyId: number, data: GroupCreate): Promise<RespondentGroup> {
    return api.post<RespondentGroup>(`/api/surveys/${surveyId}/groups`, data).then((r) => r.data);
  },

  addMember(groupId: number, data: AddMemberRequest): Promise<RespondentGroup> {
    return api.post<RespondentGroup>(`/api/groups/${groupId}/respondents`, data).then((r) => r.data);
  },

  getGroupMembers(groupId: number): Promise<RespondentGroup> {
    return api.get<RespondentGroup>(`/api/groups/${groupId}/respondents`).then((r) => r.data);
  },
};
