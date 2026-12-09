import api from "./api";
export interface LearningSubtopic {
  id: number;
  topic_id: number;
  subtopic_number: number;
  title: string;
  description: string | null;
}
export interface LearningContent {
  id: number;
  topic_id: number;
  subtopic_id: number | null;
  title: string;
  content_type: string;
  content: string;
  display_order: number;
}
export interface LearningExample {
  id: number;
  topic_id: number;
  subtopic_id: number | null;
  title: string;
  question: string;
  solution: string;
  difficulty: string;
  display_order: number;
}
export interface PracticeQuestion {
  id: number;
  topic_id: number;
  subtopic_id: number | null;
  question: string;
  question_type: string;
  options: Record<string, unknown> | unknown[] | null;
  difficulty: string;
  marks: number;
}
export interface PracticeAnswerSubmission {
  answer: string;
}
export interface PracticeAnswerResult {
  is_correct: boolean;
  correct_answer: string;
  explanation: string | null;
}
export interface LearningResource {
  id: number;
  topic_id: number;
  subtopic_id: number | null;
  title: string;
  resource_type: string;
  url: string;
  description: string | null;
  display_order: number;
}
export interface TopicLearning {
  id: number;
  chapter_id: number;
  topic_number: number;
  title: string;
  description: string | null;
  subtopics: LearningSubtopic[];
  lessons: LearningContent[];
  examples: LearningExample[];
  practice_questions: PracticeQuestion[];
  resources: LearningResource[];
}

export interface UploadedTopicMaterial {
  material_type: "page" | "question";
  document_id: number;
  filename: string;
  file_type?: string;
  page_number: number;
  question_number: string | null;
  title: string;
  excerpt: string;
  matched_terms: string[];
  subject_id: number | null;
  topic_id: number;
  subtopic_id: number | null;
  classification_source?: "syllabus_mapping" | "content_suggestion" | "paper_code_inference" | "filename_inference" | "content_inference" | "user_selected";
}
export interface UploadedTopicMaterialsResponse {
  topic_id: number;
  subtopic_id: number | null;
  topic_title: string;
  subject_id: number | null;
  materials: UploadedTopicMaterial[];
  note: string;
}

export type ProgressStatus =
  | "not_started"
  | "in_progress"
  | "completed";
export interface TopicProgress {
  topic_id: number;
  status: ProgressStatus;
  completion_percentage: number;
  updated_at: string | null;
}
export interface ProgressUpdate {
  status: ProgressStatus;
  completion_percentage: number;
}
export const getTopicLearning = async (
  topicId: number
): Promise<TopicLearning> => {
  const response = await api.get<TopicLearning>(
    `/api/topics/${topicId}/learning`
  );
  return response.data;
};
export const getTopicUploadedMaterials = async (
  topicId: number,
  subtopicId?: number | null,
): Promise<UploadedTopicMaterialsResponse> => {
  const response = await api.get<UploadedTopicMaterialsResponse>(
    `/api/topics/${topicId}/uploaded-materials`,
    { params: subtopicId ? { subtopic_id: subtopicId } : {} },
  );
  return response.data;
};
export const submitPracticeAnswer = async (
  topicId: number,
  questionId: number,
  submission: PracticeAnswerSubmission
): Promise<PracticeAnswerResult> => {
  const response = await api.post<PracticeAnswerResult>(
    `/api/topics/${topicId}/practice/${questionId}/submit`,
    submission
  );
  return response.data;
};
export const getTopicProgress = async (
  topicId: number
): Promise<TopicProgress> => {
  const response = await api.get<TopicProgress>(
    `/api/progress/${topicId}`
  );
  return response.data;
};
export const updateTopicProgress = async (
  topicId: number,
  progress: ProgressUpdate
): Promise<TopicProgress> => {
  const response = await api.put<TopicProgress>(
    `/api/progress/${topicId}`,
    progress
  );
  return response.data;
};
