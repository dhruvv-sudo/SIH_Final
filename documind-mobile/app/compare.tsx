import { Feather } from '@expo/vector-icons';
import { useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import React, { useMemo, useState } from 'react';
import { ActivityIndicator, Modal, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { AppHeader, EmptyState, PrimaryButton, Surface } from '@/components/ui';
import { useColors } from '@/hooks/useColors';
import { adaptDocument } from '@/services/adapters';
import { compareApi, documentsApi } from '@/services/api';
import type { DocumentRecord } from '@/types';

export default function CompareScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const [docA, setDocA] = useState<DocumentRecord | null>(null);
  const [docB, setDocB] = useState<DocumentRecord | null>(null);
  const [pickerFor, setPickerFor] = useState<'A' | 'B' | null>(null);
  const [comparing, setComparing] = useState(false);
  const [result, setResult] = useState<{ summary: string } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const documentsQuery = useQuery({
    queryKey: ['documents'],
    queryFn: documentsApi.list,
    select: (docs) => docs.map(adaptDocument),
  });
  const documents = documentsQuery.data ?? [];

  const runCompare = async () => {
    if (!docA || !docB) return;
    setComparing(true);
    setError(null);
    setResult(null);
    try {
      const response = await compareApi.compare(docA.id, docB.id);
      setResult({ summary: response.summary });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Comparison failed.');
    } finally {
      setComparing(false);
    }
  };

  const pickerOptions = useMemo(() => documents, [documents]);

  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={{ paddingTop: insets.top + 18, paddingBottom: insets.bottom + 30 }} showsVerticalScrollIndicator={false}>
        <View style={styles.content}>
          <View style={styles.topBar}><Pressable accessibilityRole="button" accessibilityLabel="Go back" onPress={() => router.back()} style={styles.topBarButton}><Feather name="arrow-left" size={20} color={colors.ink} /></Pressable><Text style={[styles.topBarTitle, { color: colors.ink }]}>Compare documents</Text><View style={styles.topBarSpacer} /></View>
          <AppHeader title="Compare documents" subtitle="Review changes and potential conflicts across sources." />
          <Text style={[styles.label, { color: colors.ink }]}>Document pair</Text>
          <Pressable onPress={() => setPickerFor('A')}>
            <Surface style={styles.selector}><View style={[styles.selectorIcon, { backgroundColor: colors.infoSoft }]}><Feather name="file-text" size={17} color={colors.info} /></View><View style={styles.selectorCopy}><Text style={[styles.selectorLabel, { color: colors.slate }]}>Document A</Text><Text style={[styles.selectorValue, { color: colors.ink }]}>{docA?.name ?? 'Choose a document'}</Text></View><Feather name="chevron-down" size={17} color={colors.slate} /></Surface>
          </Pressable>
          <Pressable onPress={() => setPickerFor('B')}>
            <Surface style={styles.selector}><View style={[styles.selectorIcon, { backgroundColor: colors.infoSoft }]}><Feather name="file-text" size={17} color={colors.info} /></View><View style={styles.selectorCopy}><Text style={[styles.selectorLabel, { color: colors.slate }]}>Document B</Text><Text style={[styles.selectorValue, { color: colors.ink }]}>{docB?.name ?? 'Choose a document'}</Text></View><Feather name="chevron-down" size={17} color={colors.slate} /></Surface>
          </Pressable>
          <PrimaryButton
            label={comparing ? 'Comparing...' : result ? 'Compare again' : 'Compare documents'}
            icon={result ? 'check' : 'git-merge'}
            loading={comparing}
            onPress={runCompare}
          />
          {error ? (
            <View style={[styles.emptyHint, { backgroundColor: colors.warningSoft, marginTop: 12 }]}>
              <Feather name="alert-triangle" size={17} color={colors.warning} />
              <Text style={[styles.emptyHintText, { color: colors.secondaryForeground }]}>{error}</Text>
            </View>
          ) : null}
          {result ? (
            <View style={styles.results}>
              <Text style={[styles.label, { color: colors.ink }]}>Comparison summary</Text>
              <Surface style={styles.summaryCard}>
                <View style={[styles.resultIcon, { backgroundColor: colors.infoSoft }]}><Feather name="git-merge" size={18} color={colors.info} /></View>
                <View style={styles.resultCopy}><Text style={[styles.resultDetail, { color: colors.slate }]}>{result.summary}</Text></View>
              </Surface>
            </View>
          ) : (
            <View style={[styles.emptyHint, { backgroundColor: colors.infoSoft }]}><Feather name="git-merge" size={17} color={colors.info} /><Text style={[styles.emptyHintText, { color: colors.secondaryForeground }]}>Select two documents to surface a real AI-generated comparison summary.</Text></View>
          )}
        </View>
      </ScrollView>

      <Modal visible={pickerFor !== null} animationType="slide" transparent onRequestClose={() => setPickerFor(null)}>
        <Pressable style={styles.modalBackdrop} onPress={() => setPickerFor(null)}>
          <Pressable style={[styles.modalSheet, { backgroundColor: colors.background, paddingBottom: insets.bottom + 16 }]}>
            <Text style={[styles.modalTitle, { color: colors.ink }]}>Choose document {pickerFor}</Text>
            {documentsQuery.isLoading ? (
              <ActivityIndicator color={colors.info} style={{ marginVertical: 20 }} />
            ) : pickerOptions.length ? (
              <ScrollView style={{ maxHeight: 380 }}>
                {pickerOptions.map((doc) => (
                  <Pressable
                    key={doc.id}
                    onPress={() => {
                      if (pickerFor === 'A') setDocA(doc);
                      else setDocB(doc);
                      setPickerFor(null);
                    }}
                    style={({ pressed }) => [styles.modalRow, { borderColor: colors.border }, pressed && { opacity: 0.7 }]}
                  >
                    <Text style={[styles.modalRowText, { color: colors.ink }]} numberOfLines={1}>{doc.name}</Text>
                    <Text style={[styles.modalRowMeta, { color: colors.slate }]}>{doc.status}</Text>
                  </Pressable>
                ))}
              </ScrollView>
            ) : (
              <EmptyState title="No documents yet" detail="Upload or scan a document first." />
            )}
          </Pressable>
        </Pressable>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { paddingHorizontal: 18 },
  topBar: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20 },
  topBarButton: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  topBarTitle: { fontSize: 14, fontFamily: 'Inter_600SemiBold' },
  topBarSpacer: { width: 44 },
  label: { fontSize: 14, fontFamily: 'Inter_700Bold', marginBottom: 10 },
  selector: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 9 },
  selectorIcon: { width: 34, height: 34, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  selectorCopy: { flex: 1 },
  selectorLabel: { fontSize: 10, fontFamily: 'Inter_400Regular' },
  selectorValue: { fontSize: 12, fontFamily: 'Inter_600SemiBold', marginTop: 4 },
  results: { marginTop: 24 },
  summaryCard: { flexDirection: 'row', gap: 11, marginBottom: 10 },
  resultIcon: { width: 36, height: 36, borderRadius: 11, alignItems: 'center', justifyContent: 'center' },
  resultCopy: { flex: 1 },
  resultTitle: { fontSize: 13, fontFamily: 'Inter_600SemiBold' },
  resultDetail: { fontSize: 12, lineHeight: 18, fontFamily: 'Inter_400Regular' },
  emptyHint: { flexDirection: 'row', alignItems: 'flex-start', gap: 9, borderRadius: 10, padding: 12, marginTop: 18 },
  emptyHintText: { flex: 1, fontSize: 11, lineHeight: 16, fontFamily: 'Inter_400Regular' },
  modalBackdrop: { flex: 1, backgroundColor: 'rgba(11, 41, 69, 0.45)', justifyContent: 'flex-end' },
  modalSheet: { borderTopLeftRadius: 20, borderTopRightRadius: 20, padding: 20, maxHeight: '70%' },
  modalTitle: { fontSize: 16, fontFamily: 'Inter_700Bold', marginBottom: 14 },
  modalRow: { paddingVertical: 14, borderBottomWidth: 1, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  modalRowText: { flex: 1, fontSize: 13, fontFamily: 'Inter_600SemiBold', marginRight: 10 },
  modalRowMeta: { fontSize: 11, fontFamily: 'Inter_400Regular' },
});
