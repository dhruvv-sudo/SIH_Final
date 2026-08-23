import { Feather } from '@expo/vector-icons';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { router } from 'expo-router';
import React, { useMemo } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { AppHeader, EmptyState, Surface } from '@/components/ui';
import { adaptNotification } from '@/services/adapters';
import { notificationsApi } from '@/services/api';
import { getReadNotificationIds, markAllNotificationsRead, markNotificationRead } from '@/services/notificationsReadStore';
import { useColors } from '@/hooks/useColors';

export default function NotificationsScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const queryClient = useQueryClient();

  const notificationsQuery = useQuery({ queryKey: ['notifications'], queryFn: notificationsApi.list });
  const readIdsQuery = useQuery({ queryKey: ['notification-read-ids'], queryFn: getReadNotificationIds });

  const items = useMemo(
    () => (notificationsQuery.data ?? []).map((item) => adaptNotification(item, readIdsQuery.data ?? new Set())),
    [notificationsQuery.data, readIdsQuery.data],
  );
  const unread = items.filter((item) => !item.read).length;

  const markAllRead = async () => {
    await markAllNotificationsRead(items.map((item) => item.id));
    queryClient.invalidateQueries({ queryKey: ['notification-read-ids'] });
  };

  const openNotification = async (id: string) => {
    await markNotificationRead(id);
    queryClient.invalidateQueries({ queryKey: ['notification-read-ids'] });
  };

  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={{ paddingTop: insets.top + 18, paddingBottom: insets.bottom + 30 }} showsVerticalScrollIndicator={false}>
        <View style={styles.content}>
          <View style={styles.topBar}><Pressable accessibilityRole="button" accessibilityLabel="Go back" onPress={() => router.back()} style={styles.back}><Feather name="arrow-left" size={20} color={colors.ink} /></Pressable><Text style={[styles.topBarTitle, { color: colors.ink }]}>Notifications</Text><View style={styles.spacer} /></View>
          <AppHeader title="Notifications" subtitle={unread ? `${unread} items need your attention` : 'You are up to date'} />
          {unread ? <Pressable accessibilityRole="button" accessibilityLabel="Mark all notifications as read" onPress={markAllRead} style={styles.markRead}><Feather name="check" size={14} color={colors.info} /><Text style={[styles.markReadText, { color: colors.info }]}>Mark all as read</Text></Pressable> : null}
          {notificationsQuery.isLoading ? (
            <ActivityIndicator style={{ marginVertical: 24 }} color={colors.info} />
          ) : notificationsQuery.isError ? (
            <EmptyState title="Can't reach the backend" detail="Check that the DocuMind AI server is running." icon="wifi-off" />
          ) : items.length ? (
            items.map((item) => (
              <Pressable key={item.id} accessibilityRole="button" accessibilityLabel={`Open notification: ${item.title}`} onPress={() => openNotification(item.id)}>
                <Surface style={[styles.item, !item.read && { borderLeftColor: colors.info, borderLeftWidth: 3 }]}>
                  <View style={[styles.itemIcon, { backgroundColor: item.tone === 'green' ? colors.successSoft : item.tone === 'amber' ? colors.warningSoft : colors.infoSoft }]}>
                    <Feather name={item.tone === 'green' ? 'check-circle' : item.tone === 'amber' ? 'alert-triangle' : 'file-text'} size={17} color={item.tone === 'green' ? colors.success : item.tone === 'amber' ? colors.warning : colors.info} />
                  </View>
                  <View style={styles.itemCopy}>
                    <View style={styles.itemTitleRow}><Text style={[styles.itemTitle, { color: colors.ink }]}>{item.title}</Text>{!item.read ? <View style={[styles.unreadDot, { backgroundColor: colors.info }]} /> : null}</View>
                    <Text style={[styles.itemDetail, { color: colors.slate }]}>{item.detail}</Text>
                    <Text style={[styles.itemTime, { color: colors.slate }]}>{item.category} \u00b7 {item.time}</Text>
                  </View>
                </Surface>
              </Pressable>
            ))
          ) : (
            <EmptyState title="No notifications" detail="Updates about processing, insights, and reports will appear here." icon="bell-off" />
          )}
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { paddingHorizontal: 18 },
  topBar: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20 },
  back: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  spacer: { width: 44 },
  topBarTitle: { fontSize: 14, fontFamily: 'Inter_600SemiBold' },
  markRead: { minHeight: 44, flexDirection: 'row', alignItems: 'center', gap: 7, alignSelf: 'flex-end', paddingHorizontal: 4, marginBottom: 8 },
  markReadText: { fontSize: 11, fontFamily: 'Inter_600SemiBold' },
  item: { flexDirection: 'row', gap: 11, marginBottom: 9, minHeight: 86 },
  itemIcon: { width: 36, height: 36, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  itemCopy: { flex: 1 },
  itemTitleRow: { flexDirection: 'row', alignItems: 'center', gap: 7 },
  itemTitle: { flex: 1, fontSize: 12, lineHeight: 17, fontFamily: 'Inter_600SemiBold' },
  unreadDot: { width: 7, height: 7, borderRadius: 4 },
  itemDetail: { fontSize: 11, lineHeight: 16, fontFamily: 'Inter_400Regular', marginTop: 4 },
  itemTime: { fontSize: 10, fontFamily: 'Inter_500Medium', marginTop: 7 },
});
