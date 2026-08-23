import { Feather } from '@expo/vector-icons';
import { useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import React from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { DocumentCard } from '@/components/DocumentCard';
import { AppHeader, MetricCard, SectionTitle, Surface } from '@/components/ui';
import { useAuth } from '@/context/AuthContext';
import { useColors } from '@/hooks/useColors';
import { adaptDocument, adaptInsight } from '@/services/adapters';
import { documentsApi, insightsApi, notificationsApi } from '@/services/api';

export default function HomeScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const { user } = useAuth();

  const documentsQuery = useQuery({
    queryKey: ['documents'],
    queryFn: documentsApi.list,
    select: (docs) => docs.map(adaptDocument),
  });

  const insightsQuery = useQuery({
    queryKey: ['insights'],
    queryFn: insightsApi.list,
  });

  const notificationsQuery = useQuery({
    queryKey: ['notifications'],
    queryFn: notificationsApi.list,
  });

  const documents = documentsQuery.data ?? [];
  const insightItems = (insightsQuery.data?.items ?? []).map(adaptInsight);
  const activity = (notificationsQuery.data ?? []).slice(0, 4);

  const processedCount = documents.filter((d) => d.status === 'Processed' || d.status === 'Needs Review').length;
  const needsReviewCount = documents.filter((d) => d.status === 'Needs Review').length;
  const conflictsCount = insightsQuery.data?.metrics.conflicts ?? 0;

  const dashboardMetrics = [
    { label: 'Total documents', value: String(documents.length), detail: 'Your workspace', icon: 'file-text', tone: 'navy' as const },
    { label: 'Processed', value: String(processedCount), detail: documents.length ? `${Math.round((processedCount / documents.length) * 100)}% of workspace` : 'No documents yet', icon: 'check-circle', tone: 'green' as const },
    { label: 'Needs review', value: String(needsReviewCount), detail: 'Human review recommended', icon: 'eye', tone: 'amber' as const },
    { label: 'Conflicts', value: String(conflictsCount), detail: 'Across your documents', icon: 'alert-triangle', tone: 'red' as const },
  ];

  const isLoading = documentsQuery.isLoading || insightsQuery.isLoading;
  const hasError = documentsQuery.isError || insightsQuery.isError;

  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={{ paddingTop: insets.top + 18, paddingBottom: insets.bottom + 100 }} showsVerticalScrollIndicator={false}>
        <View style={styles.content}>
          <AppHeader title={`Good morning, ${user?.name.split(' ')[0] ?? 'there'}`} subtitle="Your intelligence workspace at a glance." onProfile={() => router.push('/(tabs)/profile')} initials={user?.initials} />

          {hasError ? (
            <View style={[styles.demoBanner, { backgroundColor: colors.warningSoft, borderColor: colors.warningBorder }]}>
              <Feather name="wifi-off" size={15} color={colors.warning} />
              <Text style={[styles.demoBannerText, { color: colors.secondaryForeground }]}>Can't reach the backend. Pull to retry once it's running.</Text>
            </View>
          ) : null}

          {isLoading ? (
            <ActivityIndicator style={{ marginVertical: 24 }} color={colors.info} />
          ) : (
            <>
              <SectionTitle title="Workspace overview" />
              <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.metricsRow}>
                {dashboardMetrics.map((metric) => <MetricCard key={metric.label} label={metric.label} value={metric.value} detail={metric.detail} icon={metric.icon as keyof typeof Feather.glyphMap} tone={metric.tone} />)}
              </ScrollView>

              <SectionTitle title="Quick actions" />
              <View style={styles.actionsGrid}>
                <ActionTile icon="camera" label="Scan document" detail="Capture a page" onPress={() => router.push('/(tabs)/scan')} />
                <ActionTile icon="upload-cloud" label="Upload document" detail="Choose a file" onPress={() => router.push('/upload')} />
                <ActionTile icon="message-square" label="Ask AI" detail="Query your sources" onPress={() => router.push('/(tabs)/ai')} />
                <ActionTile icon="copy" label="Compare" detail="Find differences" onPress={() => router.push('/compare')} />
              </View>

              <SectionTitle title="Recent documents" action="View all" onAction={() => router.push('/(tabs)/documents')} />
              {documents.length ? (
                documents.slice(0, 3).map((document) => <DocumentCard key={document.id} document={document} />)
              ) : (
                <Surface style={styles.emptyCard}>
                  <Text style={[styles.emptyText, { color: colors.slate }]}>No documents yet. Scan or upload one to get started.</Text>
                </Surface>
              )}

              <SectionTitle title="Important insights" action="See all" onAction={() => router.push('/insights')} />
              {insightItems.length ? insightItems.map((insight) => (
                <Surface key={insight.id} style={styles.insightCard}>
                  <View style={[styles.insightIcon, { backgroundColor: insight.severity === 'High' ? colors.warningSoft : insight.severity === 'Medium' ? colors.warningSoft : colors.infoSoft }]}>
                    <Feather name={insight.severity !== 'Low' ? 'alert-triangle' : 'calendar'} size={17} color={insight.severity !== 'Low' ? colors.warning : colors.info} />
                  </View>
                  <View style={styles.insightCopy}><Text style={[styles.insightTitle, { color: colors.ink }]}>{insight.title}</Text><Text style={[styles.insightDetail, { color: colors.slate }]}>{insight.detail}</Text><Text style={[styles.insightSource, { color: colors.info }]}>{insight.source}</Text></View>
                </Surface>
              )) : (
                <Surface style={styles.emptyCard}>
                  <Text style={[styles.emptyText, { color: colors.slate }]}>No insights yet. They'll appear once documents finish processing.</Text>
                </Surface>
              )}

              <SectionTitle title="Processing activity" />
              <Surface>
                {activity.length ? activity.map((item, index) => (
                  <View key={item.id} style={[styles.activityRow, index < activity.length - 1 && { borderBottomWidth: 1, borderBottomColor: colors.border }]}>
                    <View style={[styles.activityIcon, { backgroundColor: item.tone === 'green' ? colors.successSoft : item.tone === 'amber' ? colors.warningSoft : colors.infoSoft }]}>
                      <Feather name={item.tone === 'green' ? 'check-circle' : item.tone === 'amber' ? 'alert-triangle' : 'file-plus'} size={16} color={item.tone === 'green' ? colors.success : item.tone === 'amber' ? colors.warning : colors.info} />
                    </View>
                    <View style={styles.activityCopy}><Text style={[styles.activityTitle, { color: colors.ink }]}>{item.title}</Text><Text style={[styles.activityDetail, { color: colors.slate }]}>{item.detail}</Text></View>
                  </View>
                )) : (
                  <View style={styles.activityRow}>
                    <Text style={[styles.activityDetail, { color: colors.slate }]}>No activity yet.</Text>
                  </View>
                )}
              </Surface>
            </>
          )}
        </View>
      </ScrollView>
    </View>
  );
}

