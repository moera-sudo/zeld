// SPDX-License-Identifier: AGPL-3.0-or-later
// Sign-in and sign-out for components. Routes react to the changed user by themselves.
import { useMutation } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';

export const useLogin = () => {
  const { session } = useContainer();
  // gcTime: the password must not stay in the cache after the page is closed
  return useMutation({ mutationFn: session.signIn, gcTime: 0 });
};

export const useLogout = () => {
  const { session } = useContainer();
  return useMutation({ mutationFn: session.signOut });
};
