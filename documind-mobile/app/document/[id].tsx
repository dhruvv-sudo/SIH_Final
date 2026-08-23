import { Feather } from '@expo/vector-icons';
import { useQuery } from '@tanstack/react-query';
import { router, useLocalSearchParams } from 'expo-router';
import React, { useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { EmptyState, PrimaryButton, StatusBadge, Surface } from '@/components/ui';
import { adaptDocument } from '@/services/adapters';
import { compareApi, documentsApi, insightsApi } from '@/services/api';
import { useColors } from '@/hooks/useColors';

const tabs = ['Overview', 'Extracted entities', 'Insights'];

export default function DocumentDetailsScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const { id } = useLocalSearchParams<{ id: string }>();
  const [activeTab, setActiveTab] = useState('Overview');

  const documentQuery = useQuery({
    queryKey: ['document', id],
    queryFn: () => documentsApi.getById(id as string),
    enabled: Boolean(id),
    select: adaptDocument,
  });

  const graphQuery = useQuery({
    queryKey: ['document-graph', id],
    queryFn: () => compareApi.getGraph(id as string),
    enabled: Boolean(id) && activeTab === 'Extracted entities',
  });

  const insightsQuery = useQuery({
    queryKey: ['insights'],
    queryFn: insightsApi.list,
    enabled: activeTab === 'Insights',
  });

  if (documentQuery.isLoading) {
    return (
      <View style={[styles.root, styles.centered, { backgroundColor: colors.background }]}>
        <ActivityIndicator color={colors.info} />
      </View>
    );
  }

  const document = documentQuery.data;

  if (!document) {
    return (
      <View style={[styles.root, { backgroundColor: colors.background, paddingTop: insets.top + 18 }]}>
        <EmptyState title="Document not found" detail="It may have been removed." icon="file-minus" />
      </View>
    );
  }

  const documentInsights = (insightsQuery.data?.items ?? []).filter((item) => item.document_id === id);

  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={{ paddingTop: insets.top + 16, paddingBottom: insets.bottom + 32 }} showsVerticalScrollIndicator={false}>
        <View style={styles.content}>
          <View style={styles.topBar}><Pressable accessibilityRole="button" accessibilityLabel="Go back" onPress={() => router.back()} style={styles.back}><Feather name="arrow-left" size={19} color={colors.ink} /></Pressable><Text style={[styles.topBarTitle, { color: colors.ink }]}>Document details</Text><Pressable accessibilityRole="button" accessibilityLabel="Compare this document" onPress={() => router.push('/compare')} style={styles.moreButton}><Feather name="git-merge" size={18} color={colors.ink} /></Pressable></View>
          <View style={styles.documentHeading}><View style={[styles.bigFileIcon, { backgroundColor: colors.infoSoft }]}><Feather name={document.type === 'Image' ? 'image' : 'file-text'} size={24} color={colors.info} /></View><View style={styles.headingCopy}><Text style={[styles.documentName, { color: colors.ink }]}>{document.name}</Text><Text style={[styles.documentMeta, { color: colors.slate }]}>{document.type} \u00b7 {document.pages || '?'} pages \u00b7 {document.uploaded}</Text></View></View>
          <View style={styles.badges}><StatusBadge status={document.status} />{document.status !== 'Processing' && document.status !== 'Uploaded' ? <View style={[styles.confidenceBadge, { backgroundColor: colors.successSoft }]}><Feather name="check" size={12} color={colors.success} /><Text style={[styles.confidenceText, { color: colors.success }]}>{document.confidence}% confidence</Text></View> : null}</View>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={[styles.tabRow, { borderBottomColor: colors.border }]}>{tabs.map((tab) => <Pressable key={tab} onPress={() => setActiveTab(tab)} style={[styles.tab, activeTab === tab && { borderBottomColor: colors.info }]}><Text style={[styles.tabText, { color: activeTab === tab ? colors.info : colors.slate }]}>{tab}</Text></Pressable>)}</ScrollView>

          {activeTab === 'Overview' ? (
            <>
              <Surface style={styles.summary}>
                <View style={styles.sectionHead}><Text style={[styles.sectionTitle, { color: colors.ink }]}>AI summary</Text><View style={[styles.aiTag, { backgroundColor: colors.infoSoft }]}><Feather name="aperture" size={12} color={colors.info} /><Text style={[styles.aiTagText, { color: colors.info }]}>AI generated</Text></View></View>
                <Text style={[styles.summaryText, { color: colors.slate }]}>{document.summary}</Text>
              </Surface>
              <Text style={[styles.label, { color: colors.ink }]}>Key fields</Text>
              <View style={styles.fieldGrid}>
                <Field label="Classification" value={document.category} />
                <Field label="Pages" value={document.pages ? String(document.pages) : 'Unknown'} />
                <Field label="Review status" value={document.status} />
                <Field label="Risk level" value={document.risk} />
              </View>
              {document.status === 'Needs Review' ? (
                <Surface style={[styles.reviewBanner, { backgroundColor: colors.warningSoft, borderColor: colors.warningBorder }]}>
                  <Feather name="eye" size={17} color={colors.warning} />
                  <View style={styles.reviewCopy}><Text style={[styles.reviewTitle, { color: colors.ink }]}>Human review recommended</Text><Text style={[styles.reviewDetail, { color: colors.slate }]}>This document was flagged as {document.risk.toLowerCase()} risk during analysis.</Text></View>
                </Surface>
              ) : null}
              <PrimaryButton label="Ask AI about this document" icon="message-square" secondary onPress={() => router.push('/(tabs)/ai')} />
            </>
          ) : activeTab === 'Extracted entities' ? (
            graphQuery.isLoading ? (
              <ActivityIndicator style={{ marginVertical: 20 }} color={colors.info} />
            ) : graphQuery.data?.nodes.length ? (
              <>
                <Text style={[styles.label, { color: colors.ink }]}>Extracted entities</Text>
                {graphQuery.data.nodes.map((node) => (
                  <Surface key={node.id} style={styles.extraction}>
                    <View style={styles.extractionCopy}>
                      <Text style={[styles.fieldLabel, { color: colors.slate }]}>{node.type}</Text>
                      <Text style={[styles.fieldValue, { color: colors.ink }]}>{node.label}</Text>
                    </View>
                    <Text style={[styles.extractionConfidence, { color: colors.success }]}>{Math.round(node.confidence * 100)}%</Text>
                  </Surface>
                ))}
              </>
            ) : (
              <EmptyState title="No entities extracted" detail="This document may still be processing, or no recognizable entities were found." icon="share-2" />
            )
          ) : (
            insightsQuery.isLoading ? (
              <ActivityIndicator style={{ marginVertical: 20 }} color={colors.info} />
            ) : documentInsights.length ? (
              <>
                <Text style={[styles.label, { color: colors.ink }]}>Document insights</Text>
                {documentInsights.map((insight) => (
                  <Surface key={insight.id} style={styles.insight}>
                    <View style={[styles.insightIcon, { backgroundColor: insight.severity === 'Low' ? colors.infoSoft : colors.warningSoft }]}><Feather name={insight.severity === 'Low' ? 'calendar' : 'alert-triangle'} size={17} color={insight.severity === 'Low' ? colors.info : colors.warning} /></View>
                    <View style={styles.reviewCopy}><Text style={[styles.reviewTitle, { color: colors.ink }]}>{insight.title}</Text><Text style={[styles.reviewDetail, { color: colors.slate }]}>{insight.detail}</Text></View>
                  </Surface>
                ))}
              </>
            ) : (
              <EmptyState title="No insights for this document" detail="Insights appear here when risk language or notable content is detected." icon="check-circle" />
            )
          )}
        </View>
      </ScrollView>
    </View>
  );
}