function ActionTile({ icon, label, detail, onPress }: { icon: keyof typeof Feather.glyphMap; label: string; detail: string; onPress: () => void }) {
  const colors = useColors();
  return (
    <Pressable accessibilityRole="button" accessibilityLabel={label} onPress={onPress} style={({ pressed }) => [styles.actionTile, { backgroundColor: colors.white, borderColor: colors.border }, pressed && { opacity: 0.78 }]}>
      <View style={[styles.actionIcon, { backgroundColor: colors.paleBlue }]}><Feather name={icon} size={18} color={colors.info} /></View>
      <Text style={[styles.actionLabel, { color: colors.ink }]}>{label}</Text>
      <Text style={[styles.actionDetail, { color: colors.slate }]}>{detail}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { paddingHorizontal: 18 },
  demoBanner: { flexDirection: 'row', alignItems: 'center', gap: 8, padding: 11, borderRadius: 10, borderWidth: 1, marginBottom: 22 },
  demoBannerText: { flex: 1, fontSize: 11, fontFamily: 'Inter_500Medium' },
  metricsRow: { gap: 10, paddingBottom: 24 },
  actionsGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 10, marginBottom: 24 },
  actionTile: { width: '48%', borderWidth: 1, borderRadius: 14, padding: 13, minHeight: 112 },
  actionIcon: { width: 33, height: 33, borderRadius: 10, alignItems: 'center', justifyContent: 'center', marginBottom: 10 },
  actionLabel: { fontSize: 12, fontFamily: 'Inter_600SemiBold' },
  actionDetail: { fontSize: 10, fontFamily: 'Inter_400Regular', marginTop: 4 },
  emptyCard: { marginBottom: 16 },
  emptyText: { fontSize: 12, fontFamily: 'Inter_400Regular', lineHeight: 18 },
  insightCard: { flexDirection: 'row', gap: 12, marginBottom: 10 },
  insightIcon: { width: 34, height: 34, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  insightCopy: { flex: 1 },
  insightTitle: { fontSize: 13, fontFamily: 'Inter_600SemiBold' },
  insightDetail: { fontSize: 11, lineHeight: 16, fontFamily: 'Inter_400Regular', marginTop: 4 },
  insightSource: { fontSize: 10, fontFamily: 'Inter_600SemiBold', marginTop: 7 },
  activityRow: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingVertical: 13 },
  activityIcon: { width: 32, height: 32, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  activityCopy: { flex: 1 },
  activityTitle: { fontSize: 12, fontFamily: 'Inter_600SemiBold' },
  activityDetail: { fontSize: 10, fontFamily: 'Inter_400Regular', marginTop: 3 },
  activityTime: { fontSize: 9, fontFamily: 'Inter_400Regular' },
});
