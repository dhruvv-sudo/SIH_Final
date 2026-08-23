import { apiClient } from './client';

export interface DocumentResponse {
  id: string;
  filename: string;
  status: string;
  created_at: string;
}

export const fetchDocuments = async (): Promise<DocumentResponse[]> => {
  const { data } = await apiClient.get('/documents');
  return data;
};

export const uploadDocument = async (fileUri: string, filename: string): Promise<any> => {
  const formData = new FormData();
  
  formData.append('file', {
    uri: fileUri,
    name: filename,
    type: 'application/pdf',
  } as any);

  const { data } = await apiClient.post('/documents/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  
  return data;
};

export const getDocumentStatus = async (jobId: string): Promise<any> => {
  const { data } = await apiClient.get('/jobs/' + jobId);
  return data;
};
