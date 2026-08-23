import { apiClient } from '../apiClient';

export type EntityType = 'PERSON' | 'ORGANIZATION' | 'LOCATION' | 'PRODUCT' | 'CONCEPT';

export interface InsightApiItem {
  id: string;
  document_id: string;
  title: string;
  detail: string;
  severity: 'High' | 'Medium' | 'Low';
  source: string;
  created_at: string | null;
}

export interface CrossDocumentEntity {
  id: string;
  name: string;
  type: EntityType;
  detail: string;
  related: string[];
}

export interface InsightsResponse {
  items: InsightApiItem[];
  metrics: {
    conflicts: number;
    deadlines: number;
    actions: number;
  };
  cross_document: CrossDocumentEntity[];
}

export const insightsApi = {
  list: async (): Promise<InsightsResponse> => {
    const { data } = await apiClient.get<InsightsResponse>('/insights');
    return data;
  },
};
