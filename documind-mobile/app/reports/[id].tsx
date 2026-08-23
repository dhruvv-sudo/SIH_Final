import { Feather } from '@expo/vector-icons';
import { useQuery } from '@tanstack/react-query';
import { router, useLocalSearchParams } from 'expo-router';
import React from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { EmptyState, Surface } from '@/components/ui';
import { reportsApi } from '@/services/api';
import { useColors } from '@/hooks/useColors';

export default function ReportDetailScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const { id } = useLocalSearchParams<{ id: string }>();

  const reportQuery = useQuery({
    queryKey: ['report', id],
    queryFn: () => reportsApi.get(id as string),
    enabled: Boolean(id),
  });

  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={{ paddingTop: insets.top + 18, paddingBottom: insets.bottom + 30 }} showsVerticalScrollIndicator={false}>
        <View style={styles.content}>
          <View style={styles.topBar}><Pressable accessibilityRole="button" accessibilityLabel="Go back" onPress={() => router.back()} style={styles.back}><Feather name="arrow-left" size={20} color={colors.ink} /></Pressable><Text style={[styles.topBarTitle, { color: colors.ink }]} numberOfLines={1}>{reportQuery.data?.title ?? 'Report'}</Text><View style={styles.spacer} /></View>
          {reportQuery.isLoading ? (
            <ActivityIndicator style={{ marginVertical: 24 }} color={colors.info} />
          ) : reportQuery.data ? (
            <Surface>
              <Text style={[styles.reportType, { color: colors.info }]}>{reportQuery.data.report_type}</Text>
              <Text style={[styles.content2, { color: colors.ink }]}>{reportQuery.data.content}</Text>
            </Surface>
          ) : (
            <EmptyState title="Report not found" detail="It may have been removed." icon="file-minus" />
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
  topBarTitle: { flex: 1, fontSize: 14, fontFamily: 'Inter_600SemiBold', textAlign: 'center' },
  reportType: { fontSize: 11, fontFamily: 'Inter_700Bold', marginBottom: 10, textTransform: 'uppercase', letterSpacing: 0.6 },
  content2: { fontSize: 13, lineHeight: 21, fontFamily: 'Inter_400Regular' },
});
