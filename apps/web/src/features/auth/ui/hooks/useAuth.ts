// SPDX-License-Identifier: AGPL-3.0-or-later
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useContainer } from '../../../../app/di/ContainerContext';
import { getHomePathByRole, LoginCredentials } from '../../domain/authRules';
import { useAuthStore } from '../store/authStore';

export const useSystemBootStatus = () => {
  const { authGateway } = useContainer();
  return useQuery({
    queryKey: ['system-boot-status'],
    queryFn: () => authGateway.getSystemStatus(),
    staleTime: 10_000,
  });
};

export const useLogin = () => {
  const { loginUseCase } = useContainer();
  const setSession = useAuthStore((s) => s.setSession);
  const navigate = useNavigate();
  const qc = useQueryClient();

  return useMutation({
    mutationFn: (creds: LoginCredentials) => loginUseCase(creds),
    onSuccess: (res) => {
      // Isolate the cache on sign-in or user switch
      qc.clear();
      setSession(res.user, res.accessToken);
      navigate(getHomePathByRole(res.user.role), { replace: true });
    },
  });
};

export const useLogout = () => {
  const { authGateway } = useContainer();
  const clearSession = useAuthStore((s) => s.clearSession);
  const navigate = useNavigate();
  const qc = useQueryClient();

  return async () => {
    await authGateway.logout();
    clearSession();
    qc.clear();
    navigate('/login', { replace: true });
  };
};