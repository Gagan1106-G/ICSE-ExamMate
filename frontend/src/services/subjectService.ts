import api from "./api";

export interface Subject {
  id: number;
  code: string;
  name: string;
  description: string | null;
  display_order: number;
  is_active: boolean;
}

export const getSubjects = async (): Promise<Subject[]> => {
  const response = await api.get<Subject[]>("/api/subjects/");
  return response.data;
};

export const getSubjectById = async (
  subjectId: number
): Promise<Subject> => {
  const response = await api.get<Subject>(`/api/subjects/${subjectId}`);
  return response.data;
};