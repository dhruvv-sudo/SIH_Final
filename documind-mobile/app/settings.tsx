import { Feather } from '@expo/vector-icons';
import { router } from 'expo-router';
import React, { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Switch, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { AppHeader, Surface } from '@/components/ui';
import { useColors } from '@/hooks/useColors';

export default function SettingsScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const [notifications, setNotifications] = useState(true);
  const [showSources, setShowSources] = useState(true);
  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={{ paddingTop: insets.top + 18, paddingBottom: insets.bottom + 30 }} showsVerticalScrollIndicator={false}>
        <View style={styles.content}>
           <View style={styles.topBar}><Pressable accessibilityRole="button" accessibilityLabel="Go back" onPress={() => router.back()} style={styles.topBarButton}><Feather name="arrow-left" size={20} color={colors.ink} /></Pressable><Text style={[styles.topBarTitle, { color: colors.ink }]}>Settings</Text><View style={styles.topBarSpacer} /></View>
          <AppHeader title="Settings" subtitle="Tune the workspace for your review style." />
          <Text style={[styles.label, { color: colors.ink }]}>Appearance</Text>
          <Surface style={styles.row}><View style={[styles.rowIcon, { backgroundColor: colors.paleBlue }]}><Feather name="sun" size={17} color={colors.info} /></View><View style={styles.rowCopy}><Text style={[styles.rowTitle, { color: colors.ink }]}>Light interface</Text><Text style={[styles.rowDetail, { color: colors.slate }]}>Optimized for document readability</Text></View><Text style={[styles.staticValue, { color: colors.slate }]}>Default</Text></Surface>
          <Text style={[styles.label, { color: colors.ink }]}>Notifications</Text>
          <ToggleRow icon="bell" label="Processing updates" detail="Get notified when processing changes" value={notifications} onChange={setNotifications} />
          <ToggleRow icon="eye" label="Insight alerts" detail="Highlight conflicts and important dates" value={showSources} onChange={setShowSources} />
          <Text style={[styles.label, { color: colors.ink }]}>AI preferences</Text>
          <Surface style={styles.row}><View style={[styles.rowIcon, { backgroundColor: colors.paleBlue }]}><Feather name="message-square" size={17} color={colors.info} /></View><View style={styles.rowCopy}><Text style={[styles.rowTitle, { color: colors.ink }]}>Evidence visibility</Text><Text style={[styles.rowDetail, { color: colors.slate }]}>Show source and page with every answer</Text></View><Feather name="check" size={18} color={colors.success} /></Surface>
          <View style={[styles.note, { backgroundColor: colors.infoSoft }]}><Feather name="info" size={15} color={colors.info} /><Text style={[styles.noteText, { color: colors.secondaryForeground }]}>Sign-in and identity controls run in developer mode until production authentication is enabled (see AGENTS notes).</Text></View>
        </View>
      </ScrollView>
    </View>
  );
}

function ToggleRow({ icon, label, detail, value, onChange }: { icon: keyof typeof Feather.glyphMap; label: string; detail: string; value: boolean; onChange: (value: boolean) => void }) {
  const colors = useColors();
  return <Surface style={styles.row}><View style={[styles.rowIcon, { backgroundColor: colors.paleBlue }]}><Feather name={icon} size={17} color={colors.info} /></View><View style={styles.rowCopy}><Text style={[styles.rowTitle, { color: colors.ink }]}>{label}</Text><Text style={[styles.rowDetail, { color: colors.slate }]}>{detail}</Text></View><Switch accessibilityLabel={label} value={value} onValueChange={onChange} trackColor={{ false: colors.muted, true: colors.accent }} thumbColor={value ? colors.info : colors.slate} /></Surface>;
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { paddingHorizontal: 18 },
  topBar: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20 },
  topBarTitle: { fontSize: 14, fontFamily: 'Inter_600SemiBold' },
  topBarButton: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  topBarSpacer: { width: 44 },
  label: { fontSize: 14, fontFamily: 'Inter_700Bold', marginBottom: 10, marginTop: 5 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 9 },
  rowIcon: { width: 35, height: 35, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  rowCopy: { flex: 1 },
  rowTitle: { fontSize: 12, fontFamily: 'Inter_600SemiBold' },
  rowDetail: { fontSize: 10, fontFamily: 'Inter_400Regular', lineHeight: 15, marginTop: 3 },
  staticValue: { fontSize: 10, fontFamily: 'Inter_600SemiBold' },
  note: { flexDirection: 'row', gap: 8, padding: 12, borderRadius: 10, marginTop: 18 },
  noteText: { flex: 1, fontSize: 11, lineHeight: 16, fontFamily: 'Inter_400Regular' },
});