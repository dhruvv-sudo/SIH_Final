import { apiClient } from '../apiClient';

export interface ApiNotification {
  id: string;
  category: string;
  title: string;
  detail: string;
  time: string | null;
  tone: 'green' | 'amber' | 'blue';
}

export const notificationsApi = {
  list: async (): Promise<ApiNotification[]> => {
    const { data } = await apiClient.get<ApiNotification[]>('/notifications');
    return data;
  },
};
