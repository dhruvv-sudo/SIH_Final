import React, { useState } from 'react';
import { StyleSheet, View, Text, TouchableOpacity, FlatList, ActivityIndicator } from 'react-native';
import { useQuery } from '@tanstack/react-query';
import { fetchDocuments, DocumentResponse } from '../api/documents';
import { getDocumentGraph } from '../api/compare';

export default function GraphScreen() {
  const [selectedDoc, setSelectedDoc] = useState<string | null>(null);

  const { data: documents, isLoading: docsLoading } = useQuery({
    queryKey: ['documents'],
    queryFn: fetchDocuments,
  });

  const { data: graphData, isLoading: graphLoading } = useQuery({
    queryKey: ['graph', selectedDoc],
    queryFn: () => getDocumentGraph(selectedDoc!),
    enabled: !!selectedDoc,
  });

  const renderDocItem = ({ item }: { item: DocumentResponse }) => (
    <TouchableOpacity 
      style={[styles.docCard, selectedDoc === item.id && styles.docCardSelected]}
      onPress={() => setSelectedDoc(item.id)}
    >
      <Text style={[styles.docTitle, selectedDoc === item.id && styles.docTitleSelected]}>
        {item.filename}
      </Text>
    </TouchableOpacity>
  );

  const renderGraphItem = ({ item }: { item: any }) => (
    <View style={styles.graphRow}>
      <View style={styles.entityNode}><Text style={styles.entityText}>{item.source}</Text></View>
      <Text style={styles.relationText}>-- {item.relation} --?</Text>
      <View style={styles.entityNode}><Text style={styles.entityText}>{item.target}</Text></View>
    </View>
  );

  return (
    <View style={styles.container}>
      <Text style={styles.instruction}>Select a document to view its Knowledge Graph</Text>
      
      {docsLoading ? (
        <ActivityIndicator size="large" />
      ) : (
        <View style={styles.listWrapper}>
          <FlatList
            data={documents}
            keyExtractor={item => item.id}
            renderItem={renderDocItem}
            horizontal
            showsHorizontalScrollIndicator={false}
          />
        </View>
      )}

      <View style={styles.graphContainer}>
        {graphLoading && <ActivityIndicator size="large" style={{ marginTop: 40 }} />}
        
        {graphData && graphData.relationships && (
          <FlatList
            data={graphData.relationships}
            keyExtractor={(item, idx) => idx.toString()}
            renderItem={renderGraphItem}
            contentContainerStyle={styles.graphList}
            ListHeaderComponent={<Text style={styles.graphHeader}>Extracted Facts ({graphData.relationships.length})</Text>}
            ListEmptyComponent={<Text style={styles.emptyText}>No graph relationships extracted yet.</Text>}
          />
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f5f5f5', padding: 16 },
  instruction: { fontSize: 16, fontWeight: 'bold', marginBottom: 12 },
  listWrapper: { height: 60, marginBottom: 16 },
  docCard: { backgroundColor: '#fff', paddingHorizontal: 16, paddingVertical: 12, borderRadius: 20, marginRight: 8, borderWidth: 1, borderColor: '#ddd', justifyContent: 'center' },
  docCardSelected: { borderColor: '#007AFF', backgroundColor: '#e6f2ff' },
  docTitle: { fontSize: 14, color: '#333' },
  docTitleSelected: { color: '#007AFF', fontWeight: 'bold' },
  
  graphContainer: { flex: 1, backgroundColor: '#fff', borderRadius: 8, padding: 12 },
  graphHeader: { fontSize: 18, fontWeight: 'bold', marginBottom: 16 },
  graphList: { paddingBottom: 20 },
  graphRow: { flexDirection: 'row', alignItems: 'center', marginBottom: 12, flexWrap: 'wrap' },
  entityNode: { backgroundColor: '#e9ecef', paddingHorizontal: 10, paddingVertical: 6, borderRadius: 8 },
  entityText: { fontSize: 14, fontWeight: '600', color: '#495057' },
  relationText: { fontSize: 12, color: '#007AFF', fontWeight: 'bold', marginHorizontal: 6 },
  emptyText: { textAlign: 'center', color: '#888', marginTop: 40 },
});
