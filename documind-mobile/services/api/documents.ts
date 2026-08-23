import { apiClient } from '../apiClient';

export type ApiDocumentStatus = 'UPLOADING' | 'QUEUED' | 'PROCESSING' | 'COMPLETED' | 'FAILED';

export interface ApiDocument {
  id: string;
  user_id?: string | null;
  tenant_id?: string | null;
  filename: string;
  mime_type?: string | null;
  file_size?: number | null;
  storage_key?: string | null;
  content_sha256?: string | null;
  scan_status?: string | null;
  status: ApiDocumentStatus;
  page_count?: number | null;
  title?: string | null;
  summary?: string | null;
  category?: string | null;
  confidence?: number | null;
  risk?: string | null;
  created_at: string;
  updated_at?: string | null;
  completed_at?: string | null;
  error?: string | null;
}

export interface UploadResponse {
  document_id: string;
  job_id: string;
  status: string;
}

export interface DocumentStatusResponse {
  document_id: string;
  status: string;
  error?: string | null;
  job: {
    stage: string;
    progress: number;
    message: string;
    error_message?: string | null;
  };
}

export const documentsApi = {
  list: async (): Promise<ApiDocument[]> => {
    const { data } = await apiClient.get<ApiDocument[]>('/documents');
    return data;
  },

  getById: async (id: string): Promise<ApiDocument> => {
    const { data } = await apiClient.get<ApiDocument>(`/documents/${id}`);
    return data;
  },

  getStatus: async (id: string): Promise<DocumentStatusResponse> => {
    const { data } = await apiClient.get<DocumentStatusResponse>(`/documents/${id}/status`);
    return data;
  },

  upload: async (fileUri: string, filename: string, mimeType: string): Promise<UploadResponse> => {
    const formData = new FormData();
    formData.append('file', {
      uri: fileUri,
      name: filename,
      type: mimeType || 'application/octet-stream',
    } as unknown as Blob);

    const { data } = await apiClient.post<UploadResponse>('/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  remove: async (id: string): Promise<void> => {
    await apiClient.delete(`/documents/${id}`);
  },

  reprocess: async (id: string): Promise<{ status: string }> => {
    const { data } = await apiClient.post<{ status: string }>(`/documents/${id}/reprocess`);
    return data;
  },
};
