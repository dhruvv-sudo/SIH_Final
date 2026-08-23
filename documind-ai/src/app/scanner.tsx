import React, { useState, useRef } from 'react';
import { StyleSheet, View, Text, TouchableOpacity, Image, ActivityIndicator } from 'react-native';
import { CameraView, useCameraPermissions } from 'expo-camera';
import { useRouter } from 'expo-router';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { uploadDocument } from '../api/documents';

export default function ScannerScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [permission, requestPermission] = useCameraPermissions();
  const [photoUri, setPhotoUri] = useState<string | null>(null);
  const cameraRef = useRef<any>(null);

  const uploadMutation = useMutation({
    mutationFn: (file: { uri: string; name: string }) => uploadDocument(file.uri, file.name),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] });
      router.replace('/');
    },
  });

  if (!permission) {
    return <View style={styles.container}><ActivityIndicator size="large" /></View>;
  }

  if (!permission.granted) {
    return (
      <View style={styles.centerContainer}>
        <Text style={styles.text}>We need your permission to use the camera to scan documents.</Text>
        <TouchableOpacity style={styles.button} onPress={requestPermission}>
          <Text style={styles.buttonText}>Grant Permission</Text>
        </TouchableOpacity>
      </View>
    );
  }

  const handleCapture = async () => {
    if (cameraRef.current) {
      const photo = await cameraRef.current.takePictureAsync();
      setPhotoUri(photo.uri);
    }
  };

  const handleRetake = () => {
    setPhotoUri(null);
  };

  const handleConfirm = async () => {
    if (!photoUri) return;
    const filename = `scan_${Date.now()}.jpg`;
    await uploadMutation.mutateAsync({ uri: photoUri, name: filename });
  };

  if (photoUri) {
    return (
      <View style={styles.container}>
        <Image source={{ uri: photoUri }} style={styles.preview} />
        
        <View style={styles.controlsRow}>
          <TouchableOpacity style={[styles.controlBtn, styles.btnSecondary]} onPress={handleRetake}>
            <Text style={styles.btnSecondaryText}>Retake</Text>
          </TouchableOpacity>
          
          <TouchableOpacity 
            style={[styles.controlBtn, styles.btnPrimary]} 
            onPress={handleConfirm}
            disabled={uploadMutation.isPending}
          >
            {uploadMutation.isPending ? (
              <ActivityIndicator color='#fff' />
            ) : (
              <Text style={styles.btnPrimaryText}>Confirm & Upload</Text>
            )}
          </TouchableOpacity>
        </View>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <CameraView style={styles.camera} facing="back" ref={cameraRef}>
        <View style={styles.cameraOverlay}>
          <View style={styles.scannerGuide} />
          
          <View style={styles.captureContainer}>
            <TouchableOpacity style={styles.captureButton} onPress={handleCapture}>
              <View style={styles.captureInner} />
            </TouchableOpacity>
          </View>
        </View>
      </CameraView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#000' },
  centerContainer: { flex: 1, justifyContent: 'center', alignItems: 'center', padding: 20 },
  text: { fontSize: 16, textAlign: 'center', marginBottom: 20 },
  button: { backgroundColor: '#007AFF', padding: 16, borderRadius: 8 },
  buttonText: { color: '#fff', fontWeight: 'bold', fontSize: 16 },
  camera: { flex: 1 },
  cameraOverlay: { flex: 1, backgroundColor: 'transparent', justifyContent: 'space-between' },
  scannerGuide: { marginTop: 100, alignSelf: 'center', width: '85%', height: '60%', borderWidth: 2, borderColor: 'rgba(255,255,255,0.5)', borderRadius: 12 },
  captureContainer: { padding: 30, paddingBottom: 50, alignItems: 'center' },
  captureButton: { width: 70, height: 70, borderRadius: 35, backgroundColor: 'rgba(255, 255, 255, 0.3)', justifyContent: 'center', alignItems: 'center' },
  captureInner: { width: 54, height: 54, borderRadius: 27, backgroundColor: '#fff' },
  preview: { flex: 1, resizeMode: 'contain', backgroundColor: '#000' },
  controlsRow: { flexDirection: 'row', justifyContent: 'space-around', padding: 20, paddingBottom: 40, backgroundColor: '#000' },
  controlBtn: { paddingVertical: 14, paddingHorizontal: 24, borderRadius: 30, minWidth: 140, alignItems: 'center' },
  btnSecondary: { backgroundColor: '#333' },
  btnSecondaryText: { color: '#fff', fontSize: 16, fontWeight: 'bold' },
  btnPrimary: { backgroundColor: '#007AFF' },
  btnPrimaryText: { color: '#fff', fontSize: 16, fontWeight: 'bold' },
});
