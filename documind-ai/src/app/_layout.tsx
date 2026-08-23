import { Stack } from 'expo-router';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from '../context/AuthContext';

const queryClient = new QueryClient();

export default function RootLayout() {
  return (
    <AuthProvider>
      <QueryClientProvider client={queryClient}>
        <Stack>
          <Stack.Screen name='index' options={{ title: 'DocuMind AI' }} />
          <Stack.Screen name='chat' options={{ title: 'Chat & Insights', presentation: 'modal' }} />
          <Stack.Screen name='compare' options={{ title: 'Compare Documents' }} />
          <Stack.Screen name='graph' options={{ title: 'Knowledge Graph Explorer' }} />
          <Stack.Screen name='scanner' options={{ title: 'Scan Document', headerShown: false, presentation: 'fullScreenModal' }} />
        </Stack>
      </QueryClientProvider>
    </AuthProvider>
  );
}
