import React, { useState } from 'react';
import { StyleSheet, View, Text, TouchableOpacity, FlatList, ActivityIndicator, ScrollView } from 'react-native';
import { useQuery, useMutation } from '@tanstack/react-query';
import { fetchDocuments, DocumentResponse } from '../api/documents';
import { compareDocuments, ComparisonResponse } from '../api/compare';

export default function CompareScreen() {
  const [selectedDocs, setSelectedDocs] = useState<string[]>([]);

  const { data: documents, isLoading: docsLoading } = useQuery({
    queryKey: ['documents'],
    queryFn: fetchDocuments,
  });

  const compareMutation = useMutation({
    mutationFn: (ids: string[]) => compareDocuments(ids[0], ids[1]),
  });

  const toggleSelection = (id: string) => {
    if (selectedDocs.includes(id)) {
      setSelectedDocs(prev => prev.filter(d => d !== id));
    } else {
      if (selectedDocs.length < 2) {
        setSelectedDocs(prev => [...prev, id]);
      }
    }
  };

  const handleCompare = () => {
    if (selectedDocs.length === 2) {
      compareMutation.mutate(selectedDocs);
    }
  };

  const renderItem = ({ item }: { item: DocumentResponse }) => {
    const isSelected = selectedDocs.includes(item.id);
    return (
      <TouchableOpacity 
        style={[styles.docCard, isSelected && styles.docCardSelected]}
        onPress={() => toggleSelection(item.id)}
      >
        <Text style={[styles.docTitle, isSelected && styles.docTitleSelected]}>
          {item.filename}
        </Text>
      </TouchableOpacity>
    );
  };

  return (
    <View style={styles.container}>
      <Text style={styles.instruction}>Select exactly 2 documents to compare</Text>
      
      {docsLoading ? (
        <ActivityIndicator size="large" />
      ) : (
        <View style={styles.listWrapper}>
          <FlatList
            data={documents}
            keyExtractor={item => item.id}
            renderItem={renderItem}
            contentContainerStyle={styles.list}
          />
        </View>
      )}

      <TouchableOpacity 
        style={[styles.compareBtn, selectedDocs.length !== 2 && styles.compareBtnDisabled]}
        onPress={handleCompare}
        disabled={selectedDocs.length !== 2 || compareMutation.isPending}
      >
        {compareMutation.isPending ? (
          <ActivityIndicator color='#fff' />
        ) : (
          <Text style={styles.compareBtnText}>Compare Documents</Text>
        )}
      </TouchableOpacity>

      {compareMutation.data && (
        <ScrollView style={styles.resultContainer}>
          <Text style={styles.resultTitle}>Comparison Summary</Text>
          <Text style={styles.summaryText}>{compareMutation.data.summary}</Text>
          
          <Text style={styles.resultTitle}>Added</Text>
          {compareMutation.data.changes.added.map((c, i) => (
            <Text key={'a'+i} style={styles.addedText}>+ {c}</Text>
          ))}
          
          <Text style={styles.resultTitle}>Removed</Text>
          {compareMutation.data.changes.removed.map((c, i) => (
            <Text key={'r'+i} style={styles.removedText}>- {c}</Text>
          ))}
          
          <Text style={styles.resultTitle}>Modified</Text>
          {compareMutation.data.changes.modified.map((c, i) => (
            <Text key={'m'+i} style={styles.modifiedText}>~ {c}</Text>
          ))}
        </ScrollView>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f5f5f5', padding: 16 },
  instruction: { fontSize: 16, fontWeight: 'bold', marginBottom: 16, textAlign: 'center' },
  listWrapper: { maxHeight: 250 },
  list: { paddingBottom: 16 },
  docCard: { backgroundColor: '#fff', padding: 16, borderRadius: 8, marginBottom: 8, borderWidth: 1, borderColor: '#ddd' },
  docCardSelected: { borderColor: '#007AFF', backgroundColor: '#e6f2ff' },
  docTitle: { fontSize: 16, color: '#333' },
  docTitleSelected: { color: '#007AFF', fontWeight: 'bold' },
  compareBtn: { backgroundColor: '#007AFF', padding: 16, borderRadius: 8, alignItems: 'center', marginTop: 16 },
  compareBtnDisabled: { backgroundColor: '#ccc' },
  compareBtnText: { color: '#fff', fontSize: 16, fontWeight: 'bold' },
  resultContainer: { marginTop: 24, padding: 16, backgroundColor: '#fff', borderRadius: 8 },
  resultTitle: { fontSize: 18, fontWeight: 'bold', marginTop: 12, marginBottom: 8 },
  summaryText: { fontSize: 16, lineHeight: 24, color: '#444' },
  addedText: { color: '#28a745', fontSize: 14, marginBottom: 4 },
  removedText: { color: '#dc3545', fontSize: 14, marginBottom: 4 },
  modifiedText: { color: '#fd7e14', fontSize: 14, marginBottom: 4 },
});
