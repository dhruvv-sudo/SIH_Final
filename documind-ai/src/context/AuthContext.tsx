import React, { createContext, useContext, useState, useEffect } from 'react';
import { apiClient } from '../api/client';

interface AuthContextType {
  tenantId: string | null;
  login: (tenant: string) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType>({
  tenantId: null,
  login: () => {},
  logout: () => {},
});

export const AuthProvider = ({ children }: { children: React.ReactNode }) => {
  const [tenantId, setTenantId] = useState<string | null>('default_tenant');

  useEffect(() => {
    const interceptor = apiClient.interceptors.request.use((config) => {
      if (tenantId) {
        config.headers['X-Tenant-ID'] = tenantId;
        config.headers.Authorization = `Bearer ${tenantId}-secret-key`;
      }
      return config;
    });

    return () => {
      apiClient.interceptors.request.eject(interceptor);
    };
  }, [tenantId]);

  const login = (tenant: string) => setTenantId(tenant);
  const logout = () => setTenantId(null);

  return (
    <AuthContext.Provider value={{ tenantId, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
