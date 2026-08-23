import AsyncStorage from '@react-native-async-storage/async-storage';
import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import type { AppUser } from '@/types';

/**
 * The backend currently runs with ENABLE_DEV_AUTH=true (see pdf/security.py):
 * every request is authorized with a single shared bearer token
 * (EXPO_PUBLIC_DEV_AUTH_TOKEN, injected by services/apiClient.ts), and there
 * is no per-user credential check yet - that will be replaced by real
 * Firebase sign-in later. Until then, this context only keeps track of a
 * *local display identity* (name/organization shown in the UI) - it does
 * not claim to authenticate the typed password against anything.
 */
interface AuthContextValue {
  user: AppUser | null;
  isLoading: boolean;
  signIn: (emailOrName: string) => Promise<void>;
  continueAsReviewer: () => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);
const USER_KEY = '@documind/local-user';

function initialsFrom(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return '?';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

function buildUser(displayName: string): AppUser {
  return {
    name: displayName,
    initials: initialsFrom(displayName),
    organization: 'Local workspace',
    role: 'Document Reviewer',
    lastLogin: new Date().toLocaleString(undefined, {
      weekday: undefined,
      hour: '2-digit',
      minute: '2-digit',
    }),
  };
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AppUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    AsyncStorage.getItem(USER_KEY)
      .then((stored) => {
        if (stored) setUser(JSON.parse(stored) as AppUser);
      })
      .finally(() => setIsLoading(false));
  }, []);

  const saveUser = async (nextUser: AppUser) => {
    setUser(nextUser);
    await AsyncStorage.setItem(USER_KEY, JSON.stringify(nextUser));
  };

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isLoading,
      signIn: async (emailOrName: string) => {
        const displayName = emailOrName.includes('@') ? emailOrName.split('@')[0] : emailOrName;
        await saveUser(buildUser(displayName || 'Reviewer'));
      },
      continueAsReviewer: async () => saveUser(buildUser('Reviewer')),
      signOut: async () => {
        setUser(null);
        await AsyncStorage.removeItem(USER_KEY);
      },
    }),
    [isLoading, user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used inside AuthProvider');
  return context;
}
