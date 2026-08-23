import { apiClient } from './client';

export interface Citation {
  id: string;
  document_id: string;
  chunk_id: string;
  snippet: string;
}

export interface ChatResponse {
  answer: string;
  citations: Citation[];
}

export const sendMessage = async (message: string, documentIds?: string[]): Promise<ChatResponse> => {
  const payload: any = {
    query: message,
    document_ids: documentIds || [],
  };
  
  const { data } = await apiClient.post('/chat', payload);
  return data;
};
