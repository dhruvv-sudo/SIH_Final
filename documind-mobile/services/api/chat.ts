import { apiClient } from '../apiClient';

export interface ChatCitation {
  id: string;
  document_id: string;
  chunk_id: string;
  page?: string | null;
  snippet: string;
  retrieval_score: number;
}

export interface ChatResponse {
  answer: string;
  citations: ChatCitation[];
}

export const chatApi = {
  ask: async (query: string, documentIds?: string[]): Promise<ChatResponse> => {
    const { data } = await apiClient.post<ChatResponse>('/chat', {
      query,
      document_ids: documentIds ?? [],
    });
    return data;
  },
};
