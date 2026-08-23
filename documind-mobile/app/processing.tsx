import { Feather } from '@expo/vector-icons';
import { useQuery } from '@tanstack/react-query';
import { router, useLocalSearchParams } from 'expo-router';
import React from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { AppHeader, PrimaryButton, Surface } from '@/components/ui';
import { useColors } from '@/hooks/useColors';
import { documentsApi } from '@/services/api';

const STAGE_ORDER = ['QUEUED', 'EXTRACTING', 'OCR', 'CHUNKING', 'EMBEDDING', 'GRAPH_BUILDING', 'ANALYZING', 'COMPLETED'];

const STAGE_LABELS: Record<string, { label: string; detail: string }> = {
  QUEUED: { label: 'Queued', detail: 'Waiting for a worker to pick this up' },
  EXTRACTING: { label: 'Text extraction', detail: 'Reading pages and layout' },
  OCR: { label: 'OCR & layout analysis', detail: 'Reading scanned or image content' },
  CHUNKING: { label: 'Chunking', detail: 'Splitting the document for analysis' },
  EMBEDDING: { label: 'Embedding', detail: 'Generating semantic search vectors' },
  GRAPH_BUILDING: { label: 'Entity extraction', detail: 'Finding people, organizations, and facts' },
  ANALYZING: { label: 'Classification', detail: 'Scoring category, confidence, and risk' },
  COMPLETED: { label: 'Review package', detail: 'Preparing the workspace record' },
};

export default function ProcessingScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const { documentId } = useLocalSearchParams<{ documentId?: string }>();

  const statusQuery = useQuery({
    queryKey: ['document-status', documentId],
    queryFn: () => documentsApi.getStatus(documentId as string),
    enabled: Boolean(documentId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === 'COMPLETED' || status === 'FAILED' ? false : 1500;
    },
  });

  const status = statusQuery.data?.status;
  const stage = statusQuery.data?.job.stage ?? 'QUEUED';
  const progress = statusQuery.data?.job.progress ?? 0;
  const message = statusQuery.data?.job.message ?? 'Waiting for processing to start...';
  const complete = status === 'COMPLETED';
  const failed = status === 'FAILED';
  const activeIndex = STAGE_ORDER.indexOf(stage);

  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={{ paddingTop: insets.top + 18, paddingBottom: insets.bottom + 30 }} showsVerticalScrollIndicator={false}>
        <View style={styles.content}>
          <View style={styles.topBar}>
            <Pressable accessibilityRole="button" accessibilityLabel="Close" onPress={() => router.back()} style={styles.back}>
              <Feather name="arrow-left" size={20} color={colors.ink} />
            </Pressable>
            <Text style={[styles.topBarTitle, { color: colors.ink }]}>Processing</Text>
            <View style={styles.spacer} />
          </View>
          <AppHeader
            title={failed ? 'Processing failed' : complete ? 'Ready for review' : 'Analyzing source'}
            subtitle={failed ? (statusQuery.data?.error || statusQuery.data?.job.error_message || 'Something went wrong.') : complete ? 'The review package is ready to open.' : 'Building a traceable document record.'}
          />
          <Surface style={styles.progressCard}>
            <View style={[styles.progressIcon, { backgroundColor: failed ? colors.warningSoft : complete ? colors.successSoft : colors.infoSoft }]}>
              <Feather name={failed ? 'alert-triangle' : complete ? 'check-circle' : 'file-text'} size={22} color={failed ? colors.warning : complete ? colors.success : colors.info} />
            </View>
            <View style={styles.progressCopy}>
              <Text style={[styles.progressTitle, { color: colors.ink }]}>{failed ? 'Processing failed' : complete ? 'Analysis complete' : 'Working through the document'}</Text>
              <Text style={[styles.progressDetail, { color: colors.slate }]}>{message}</Text>
            </View>
            <Text style={[styles.percent, { color: complete ? colors.success : failed ? colors.warning : colors.info }]}>{Math.round(progress * 100)}%</Text>
            <View style={[styles.track, { backgroundColor: colors.muted }]}><View style={[styles.fill, { width: `${Math.round(progress * 100)}%`, backgroundColor: failed ? colors.warning : complete ? colors.success : colors.info }]} /></View>
          </Surface>
          <Text style={[styles.sectionLabel, { color: colors.ink }]}>Analysis stages</Text>
          <Surface style={styles.stepsCard}>
            {STAGE_ORDER.filter((s) => s !== 'OCR' || activeIndex >= STAGE_ORDER.indexOf('OCR')).map((stageKey, index, arr) => {
              const stageIndex = STAGE_ORDER.indexOf(stageKey);
              const done = complete || stageIndex < activeIndex;
              const current = !complete && stageIndex === activeIndex;
              const info = STAGE_LABELS[stageKey];
              return (
                <View key={stageKey} style={[styles.step, index < arr.length - 1 && { borderBottomColor: colors.divider, borderBottomWidth: 1 }]}>
                  <View style={[styles.stepIcon, { backgroundColor: done ? colors.successSoft : current ? colors.infoSoft : colors.muted }]}>
                    <Feather name={done ? 'check' : current ? 'loader' : 'circle'} size={15} color={done ? colors.success : current ? colors.info : colors.slate} />
                  </View>
                  <View style={styles.stepCopy}><Text style={[styles.stepLabel, { color: colors.ink }]}>{info.label}</Text><Text style={[styles.stepDetail, { color: colors.slate }]}>{info.detail}</Text></View>
                  <Text style={[styles.stepStatus, { color: done ? colors.success : current ? colors.info : colors.slate }]}>{done ? 'Complete' : current ? 'In progress' : 'Queued'}</Text>
                </View>
              );
            })}
          </Surface>
          {complete ? (
            <PrimaryButton label="Open documents" icon="arrow-right" onPress={() => router.replace('/(tabs)/documents')} />
          ) : failed ? (
            <PrimaryButton label="Back to documents" icon="arrow-left" secondary onPress={() => router.replace('/(tabs)/documents')} />
          ) : (
            <Text style={[styles.note, { color: colors.slate }]}>Keep this screen open while processing continues in the background.</Text>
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
  progressCard: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: 11, marginBottom: 24 },
  progressIcon: { width: 44, height: 44, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  progressCopy: { flex: 1, minWidth: 170 },
  progressTitle: { fontSize: 13, fontFamily: 'Inter_700Bold' },
  progressDetail: { fontSize: 11, lineHeight: 16, fontFamily: 'Inter_400Regular', marginTop: 4 },
  percent: { fontSize: 14, fontFamily: 'Inter_700Bold' },
  track: { width: '100%', height: 6, borderRadius: 3, marginTop: 4, overflow: 'hidden' },
  fill: { height: 6, borderRadius: 3 },
  sectionLabel: { fontSize: 15, fontFamily: 'Inter_700Bold', marginBottom: 10 },
  stepsCard: { paddingVertical: 3, marginBottom: 18 },
  step: { flexDirection: 'row', alignItems: 'center', gap: 10, minHeight: 64, paddingVertical: 10 },
  stepIcon: { width: 32, height: 32, borderRadius: 9, alignItems: 'center', justifyContent: 'center' },
  stepCopy: { flex: 1 },
  stepLabel: { fontSize: 12, fontFamily: 'Inter_600SemiBold' },
  stepDetail: { fontSize: 10, fontFamily: 'Inter_400Regular', marginTop: 3 },
  stepStatus: { fontSize: 10, fontFamily: 'Inter_600SemiBold' },
  note: { fontSize: 11, lineHeight: 17, textAlign: 'center', fontFamily: 'Inter_400Regular', paddingHorizontal: 14 },
});
