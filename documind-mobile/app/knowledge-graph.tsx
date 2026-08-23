import { Feather } from '@expo/vector-icons';
import { useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import React from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { AppHeader, EmptyState, Surface } from '@/components/ui';
import { adaptCrossDocumentEntity } from '@/services/adapters';
import { insightsApi } from '@/services/api';
import { useColors } from '@/hooks/useColors';
import type { EntityType } from '@/types';

const ENTITY_ICON: Record<EntityType, keyof typeof Feather.glyphMap> = {
  PERSON: 'user',
  ORGANIZATION: 'briefcase',
  LOCATION: 'map-pin',
  PRODUCT: 'box',
  CONCEPT: 'hash',
};

export default function KnowledgeGraphScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();

  const insightsQuery = useQuery({ queryKey: ['insights'], queryFn: insightsApi.list });
  const entities = (insightsQuery.data?.cross_document ?? []).map(adaptCrossDocumentEntity);

  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={{ paddingTop: insets.top + 18, paddingBottom: insets.bottom + 30 }} showsVerticalScrollIndicator={false}>
        <View style={styles.content}>
          <View style={styles.topBar}><Pressable accessibilityRole="button" accessibilityLabel="Go back" onPress={() => router.back()} style={styles.back}><Feather name="arrow-left" size={20} color={colors.ink} /></Pressable><Text style={[styles.topBarTitle, { color: colors.ink }]}>Knowledge graph</Text><View style={styles.spacer} /></View>
          <AppHeader title="Knowledge graph" subtitle="Trace entities and values across your documents." />
          <Surface style={styles.explainer}><View style={[styles.explainerIcon, { backgroundColor: colors.navy }]}><Feather name="share-2" size={18} color={colors.white} /></View><View style={styles.explainerCopy}><Text style={[styles.explainerTitle, { color: colors.ink }]}>Relationships in context</Text><Text style={[styles.explainerDetail, { color: colors.slate }]}>Each entity below was extracted from at least two of your documents.</Text></View></Surface>
          <Text style={[styles.sectionLabel, { color: colors.ink }]}>Connected entities</Text>
          {insightsQuery.isLoading ? (
            <ActivityIndicator style={{ marginVertical: 20 }} color={colors.info} />
          ) : entities.length ? (
            entities.map((entity) => (
              <Surface key={entity.id} style={styles.entity}>
                <View style={[styles.entityIcon, { backgroundColor: colors.infoSoft }]}><Feather name={ENTITY_ICON[entity.kind]} size={17} color={colors.info} /></View>
                <View style={styles.entityCopy}>
                  <View style={styles.entityTitleRow}><Text style={[styles.entityName, { color: colors.ink }]}>{entity.name}</Text><Text style={[styles.entityKind, { color: colors.slate }]}>{entity.kind}</Text></View>
                  <Text style={[styles.entityDetail, { color: colors.slate }]}>{entity.detail}</Text>
                  <View style={styles.related}><Feather name="link" size={12} color={colors.info} /><Text style={[styles.relatedText, { color: colors.info }]}>{entity.related.join(' \u00b7 ')}</Text></View>
                </View>
              </Surface>
            ))
          ) : (
            <EmptyState title="No shared entities yet" detail="Upload more documents that reference the same people, organizations, or places." icon="share-2" />
          )}
          <View style={[styles.note, { backgroundColor: colors.infoSoft }]}><Feather name="info" size={15} color={colors.info} /><Text style={[styles.noteText, { color: colors.secondaryForeground }]}>Graph relationships are explainable references, not inferred decisions. Confirm the source evidence before reporting.</Text></View>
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
  explainer: { flexDirection: 'row', gap: 11, marginBottom: 24 },
  explainerIcon: { width: 36, height: 36, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  explainerCopy: { flex: 1 },
  explainerTitle: { fontSize: 13, fontFamily: 'Inter_700Bold' },
  explainerDetail: { fontSize: 11, lineHeight: 17, fontFamily: 'Inter_400Regular', marginTop: 4 },
  sectionLabel: { fontSize: 15, fontFamily: 'Inter_700Bold', marginBottom: 10 },
  entity: { flexDirection: 'row', gap: 11, marginBottom: 9 },
  entityIcon: { width: 38, height: 38, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  entityCopy: { flex: 1 },
  entityTitleRow: { flexDirection: 'row', gap: 8, alignItems: 'center' },
  entityName: { flex: 1, fontSize: 13, fontFamily: 'Inter_600SemiBold' },
  entityKind: { fontSize: 10, fontFamily: 'Inter_500Medium' },
  entityDetail: { fontSize: 11, lineHeight: 16, fontFamily: 'Inter_400Regular', marginTop: 4 },
  related: { flexDirection: 'row', gap: 5, alignItems: 'flex-start', marginTop: 8 },
  relatedText: { flex: 1, fontSize: 10, lineHeight: 15, fontFamily: 'Inter_600SemiBold' },
  note: { flexDirection: 'row', gap: 8, padding: 12, borderRadius: 10, marginTop: 10 },
  noteText: { flex: 1, fontSize: 11, lineHeight: 16, fontFamily: 'Inter_400Regular' },
});
