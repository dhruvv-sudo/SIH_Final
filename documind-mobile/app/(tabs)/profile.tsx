import { Feather } from '@expo/vector-icons';
import { router } from 'expo-router';
import React from 'react';
import { Alert, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { AppHeader, BrandLockup, PrimaryButton, Surface } from '@/components/ui';
import { useAuth } from '@/context/AuthContext';
import { useColors } from '@/hooks/useColors';

export default function ProfileScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const { user, signOut } = useAuth();
  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={{ paddingTop: insets.top + 18, paddingBottom: insets.bottom + 100 }} showsVerticalScrollIndicator={false}>
        <View style={styles.content}>
          <AppHeader title="Profile" subtitle="Account and workspace preferences" initials={user?.initials} />
          <Surface style={styles.profileCard}><View style={[styles.avatar, { backgroundColor: colors.navy }]}><Text style={[styles.avatarText, { color: colors.white }]}>{user?.initials ?? '?'}</Text></View><View style={styles.profileCopy}><Text style={[styles.name, { color: colors.ink }]}>{user?.name ?? 'Not signed in'}</Text><Text style={[styles.role, { color: colors.slate }]}>{user?.role ?? 'Sign in from the welcome screen'}</Text><Text style={[styles.org, { color: colors.info }]}>{user?.organization ?? ''}</Text></View></Surface>
          <Text style={[styles.sectionLabel, { color: colors.ink }]}>Workspace</Text>
          <SettingsRow icon="sliders" label="AI preferences" detail="Response style and source visibility" onPress={() => router.push('/settings')} />
          <SettingsRow icon="bell" label="Notifications" detail="Processing and insight alerts" onPress={() => router.push('/settings')} />
          <SettingsRow icon="lock" label="Data & privacy" detail="Demo workspace controls" onPress={() => router.push('/settings')} />
          <Text style={[styles.sectionLabel, { color: colors.ink }]}>Support</Text>
          <SettingsRow icon="help-circle" label="Help center" detail="Learn how evidence-led review works" onPress={() => Alert.alert('Help center', 'Use Documents to open a source record, then review extracted fields, evidence, and insights before reporting.')} />
          <SettingsRow icon="info" label="About DocuMind AI" detail="Version 1.0 · Review workspace" onPress={() => Alert.alert('DocuMind AI', 'A document intelligence workspace for accountable review of source records.')} />
          <View style={[styles.sampleNote, { backgroundColor: colors.infoSoft }]}><Feather name="info" size={15} color={colors.info} /><Text style={[styles.sampleText, { color: colors.secondaryForeground }]}>Sign-in currently sets your local display name only. Full account security arrives with production login.</Text></View>
          <PrimaryButton label="Sign out" icon="log-out" secondary onPress={async () => { await signOut(); router.replace('/'); }} />
          <View style={styles.brandFooter}><BrandLockup /><Text style={[styles.footerText, { color: colors.slate }]}>AI-powered document intelligence</Text></View>
        </View>
      </ScrollView>
    </View>
  );
}

function SettingsRow({ icon, label, detail, onPress }: { icon: keyof typeof Feather.glyphMap; label: string; detail: string; onPress: () => void }) {
  const colors = useColors();
  return <Pressable accessibilityRole="button" accessibilityLabel={label} onPress={onPress} style={({ pressed }) => [styles.settingRow, { backgroundColor: colors.white, borderColor: colors.border }, pressed && { opacity: 0.78 }]}><View style={[styles.settingIcon, { backgroundColor: colors.paleBlue }]}><Feather name={icon} size={17} color={colors.info} /></View><View style={styles.settingCopy}><Text style={[styles.settingLabel, { color: colors.ink }]}>{label}</Text><Text style={[styles.settingDetail, { color: colors.slate }]}>{detail}</Text></View><Feather name="chevron-right" size={17} color={colors.slate} /></Pressable>;
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { paddingHorizontal: 18 },
  profileCard: { flexDirection: 'row', alignItems: 'center', gap: 12, marginBottom: 25 },
  avatar: { width: 52, height: 52, borderRadius: 18, alignItems: 'center', justifyContent: 'center' },
  avatarText: { fontSize: 16, fontFamily: 'Inter_700Bold' },
  profileCopy: { flex: 1 },
  name: { fontSize: 16, fontFamily: 'Inter_700Bold' },
  role: { fontSize: 11, fontFamily: 'Inter_400Regular', marginTop: 3 },
  org: { fontSize: 11, fontFamily: 'Inter_600SemiBold', marginTop: 5 },
  sectionLabel: { fontSize: 14, fontFamily: 'Inter_700Bold', marginBottom: 10, marginTop: 4 },
  settingRow: { flexDirection: 'row', alignItems: 'center', gap: 11, borderWidth: 1, borderRadius: 10, padding: 12, marginBottom: 8, minHeight: 68 },
  settingIcon: { width: 34, height: 34, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  settingCopy: { flex: 1 },
  settingLabel: { fontSize: 12, fontFamily: 'Inter_600SemiBold' },
  settingDetail: { fontSize: 10, fontFamily: 'Inter_400Regular', marginTop: 3 },
  sampleNote: { flexDirection: 'row', gap: 8, padding: 12, borderRadius: 10, marginTop: 14, marginBottom: 18 },
  sampleText: { flex: 1, fontSize: 11, lineHeight: 16, fontFamily: 'Inter_400Regular' },
  brandFooter: { alignItems: 'center', marginTop: 34, gap: 9 },
  footerText: { fontSize: 10, fontFamily: 'Inter_400Regular' },
});