function Field({ label, value }: { label: string; value: string }) {
  const colors = useColors();
  return <Surface style={styles.field}><Text style={[styles.fieldLabel, { color: colors.slate }]}>{label}</Text><Text style={[styles.fieldValue, { color: colors.ink }]}>{value}</Text></Surface>;
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  centered: { alignItems: 'center', justifyContent: 'center' },
  content: { paddingHorizontal: 18 },
  topBar: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 23 },
  back: { width: 44, height: 44, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  moreButton: { width: 44, height: 44, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  topBarTitle: { fontSize: 14, fontFamily: 'Inter_600SemiBold' },
  documentHeading: { flexDirection: 'row', gap: 12, alignItems: 'center' },
  bigFileIcon: { width: 52, height: 52, borderRadius: 15, alignItems: 'center', justifyContent: 'center' },
  headingCopy: { flex: 1 },
  documentName: { fontSize: 18, lineHeight: 23, fontFamily: 'Inter_700Bold' },
  documentMeta: { fontSize: 11, fontFamily: 'Inter_400Regular', marginTop: 4 },
  badges: { flexDirection: 'row', gap: 8, alignItems: 'center', marginTop: 15 },
  confidenceBadge: { flexDirection: 'row', alignItems: 'center', gap: 5, paddingHorizontal: 8, paddingVertical: 5, borderRadius: 7 },
  confidenceText: { fontSize: 10, fontFamily: 'Inter_600SemiBold' },
  tabRow: { gap: 20, borderBottomWidth: 1, marginTop: 22, marginBottom: 20 },
  tab: { paddingBottom: 10, borderBottomWidth: 2, borderBottomColor: 'transparent' },
  tabText: { fontSize: 11, fontFamily: 'Inter_600SemiBold' },
  summary: { marginBottom: 20 },
  sectionHead: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 11 },
  sectionTitle: { fontSize: 14, fontFamily: 'Inter_700Bold' },
  aiTag: { flexDirection: 'row', alignItems: 'center', gap: 5, paddingHorizontal: 7, paddingVertical: 5, borderRadius: 6 },
  aiTagText: { fontSize: 9, fontFamily: 'Inter_600SemiBold' },
  summaryText: { fontSize: 12, lineHeight: 19, fontFamily: 'Inter_400Regular' },
  label: { fontSize: 14, fontFamily: 'Inter_700Bold', marginBottom: 10 },
  fieldGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 9, marginBottom: 14 },
  field: { width: '48%', padding: 12 },
  fieldLabel: { fontSize: 10, fontFamily: 'Inter_400Regular' },
  fieldValue: { fontSize: 13, fontFamily: 'Inter_600SemiBold', marginTop: 6 },
  reviewBanner: { flexDirection: 'row', gap: 10, alignItems: 'flex-start', marginBottom: 16 },
  reviewCopy: { flex: 1 },
  reviewTitle: { fontSize: 12, fontFamily: 'Inter_600SemiBold' },
  reviewDetail: { fontSize: 11, lineHeight: 17, fontFamily: 'Inter_400Regular', marginTop: 4 },
  extraction: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: 9 },
  extractionCopy: { flex: 1 },
  extractionConfidence: { fontSize: 11, fontFamily: 'Inter_700Bold' },
  insight: { flexDirection: 'row', gap: 10, marginBottom: 10 },
  insightIcon: { width: 34, height: 34, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
});
