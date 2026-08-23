import { Feather } from '@expo/vector-icons';
import { useQuery } from '@tanstack/react-query';
import React, { useMemo, useState } from 'react';
import { ActivityIndicator, Pressable, RefreshControl, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { DocumentCard } from '@/components/DocumentCard';
import { AppHeader, EmptyState } from '@/components/ui';
import { useColors } from '@/hooks/useColors';
import { adaptDocument } from '@/services/adapters';
import { documentsApi } from '@/services/api';

export default function DocumentsScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState('All');
  const filters = ['All', 'Needs Review', 'Processed', 'Processing', 'Failed'];

  const documentsQuery = useQuery({
    queryKey: ['documents'],
    queryFn: documentsApi.list,
    select: (docs) => docs.map(adaptDocument),
  });

  const documents = documentsQuery.data ?? [];

  const filtered = useMemo(() => documents.filter((document) => {
    const matchesQuery = document.name.toLowerCase().includes(query.toLowerCase());
    const matchesFilter = filter === 'All' || document.status === filter;
    return matchesQuery && matchesFilter;
  }), [documents, filter, query]);

  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView
        contentContainerStyle={{ paddingTop: insets.top + 18, paddingBottom: insets.bottom + 100 }}
        showsVerticalScrollIndicator={false}
        refreshControl={<RefreshControl refreshing={documentsQuery.isRefetching} onRefresh={() => documentsQuery.refetch()} tintColor={colors.info} />}
      >
        <View style={styles.content}>
          <AppHeader title="Documents" subtitle={`${documents.length} record${documents.length === 1 ? '' : 's'} in this workspace`} />
          <View style={[styles.search, { backgroundColor: colors.white, borderColor: colors.border }]}>
            <Feather name="search" size={17} color={colors.slate} />
            <TextInput accessibilityLabel="Search documents" onChangeText={setQuery} placeholder="Search documents" placeholderTextColor={colors.slate} style={[styles.searchInput, { color: colors.ink }]} value={query} />
          </View>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.filters}>
            {filters.map((item) => <Pressable key={item} accessibilityRole="button" accessibilityLabel={`Filter documents by ${item}`} onPress={() => setFilter(item)} style={({ pressed }) => [styles.filter, { backgroundColor: filter === item ? colors.primary : colors.white, borderColor: filter === item ? colors.primary : colors.border }, pressed && { opacity: 0.78 }]}><Text style={[styles.filterText, { color: filter === item ? colors.white : colors.slate }]}>{item}</Text></Pressable>)}
          </ScrollView>
          <View style={styles.listHeader}><Text style={[styles.count, { color: colors.slate }]}>{filtered.length} matching documents</Text><Pressable accessibilityRole="button" accessibilityLabel="Clear document filters" onPress={() => { setFilter('All'); setQuery(''); }} style={styles.clearButton}><Text style={[styles.clear, { color: colors.info }]}>Clear filters</Text></Pressable></View>
          {documentsQuery.isLoading ? (
            <ActivityIndicator style={{ marginVertical: 24 }} color={colors.info} />
          ) : documentsQuery.isError ? (
            <EmptyState title="Can't reach the backend" detail="Check that the DocuMind AI server is running and reachable." icon="wifi-off" />
          ) : filtered.length ? (
            filtered.map((document) => <DocumentCard key={document.id} document={document} />)
          ) : (
            <EmptyState title="No documents found" detail="Try another search or clear the active filter." />
          )}
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { paddingHorizontal: 18 },
  search: { height: 48, borderRadius: 11, borderWidth: 1, flexDirection: 'row', alignItems: 'center', paddingHorizontal: 13, gap: 9 },
  searchInput: { flex: 1, fontSize: 13, fontFamily: 'Inter_400Regular' },
  filters: { gap: 8, paddingVertical: 15 },
  filter: { minHeight: 44, borderRadius: 8, borderWidth: 1, paddingHorizontal: 12, alignItems: 'center', justifyContent: 'center' },
  filterText: { fontSize: 11, fontFamily: 'Inter_600SemiBold' },
  listHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 11 },
  count: { fontSize: 11, fontFamily: 'Inter_500Medium' },
  clear: { fontSize: 11, fontFamily: 'Inter_600SemiBold' },
  clearButton: { minHeight: 44, justifyContent: 'center' },
});
