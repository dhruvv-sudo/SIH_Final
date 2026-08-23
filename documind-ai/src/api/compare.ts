import { apiClient } from './client';

export interface ComparisonResponse {
  summary: string;
  changes: {
    added: string[];
    removed: string[];
    modified: string[];
  };
}

export const compareDocuments = async (docId1: string, docId2: string): Promise<ComparisonResponse> => {
  const { data } = await apiClient.post('/documents/compare', {
    document_a_id: docId1, document_b_id: docId2,
  });
  return data;
};

export const getDocumentGraph = async (documentId: string): Promise<any> => {
  const { data } = await apiClient.get('/documents/' + documentId + '/graph');
  return data;
};
