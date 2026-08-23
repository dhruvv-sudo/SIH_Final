import { Feather } from '@expo/vector-icons';
import React, { useState } from 'react';
import { ActivityIndicator, KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { AppHeader, Surface } from '@/components/ui';
import { chatApi } from '@/services/api';
import type { ChatCitation } from '@/services/api';
import { useColors } from '@/hooks/useColors';

const suggestions = ['What is this document about?', 'What are the important dates?', 'Are there inconsistencies?', 'Summarize the risks'];

interface AnswerState {
  question: string;
  answer: string;
  citations: ChatCitation[];
}

export default function AiScreen() {
  const colors = useColors();
  const insets = useSafeAreaInsets();
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState<AnswerState | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const ask = async (value = question) => {
    if (!value.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const response = await chatApi.ask(value);
      setAnswer({ question: value, answer: response.answer, citations: response.citations });
      setQuestion('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong asking the AI.');
    } finally {
      setLoading(false);
    }
  };

  const topCitation = answer?.citations[0];

  return (
    <KeyboardAvoidingView style={[styles.root, { backgroundColor: colors.background }]} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <ScrollView contentContainerStyle={{ paddingTop: insets.top + 18, paddingBottom: insets.bottom + 112 }} keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
        <View style={styles.content}>
          <AppHeader title="Ask AI" subtitle="Ask questions about your documents." />
          <View style={[styles.scope, { backgroundColor: colors.infoSoft, borderColor: colors.accent }]}><Feather name="layers" size={15} color={colors.info} /><Text style={[styles.scopeLabel, { color: colors.secondaryForeground }]}>Scope</Text><Text style={[styles.scopeValue, { color: colors.info }]}>All documents</Text></View>
          {error ? (
            <Surface style={[styles.answerCard, { borderColor: colors.warningBorder, borderWidth: 1 }]}>
              <Text style={[styles.answer, { color: colors.warning }]}>{error}</Text>
            </Surface>
          ) : null}
          {!answer ? (
            <View style={styles.welcome}>
              <View style={[styles.aiIcon, { backgroundColor: colors.navy }]}><Feather name="aperture" size={22} color={colors.white} /></View>
              <Text style={[styles.welcomeTitle, { color: colors.ink }]}>Document intelligence assistant</Text>
              <Text style={[styles.welcomeDetail, { color: colors.slate }]}>Ask a question and I'll point you back to the source document and page.</Text>
            </View>
          ) : (
            <Surface style={styles.answerCard}>
              <View style={[styles.questionRow, { borderBottomColor: colors.divider }]}><View style={[styles.userDot, { backgroundColor: colors.secondary }]}><Feather name="user" size={13} color={colors.info} /></View><Text style={[styles.question, { color: colors.ink }]}>{answer.question}</Text></View>
              <View style={styles.answerRow}>
                <View style={[styles.aiDot, { backgroundColor: colors.navy }]}><Feather name="aperture" size={13} color={colors.white} /></View>
                <View style={styles.answerCopy}>
                  <Text style={[styles.answer, { color: colors.ink }]}>{answer.answer}</Text>
                  {topCitation ? (
                    <View style={styles.source}>
                      <Feather name="file-text" size={13} color={colors.info} />
                      <Text style={[styles.sourceText, { color: colors.info }]}>{topCitation.page ? `Page ${topCitation.page}` : 'Source'} \u00b7 {Math.round(topCitation.retrieval_score * 100)}% match</Text>
                    </View>
                  ) : null}
                </View>
              </View>
            </Surface>
          )}
          <Text style={[styles.sectionLabel, { color: colors.ink }]}>Suggested questions</Text>
          <View style={styles.suggestions}>{suggestions.map((item) => <Pressable accessibilityRole="button" accessibilityLabel={item} key={item} onPress={() => ask(item)} style={({ pressed }) => [styles.suggestion, { backgroundColor: colors.white, borderColor: colors.border }, pressed && { opacity: 0.78 }]}><Text style={[styles.suggestionText, { color: colors.ink }]}>{item}</Text><Feather name="arrow-up-right" size={14} color={colors.info} /></Pressable>)}</View>
        </View>
      </ScrollView>
      <View style={[styles.composer, { backgroundColor: colors.background, borderTopColor: colors.border, paddingBottom: Math.max(insets.bottom, 12) }]}>
        <View style={[styles.inputWrap, { backgroundColor: colors.white, borderColor: colors.border }]}>
          <TextInput accessibilityLabel="Ask a question" multiline onChangeText={setQuestion} onSubmitEditing={() => ask()} placeholder="Ask about your documents..." placeholderTextColor={colors.slate} style={[styles.input, { color: colors.ink }]} value={question} />
          <Pressable accessibilityRole="button" accessibilityLabel="Send question" disabled={loading} onPress={() => ask()} style={[styles.send, { backgroundColor: colors.primary }]}>{loading ? <ActivityIndicator size="small" color={colors.white} /> : <Feather name="arrow-up" size={17} color={colors.white} />}</Pressable>
        </View>
        <Text style={[styles.disclaimer, { color: colors.slate }]}>Answers are grounded in your uploaded documents and may be incomplete.</Text>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  content: { paddingHorizontal: 18 },
  scope: { flexDirection: 'row', alignItems: 'center', gap: 8, borderRadius: 10, borderWidth: 1, paddingHorizontal: 12, paddingVertical: 10, marginBottom: 26 },
  scopeLabel: { fontSize: 11, fontFamily: 'Inter_500Medium' },
  scopeValue: { flex: 1, fontSize: 11, fontFamily: 'Inter_600SemiBold', textAlign: 'right' },
  welcome: { alignItems: 'center', paddingHorizontal: 25, paddingVertical: 26 },
  aiIcon: { width: 50, height: 50, borderRadius: 16, alignItems: 'center', justifyContent: 'center', marginBottom: 14 },
  welcomeTitle: { fontSize: 17, fontFamily: 'Inter_700Bold', textAlign: 'center' },
  welcomeDetail: { fontSize: 12, lineHeight: 18, textAlign: 'center', fontFamily: 'Inter_400Regular', marginTop: 7 },
  answerCard: { marginBottom: 22 },
  questionRow: { flexDirection: 'row', gap: 10, paddingBottom: 14, borderBottomWidth: 1 },
  userDot: { width: 26, height: 26, borderRadius: 13, alignItems: 'center', justifyContent: 'center' },
  question: { flex: 1, fontSize: 13, lineHeight: 19, fontFamily: 'Inter_600SemiBold' },
  answerRow: { flexDirection: 'row', gap: 10, paddingTop: 15 },
  aiDot: { width: 26, height: 26, borderRadius: 13, alignItems: 'center', justifyContent: 'center' },
  answerCopy: { flex: 1 },
  answer: { fontSize: 13, lineHeight: 20, fontFamily: 'Inter_400Regular' },
  source: { flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap', gap: 6, marginTop: 13 },
  sourceText: { fontSize: 10, fontFamily: 'Inter_600SemiBold' },
  sectionLabel: { fontSize: 14, fontFamily: 'Inter_700Bold', marginBottom: 11 },
  suggestions: { gap: 8 },
  suggestion: { minHeight: 48, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', borderWidth: 1, borderRadius: 10, paddingHorizontal: 13, paddingVertical: 10 },
  suggestionText: { fontSize: 12, fontFamily: 'Inter_500Medium' },
  composer: { position: 'absolute', left: 0, right: 0, bottom: 0, borderTopWidth: 1, paddingHorizontal: 18, paddingTop: 11 },
  inputWrap: { minHeight: 48, maxHeight: 110, borderRadius: 12, borderWidth: 1, flexDirection: 'row', alignItems: 'center', paddingLeft: 13, paddingRight: 6 },
  input: { flex: 1, fontSize: 13, lineHeight: 18, fontFamily: 'Inter_400Regular', paddingVertical: 9 },
  send: { width: 36, height: 36, borderRadius: 11, alignItems: 'center', justifyContent: 'center' },
  disclaimer: { fontSize: 9, fontFamily: 'Inter_400Regular', textAlign: 'center', marginTop: 7 },
});
