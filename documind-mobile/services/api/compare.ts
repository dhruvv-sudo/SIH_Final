import { apiClient } from '../apiClient';

export interface ComparisonResult {
  id: string;
  document_a_id: string;
  document_b_id: string;
  summary: string;
  changes: {
    added: string[];
    removed: string[];
    modified: string[];
  };
  created_at: string;
}

export interface GraphNode {
  id: string;
  label: string;
  type: string;
  confidence: number;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  label: string;
  confidence: number;
}

export interface DocumentGraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export const compareApi = {
  compare: async (documentAId: string, documentBId: string): Promise<ComparisonResult> => {
    const { data } = await apiClient.post<ComparisonResult>('/documents/compare', {
      document_a_id: documentAId,
      document_b_id: documentBId,
    });
    return data;
  },

  getGraph: async (documentId: string): Promise<DocumentGraph> => {
    const { data } = await apiClient.get<DocumentGraph>(`/documents/${documentId}/graph`);
    return data;
  },
};
