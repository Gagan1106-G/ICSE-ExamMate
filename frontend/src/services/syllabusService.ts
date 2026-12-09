import api from "./api";
export interface Chapter {
  id: number;
  syllabus_version_id: number;
  chapter_number: number;
  title: string;
  description: string | null;
}
export interface Topic {
  id: number;
  chapter_id: number;
  topic_number: number;
  title: string;
  description: string | null;
}
export const getChapters = async (
  subjectId: number,
  examYear: number = 2027
): Promise<Chapter[]> => {
  const response = await api.get<Chapter[]>(
    `/api/subjects/${subjectId}/years/${examYear}/chapters`
  );
  return response.data;
};
export const getTopics = async (
  chapterId: number
): Promise<Topic[]> => {
  const response = await api.get<Topic[]>(
    `/api/chapters/${chapterId}/topics`
  );
  return response.data;
};
