import React, { useState } from 'react';
import { StyleSheet, View, Text, FlatList, TouchableOpacity, ActivityIndicator, ImageBackground, Dimensions } from 'react-native';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import * as DocumentPicker from 'expo-document-picker';
import { useRouter } from 'expo-router';
import { fetchDocuments, uploadDocument } from '../api/documents';
import { BlurView } from 'expo-blur';
import { StatusBar } from 'expo-status-bar';

const { width } = Dimensions.get('window');

export default function DocumentsScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const { data: documents, isLoading, error } = useQuery({
    queryKey: ['documents'],
    queryFn: fetchDocuments,
  });

  const uploadMutation = useMutation({
    mutationFn: (file: { uri: string; name: string }) => uploadDocument(file.uri, file.name),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });

  const handleUpload = async () => {
    try {
      setUploadError(null);
      const result = await DocumentPicker.getDocumentAsync({ type: 'application/pdf', copyToCacheDirectory: true });
      if (result.canceled) return;
      const file = result.assets[0];
      setIsUploading(true);
      await uploadMutation.mutateAsync({ uri: file.uri, name: file.name });
    } catch (err: any) {
      setUploadError(err.message || 'Upload failed');
    } finally {
      setIsUploading(false);
    }
  };

  const renderItem = ({ item }: { item: any }) => (
    <View style={styles.documentCard}>
      <View style={styles.docIconWrapper}>
        <Text style={styles.docIcon}>??</Text>
      </View>
      <View style={styles.docInfo}>
        <Text style={styles.docTitle} numberOfLines={1}>{item.filename}</Text>
        <Text style={styles.docStatus}>{item.status === 'COMPLETED' ? 'Ready for AI' : 'Processing...'}</Text>
      </View>
      <TouchableOpacity style={styles.docActionBtn} onPress={() => router.push('/chat')}>
        <Text style={styles.docActionText}>Chat</Text>
      </TouchableOpacity>
    </View>
  );

  return (
    <View style={styles.container}>
      <StatusBar style="light" />
      {/* Premium Gradient Background */}
      <View style={styles.bgBlob1} />
      <View style={styles.bgBlob2} />
      
      <View style={styles.header}>
        <Text style={styles.title}>Vault</Text>
        <Text style={styles.subtitle}>Your Intelligent Documents</Text>
      </View>

      <View style={styles.actionsGrid}>
        <TouchableOpacity style={styles.primaryAction} onPress={() => router.push('/scanner')}>
          <BlurView intensity={80} tint="light" style={styles.blurCard}>
            <Text style={styles.actionIcon}>??</Text>
            <Text style={styles.actionTitle}>Scan Paper</Text>
          </BlurView>
        </TouchableOpacity>
        
        <TouchableOpacity style={styles.primaryAction} onPress={handleUpload} disabled={isUploading}>
          <BlurView intensity={80} tint="light" style={styles.blurCard}>
            {isUploading ? <ActivityIndicator color='#007AFF' /> : <Text style={styles.actionIcon}>??</Text>}
            <Text style={styles.actionTitle}>Upload File</Text>
          </BlurView>
        </TouchableOpacity>
      </View>

      <View style={styles.secondaryActionsRow}>
        <TouchableOpacity style={styles.secondaryActionBtn} onPress={() => router.push('/compare')}>
          <Text style={styles.secondaryActionText}>?? Compare</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.secondaryActionBtn} onPress={() => router.push('/graph')}>
          <Text style={styles.secondaryActionText}>??? Graph</Text>
        </TouchableOpacity>
      </View>

      <View style={styles.listContainer}>
        <Text style={styles.listHeader}>Recent Documents</Text>
        {uploadError && <Text style={styles.errorText}>{uploadError}</Text>}
        {isLoading ? (
          <ActivityIndicator size='large' color="#007AFF" style={{ marginTop: 50 }} />
        ) : error ? (
          <Text style={styles.errorText}>Failed to load documents.</Text>
        ) : (
          <FlatList
            data={documents}
            keyExtractor={(item) => item.id}
            renderItem={renderItem}
            contentContainerStyle={styles.list}
            showsVerticalScrollIndicator={false}
            ListEmptyComponent={<Text style={styles.emptyText}>Your vault is empty.</Text>}
          />
        )}
      </View>

      <TouchableOpacity style={styles.fab} onPress={() => router.push('/chat')}>
        <BlurView intensity={90} tint="dark" style={styles.fabBlur}>
          <Text style={styles.fabText}>? Ask AI</Text>
        </BlurView>
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F2F4F8' },
  bgBlob1: { position: 'absolute', top: -100, right: -100, width: 300, height: 300, borderRadius: 150, backgroundColor: '#E0E8FF', opacity: 0.8 },
  bgBlob2: { position: 'absolute', top: 200, left: -100, width: 250, height: 250, borderRadius: 125, backgroundColor: '#F5E6FE', opacity: 0.6 },
  header: { paddingTop: 60, paddingHorizontal: 24, paddingBottom: 20 },
  title: { fontSize: 36, fontWeight: '800', color: '#111827', letterSpacing: -1 },
  subtitle: { fontSize: 16, color: '#6B7280', marginTop: 4, fontWeight: '500' },
  actionsGrid: { flexDirection: 'row', paddingHorizontal: 20, justifyContent: 'space-between', marginBottom: 20 },
  primaryAction: { width: (width - 60) / 2, height: 120, borderRadius: 24, overflow: 'hidden' },
  blurCard: { flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: 'rgba(255,255,255,0.4)', borderWidth: 1, borderColor: 'rgba(255,255,255,0.8)' },
  actionIcon: { fontSize: 32, marginBottom: 8 },
  actionTitle: { fontSize: 16, fontWeight: '600', color: '#374151' },
  secondaryActionsRow: { flexDirection: 'row', paddingHorizontal: 24, justifyContent: 'space-between', marginBottom: 24 },
  secondaryActionBtn: { flex: 1, backgroundColor: '#fff', marginHorizontal: 6, paddingVertical: 14, borderRadius: 16, alignItems: 'center', shadowColor: '#000', shadowOpacity: 0.04, shadowRadius: 8, elevation: 2 },
  secondaryActionText: { fontSize: 15, fontWeight: '600', color: '#4B5563' },
  listContainer: { flex: 1, backgroundColor: '#fff', borderTopLeftRadius: 32, borderTopRightRadius: 32, paddingHorizontal: 24, paddingTop: 24, shadowColor: '#000', shadowOpacity: 0.05, shadowRadius: 20, elevation: 10 },
  listHeader: { fontSize: 20, fontWeight: '700', color: '#111827', marginBottom: 16 },
  list: { paddingBottom: 100 },
  documentCard: { flexDirection: 'row', alignItems: 'center', backgroundColor: '#F9FAFB', padding: 16, borderRadius: 20, marginBottom: 12, borderWidth: 1, borderColor: '#F3F4F6' },
  docIconWrapper: { width: 48, height: 48, borderRadius: 16, backgroundColor: '#E0E8FF', justifyContent: 'center', alignItems: 'center', marginRight: 16 },
  docIcon: { fontSize: 24 },
  docInfo: { flex: 1 },
  docTitle: { fontSize: 16, fontWeight: '700', color: '#111827', marginBottom: 4 },
  docStatus: { fontSize: 13, color: '#059669', fontWeight: '500' },
  docActionBtn: { backgroundColor: '#fff', paddingHorizontal: 16, paddingVertical: 8, borderRadius: 12, shadowColor: '#000', shadowOpacity: 0.03, shadowRadius: 4, elevation: 1 },
  docActionText: { color: '#007AFF', fontWeight: '600', fontSize: 14 },
  errorText: { color: '#DC2626', textAlign: 'center', margin: 16 },
  emptyText: { textAlign: 'center', marginTop: 40, color: '#9CA3AF', fontSize: 16 },
  fab: { position: 'absolute', bottom: 30, alignSelf: 'center', overflow: 'hidden', borderRadius: 30, shadowColor: '#000', shadowOpacity: 0.2, shadowOffset: { width: 0, height: 8 }, shadowRadius: 16, elevation: 10 },
  fabBlur: { paddingVertical: 16, paddingHorizontal: 32, backgroundColor: 'rgba(0, 0, 0, 0.7)' },
  fabText: { color: '#fff', fontWeight: 'bold', fontSize: 18, letterSpacing: 0.5 }
});
