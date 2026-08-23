import { Feather } from '@expo/vector-icons';
import * as DocumentPicker from 'expo-document-picker';
import { router } from 'expo-router';
import React, { useState } from 'react';
import { ActivityIndicator, Alert, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { AppHeader, PrimaryButton, Surface } from '@/components/ui';
import { useColors } from '@/hooks/useColors';
import { documentsApi } from '@/services/api';

const ACCEPTED_MIME_TYPES = [
  'application/pdf',
  'image/jpeg',
  'image/png',
  'text/plain',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  'application/vnd.ms-excel',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
];

export default function UploadScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const [uploading, setUploading] = useState(false);
  const [picked, setPicked] = useState<DocumentPicker.DocumentPickerAsset | null>(null);
  const [uploadedDocumentId, setUploadedDocumentId] = useState<string | null>(null);

  const chooseFile = async () => {
    const result = await DocumentPicker.getDocumentAsync({
      type: ACCEPTED_MIME_TYPES,
      copyToCacheDirectory: true,
      multiple: false,
    });
    if (result.canceled || !result.assets?.length) return;

    const asset = result.assets[0];
    setPicked(asset);
    setUploadedDocumentId(null);
    setUploading(true);
    try {
      const response = await documentsApi.upload(asset.uri, asset.name, asset.mimeType || 'application/octet-stream');
      setUploadedDocumentId(response.document_id);
    } catch (err) {
      Alert.alert('Upload failed', err instanceof Error ? err.message : 'Could not upload this file.');
      setPicked(null);
    } finally {
      setUploading(false);
    }
  };

  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={{ paddingTop: insets.top + 18, paddingBottom: insets.bottom + 30 }} showsVerticalScrollIndicator={false}>
        <View style={styles.content}>
          <View style={styles.topBar}><Pressable accessibilityRole="button" accessibilityLabel="Go back" onPress={() => router.back()} style={styles.back}><Feather name="arrow-left" size={20} color={colors.ink} /></Pressable><Text style={[styles.topBarTitle, { color: colors.ink }]}>Upload document</Text><View style={styles.spacer} /></View>
          <AppHeader title="Upload document" subtitle="Choose a supported file to add it to your workspace." />
          <Pressable accessibilityRole="button" accessibilityLabel="Choose a document file" onPress={chooseFile} disabled={uploading} style={({ pressed }) => [styles.dropZone, { backgroundColor: colors.white, borderColor: colors.accent }, pressed && { opacity: 0.78 }]}>
            <View style={[styles.uploadIcon, { backgroundColor: colors.infoSoft }]}><Feather name={uploadedDocumentId ? 'check-circle' : 'upload-cloud'} size={24} color={uploadedDocumentId ? colors.success : colors.info} /></View>
            <Text style={[styles.dropTitle, { color: colors.ink }]}>{uploadedDocumentId ? 'File ready for analysis' : picked ? picked.name : 'Choose a document file'}</Text>
            <Text style={[styles.dropDetail, { color: colors.slate }]}>{uploadedDocumentId ? `${picked?.name} \u00b7 queued for processing` : 'Tap to open the file picker.'}</Text>
            {uploading ? <ActivityIndicator size="small" color={colors.info} style={styles.loader} /> : null}
          </Pressable>
          <Text style={[styles.label, { color: colors.ink }]}>Supported formats</Text>
          <View style={styles.typeGrid}>
            {[
              { label: 'PDF', detail: 'Portable document', icon: 'file-text' as const },
              { label: 'DOCX', detail: 'Word document', icon: 'file' as const },
              { label: 'Image', detail: 'JPG or PNG', icon: 'image' as const },
              { label: 'TXT', detail: 'Plain text', icon: 'align-left' as const },
            ].map((type) => (
              <View key={type.label} style={[styles.typeCard, { backgroundColor: colors.white, borderColor: colors.border }]}>
                <Feather name={type.icon} size={19} color={colors.slate} />
                <Text style={[styles.typeLabel, { color: colors.ink }]}>{type.label}</Text>
                <Text style={[styles.typeDetail, { color: colors.slate }]}>{type.detail}</Text>
              </View>
            ))}
          </View>
          <Surface style={styles.statusCard}>
            <View style={[styles.statusIcon, { backgroundColor: uploadedDocumentId ? colors.successSoft : colors.paleBlue }]}><Feather name={uploadedDocumentId ? 'check' : 'clock'} size={16} color={uploadedDocumentId ? colors.success : colors.info} /></View>
            <View style={styles.statusCopy}>
              <Text style={[styles.statusTitle, { color: colors.ink }]}>{uploadedDocumentId ? 'Upload complete' : 'Ready to upload'}</Text>
              <Text style={[styles.statusDetail, { color: colors.slate }]}>{uploadedDocumentId ? 'Your document is queued; the next step tracks real processing progress.' : 'Supported formats: PDF, DOCX, TXT, and images.'}</Text>
            </View>
          </Surface>
          {uploadedDocumentId ? <PrimaryButton label="Track processing" icon="arrow-right" onPress={() => router.push({ pathname: '/processing', params: { documentId: uploadedDocumentId } })} /> : null}
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { paddingHorizontal: 18 },
  topBar: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20 },
  topBarTitle: { fontSize: 14, fontFamily: 'Inter_600SemiBold' },
  back: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  spacer: { width: 20 },
  dropZone: { minHeight: 190, borderRadius: 16, borderWidth: 1, borderStyle: 'dashed', alignItems: 'center', justifyContent: 'center', padding: 22 },
  uploadIcon: { width: 54, height: 54, borderRadius: 17, alignItems: 'center', justifyContent: 'center', marginBottom: 13 },
  dropTitle: { fontSize: 15, fontFamily: 'Inter_700Bold', textAlign: 'center', paddingHorizontal: 12 },
  dropDetail: { fontSize: 11, fontFamily: 'Inter_400Regular', textAlign: 'center', marginTop: 6 },
  loader: { marginTop: 12 },
  label: { fontSize: 14, fontFamily: 'Inter_700Bold', marginTop: 25, marginBottom: 10 },
  typeGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 9 },
  typeCard: { width: '48%', minHeight: 95, borderRadius: 13, borderWidth: 1, padding: 12 },
  typeLabel: { fontSize: 12, fontFamily: 'Inter_600SemiBold', marginTop: 9 },
  typeDetail: { fontSize: 10, fontFamily: 'Inter_400Regular', marginTop: 3 },
  statusCard: { flexDirection: 'row', alignItems: 'center', gap: 10, marginTop: 18 },
  statusIcon: { width: 34, height: 34, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  statusCopy: { flex: 1 },
  statusTitle: { fontSize: 12, fontFamily: 'Inter_600SemiBold' },
  statusDetail: { fontSize: 10, lineHeight: 15, fontFamily: 'Inter_400Regular', marginTop: 3 },
});
