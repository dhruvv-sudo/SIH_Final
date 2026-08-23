import AsyncStorage from '@react-native-async-storage/async-storage';

const STORAGE_KEY = '@documind/read-notification-ids';

export async function getReadNotificationIds(): Promise<Set<string>> {
  try {
    const stored = await AsyncStorage.getItem(STORAGE_KEY);
    if (!stored) return new Set();
    const parsed = JSON.parse(stored) as string[];
    return new Set(parsed);
  } catch {
    return new Set();
  }
}

export async function markNotificationRead(id: string): Promise<void> {
  const current = await getReadNotificationIds();
  current.add(id);
  await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(Array.from(current)));
}

export async function markAllNotificationsRead(ids: string[]): Promise<void> {
  const current = await getReadNotificationIds();
  ids.forEach((id) => current.add(id));
  await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(Array.from(current)));
}
