import { Feather } from '@expo/vector-icons';
import { CameraType, CameraView, FlashMode, useCameraPermissions } from 'expo-camera';
import { router } from 'expo-router';
import React, { useRef, useState } from 'react';
import { ActivityIndicator, Alert, Pressable, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { AppHeader, PrimaryButton, Surface } from '@/components/ui';
import { useColors } from '@/hooks/useColors';
import { documentsApi } from '@/services/api';

export default function ScanScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const cameraRef = useRef<CameraView>(null);
  const [permission, requestPermission] = useCameraPermissions();
  const [facing, setFacing] = useState<CameraType>('back');
  const [flash, setFlash] = useState<FlashMode>('off');
  const [capturedUri, setCapturedUri] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  const capture = async () => {
    if (!cameraRef.current) return;
    try {
      const photo = await cameraRef.current.takePictureAsync({ quality: 0.85 });
      if (photo?.uri) setCapturedUri(photo.uri);
    } catch (err) {
      Alert.alert('Capture failed', err instanceof Error ? err.message : 'Could not capture the photo.');
    }
  };

  const useDocument = async () => {
    if (!capturedUri) return;
    setUploading(true);
    try {
      const filename = `scan_${Date.now()}.jpg`;
      const result = await documentsApi.upload(capturedUri, filename, 'image/jpeg');
      router.push({ pathname: '/processing', params: { documentId: result.document_id } });
      setCapturedUri(null);
    } catch (err) {
      Alert.alert('Upload failed', err instanceof Error ? err.message : 'Could not upload the scanned document.');
    } finally {
      setUploading(false);
    }
  };

  if (!permission) {
    return <View style={[styles.root, { backgroundColor: colors.navy }]} />;
  }

  if (!permission.granted) {
    return (
      <View style={[styles.root, { backgroundColor: colors.navy, paddingTop: insets.top + 18, paddingBottom: insets.bottom + 80 }]}>
        <View style={[styles.content, styles.permissionWrap]}>
          <Feather name="camera-off" size={40} color={colors.white} />
          <Text style={[styles.permissionTitle, { color: colors.white }]}>Camera access needed</Text>
          <Text style={[styles.permissionDetail, { color: colors.accent }]}>DocuMind AI needs camera access to scan documents.</Text>
          <PrimaryButton label="Grant camera access" icon="camera" onPress={requestPermission} />
        </View>
      </View>
    );
  }

  return (
    <View style={[styles.root, { backgroundColor: colors.navy, paddingTop: insets.top + 18, paddingBottom: insets.bottom + 80 }]}>
      <View style={styles.content}>
        <View style={styles.headerRow}>
          <AppHeader title="Scan document" subtitle="Position the document inside the frame." light />
          {capturedUri ? (
            <Pressable accessibilityRole="button" accessibilityLabel="Retake" onPress={() => setCapturedUri(null)} style={styles.closeButton}><Feather name="x" size={21} color={colors.white} /></Pressable>
          ) : null}
        </View>
        <View style={[styles.cameraFrame, { borderColor: colors.info }]}>
          <View style={[styles.corner, styles.cornerTopLeft, { borderColor: colors.white }]} /><View style={[styles.corner, styles.cornerTopRight, { borderColor: colors.white }]} /><View style={[styles.corner, styles.cornerBottomLeft, { borderColor: colors.white }]} /><View style={[styles.corner, styles.cornerBottomRight, { borderColor: colors.white }]} />
          {capturedUri ? (
            <View style={styles.previewImageWrap}>
              <Feather name="file-text" size={44} color={colors.info} style={{ marginBottom: 12 }} />
              <Text style={[styles.previewText, { color: colors.white }]}>Page captured</Text>
              <Text style={[styles.previewMeta, { color: colors.accent }]}>Ready for processing</Text>
            </View>
          ) : (
            <CameraView ref={cameraRef} style={StyleSheet.absoluteFill} facing={facing} flash={flash} />
          )}
        </View>
        <View style={styles.controls}>
          <Pressable accessibilityLabel="Toggle flash" onPress={() => setFlash((f) => (f === 'off' ? 'on' : 'off'))} style={styles.circleControl}>
            <Feather name="zap" size={19} color={flash === 'on' ? colors.info : colors.white} />
          </Pressable>
          <Pressable accessibilityLabel={capturedUri ? 'Retake document' : 'Capture document'} onPress={capturedUri ? () => setCapturedUri(null) : capture} style={[styles.capture, { backgroundColor: colors.white }]}>
            <View style={[styles.captureInner, { backgroundColor: colors.info }]}><Feather name={capturedUri ? 'refresh-cw' : 'camera'} size={22} color={colors.white} /></View>
          </Pressable>
          <Pressable accessibilityLabel="Switch camera" onPress={() => setFacing((f) => (f === 'back' ? 'front' : 'back'))} style={styles.circleControl}>
            <Feather name="refresh-ccw" size={19} color={colors.white} />
          </Pressable>
        </View>
        {capturedUri ? (
          <Surface style={[styles.useCard, { backgroundColor: colors.white }]}>
            <View style={styles.useCopy}><Text style={[styles.useTitle, { color: colors.ink }]}>Page captured</Text><Text style={[styles.useDetail, { color: colors.slate }]}>Use this image to begin document analysis.</Text></View>
            {uploading ? <ActivityIndicator color={colors.info} /> : <PrimaryButton label="Use document" icon="arrow-right" compact onPress={useDocument} />}
          </Surface>
        ) : (
          <Text style={[styles.instruction, { color: colors.accent }]}>Keep the page flat and well lit for clearer extraction.</Text>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { flex: 1, paddingHorizontal: 18 },
  headerRow: { flexDirection: 'row', alignItems: 'flex-start' },
  closeButton: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  permissionWrap: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 14 },
  permissionTitle: { fontSize: 17, fontFamily: 'Inter_700Bold', textAlign: 'center' },
  permissionDetail: { fontSize: 12, lineHeight: 18, textAlign: 'center', fontFamily: 'Inter_400Regular', marginBottom: 8 },
  cameraFrame: { flex: 1, minHeight: 380, marginTop: 20, borderWidth: 1, borderRadius: 18, position: 'relative', overflow: 'hidden' },
  corner: { width: 30, height: 30, position: 'absolute', zIndex: 2 },
  cornerTopLeft: { top: 16, left: 16, borderTopWidth: 3, borderLeftWidth: 3 },
  cornerTopRight: { top: 16, right: 16, borderTopWidth: 3, borderRightWidth: 3 },
  cornerBottomLeft: { bottom: 16, left: 16, borderBottomWidth: 3, borderLeftWidth: 3 },
  cornerBottomRight: { bottom: 16, right: 16, borderBottomWidth: 3, borderRightWidth: 3 },
  previewImageWrap: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  previewText: { fontSize: 14, fontFamily: 'Inter_600SemiBold', marginTop: 12 },
  previewMeta: { fontSize: 11, fontFamily: 'Inter_400Regular', marginTop: 4 },
  controls: { flexDirection: 'row', justifyContent: 'space-around', alignItems: 'center', paddingVertical: 24 },
  circleControl: { width: 42, height: 42, alignItems: 'center', justifyContent: 'center' },
  capture: { width: 74, height: 74, borderRadius: 37, alignItems: 'center', justifyContent: 'center' },
  captureInner: { width: 60, height: 60, borderRadius: 30, alignItems: 'center', justifyContent: 'center' },
  instruction: { textAlign: 'center', fontSize: 12, fontFamily: 'Inter_400Regular', marginTop: 2 },
  useCard: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  useCopy: { flex: 1 },
  useTitle: { fontSize: 13, fontFamily: 'Inter_600SemiBold' },
  useDetail: { fontSize: 10, lineHeight: 15, fontFamily: 'Inter_400Regular', marginTop: 3 },
});
