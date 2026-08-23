import { apiClient } from '../apiClient';

export interface ApiReport {
  id: string;
  title: string;
  report_type: string;
  status: string;
  created_at: string | null;
  document_ids: string[];
  content?: string;
}

export const reportsApi = {
  list: async (): Promise<ApiReport[]> => {
    const { data } = await apiClient.get<ApiReport[]>('/reports');
    return data;
  },

  get: async (id: string): Promise<ApiReport> => {
    const { data } = await apiClient.get<ApiReport>(`/reports/${id}`);
    return data;
  },

  generate: async (reportType: string, documentIds?: string[]): Promise<ApiReport> => {
    const { data } = await apiClient.post<ApiReport>('/reports', {
      report_type: reportType,
      document_ids: documentIds,
    });
    return data;
  },
};
