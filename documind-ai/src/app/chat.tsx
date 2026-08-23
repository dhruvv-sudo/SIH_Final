import React, { useState, useRef } from 'react';
import { StyleSheet, View, Text, TextInput, TouchableOpacity, FlatList, ActivityIndicator, KeyboardAvoidingView, Platform, SafeAreaView } from 'react-native';
import { useMutation } from '@tanstack/react-query';
import { sendMessage, ChatResponse } from '../api/chat';
import { BlurView } from 'expo-blur';
import { StatusBar } from 'expo-status-bar';

interface Message {
  id: string;
  text: string;
  isUser: boolean;
  citations?: ChatResponse['citations'];
}

export default function ChatScreen() {
  const [inputText, setInputText] = useState('');
  const [messages, setMessages] = useState<Message[]>([
    { id: 'initial', text: 'Hello! I am DocuMind AI. Ask me anything about your documents, and I will scan your entire vault to find the answer.', isUser: false }
  ]);
  const flatListRef = useRef<FlatList>(null);

  const chatMutation = useMutation({
    mutationFn: (text: string) => sendMessage(text),
    onSuccess: (data) => {
      setMessages((prev) => [...prev, { id: Date.now().toString(), text: data.answer, isUser: false, citations: data.citations }]);
      setTimeout(() => flatListRef.current?.scrollToEnd({ animated: true }), 100);
    },
    onError: (err: any) => {
      setMessages((prev) => [...prev, { id: Date.now().toString(), text: `Error: ${err.message || 'Failed to connect'}`, isUser: false }]);
    }
  });

  const handleSend = () => {
    if (!inputText.trim()) return;
    const userMsg = inputText.trim();
    setMessages((prev) => [...prev, { id: Date.now().toString(), text: userMsg, isUser: true }]);
    setInputText('');
    setTimeout(() => flatListRef.current?.scrollToEnd({ animated: true }), 100);
    chatMutation.mutate(userMsg);
  };

  const renderMessage = ({ item }: { item: Message }) => (
    <View style={[styles.messageWrapper, item.isUser ? styles.messageWrapperUser : styles.messageWrapperAI]}>
      {!item.isUser && (
        <View style={styles.aiAvatar}>
          <Text style={styles.aiAvatarText}>?</Text>
        </View>
      )}
      <View style={[styles.messageBubble, item.isUser ? styles.messageUser : styles.messageAI]}>
        <Text style={[styles.messageText, item.isUser ? styles.messageTextUser : styles.messageTextAI]}>
          {item.text}
        </Text>
        
        {item.citations && item.citations.length > 0 && (
          <View style={styles.citationsContainer}>
            <Text style={styles.citationsHeader}>Sources Cited</Text>
            {item.citations.map((cit, idx) => (
              <View key={cit.id} style={styles.citationBox}>
                <Text style={styles.citationBadge}>[Document Citation {idx + 1}]</Text>
                <Text style={styles.citationSnippet} numberOfLines={4}>"{cit.snippet}"</Text>
              </View>
            ))}
          </View>
        )}
      </View>
    </View>
  );

  return (
    <SafeAreaView style={styles.container}>
      <StatusBar style="dark" />
      <KeyboardAvoidingView style={styles.container} behavior={Platform.OS === 'ios' ? 'padding' : undefined} keyboardVerticalOffset={0}>
        
        <FlatList
          ref={flatListRef}
          data={messages}
          keyExtractor={(item) => item.id}
          renderItem={renderMessage}
          contentContainerStyle={styles.listContainer}
          showsVerticalScrollIndicator={false}
        />
        
        {chatMutation.isPending && (
          <View style={styles.typingIndicator}>
            <ActivityIndicator size="small" color="#6366F1" />
            <Text style={styles.typingText}>DocuMind AI is thinking...</Text>
          </View>
        )}
        
        <BlurView intensity={90} tint="light" style={styles.inputContainer}>
          <TextInput
            style={styles.input}
            placeholder="Ask anything..."
            placeholderTextColor="#9CA3AF"
            value={inputText}
            onChangeText={setInputText}
            multiline
            maxLength={500}
          />
          <TouchableOpacity 
            style={[styles.sendButton, !inputText.trim() && styles.sendButtonDisabled]} 
            onPress={handleSend}
            disabled={chatMutation.isPending || !inputText.trim()}
          >
            <Text style={styles.sendButtonIcon}>?</Text>
          </TouchableOpacity>
        </BlurView>

      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F9FAFB' },
  listContainer: { padding: 20, paddingTop: 40, paddingBottom: 20 },
  messageWrapper: { flexDirection: 'row', marginBottom: 24, width: '100%', alignItems: 'flex-end' },
  messageWrapperUser: { justifyContent: 'flex-end' },
  messageWrapperAI: { justifyContent: 'flex-start' },
  aiAvatar: { width: 36, height: 36, borderRadius: 18, backgroundColor: '#E0E7FF', justifyContent: 'center', alignItems: 'center', marginRight: 12, marginBottom: 4 },
  aiAvatarText: { fontSize: 18 },
  messageBubble: { maxWidth: '80%', padding: 16, borderRadius: 24 },
  messageUser: { backgroundColor: '#6366F1', borderBottomRightRadius: 6, shadowColor: '#6366F1', shadowOpacity: 0.2, shadowRadius: 8, elevation: 4 },
  messageAI: { backgroundColor: '#fff', borderBottomLeftRadius: 6, shadowColor: '#000', shadowOpacity: 0.04, shadowRadius: 8, elevation: 2, borderWidth: 1, borderColor: '#F3F4F6' },
  messageText: { fontSize: 16, lineHeight: 24 },
  messageTextUser: { color: '#fff', fontWeight: '500' },
  messageTextAI: { color: '#374151', fontWeight: '400' },
  citationsContainer: { marginTop: 16, paddingTop: 16, borderTopWidth: 1, borderColor: '#F3F4F6' },
  citationsHeader: { fontSize: 12, fontWeight: '700', color: '#9CA3AF', textTransform: 'uppercase', letterSpacing: 0.5, marginBottom: 12 },
  citationBox: { backgroundColor: '#F9FAFB', padding: 12, borderRadius: 12, marginBottom: 8, borderWidth: 1, borderColor: '#E5E7EB' },
  citationBadge: { fontSize: 12, fontWeight: '700', color: '#6366F1', marginBottom: 6 },
  citationSnippet: { fontSize: 13, color: '#4B5563', fontStyle: 'italic', lineHeight: 20 },
  typingIndicator: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 24, paddingBottom: 16 },
  typingText: { marginLeft: 12, fontSize: 14, color: '#6B7280', fontStyle: 'italic' },
  inputContainer: { flexDirection: 'row', padding: 16, paddingBottom: Platform.OS === 'ios' ? 32 : 16, alignItems: 'flex-end', borderTopWidth: 1, borderColor: 'rgba(255,255,255,0.4)' },
  input: { flex: 1, backgroundColor: '#fff', borderWidth: 1, borderColor: '#E5E7EB', borderRadius: 24, paddingHorizontal: 20, paddingTop: 14, paddingBottom: 14, maxHeight: 120, fontSize: 16, shadowColor: '#000', shadowOpacity: 0.02, shadowRadius: 4, elevation: 1 },
  sendButton: { width: 48, height: 48, borderRadius: 24, backgroundColor: '#6366F1', marginLeft: 12, justifyContent: 'center', alignItems: 'center', shadowColor: '#6366F1', shadowOpacity: 0.3, shadowRadius: 6, elevation: 4 },
  sendButtonDisabled: { backgroundColor: '#D1D5DB', shadowOpacity: 0 },
  sendButtonIcon: { color: '#fff', fontWeight: 'bold', fontSize: 24, marginTop: -2 },
});
