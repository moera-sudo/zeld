// SPDX-License-Identifier: AGPL-3.0-or-later
// Sends a certificate file to the server for the check, and names the company that signs them.
import { useMutation, useQuery } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';

export const useVerifyCertificate = () => {
  const { verifyGateway } = useContainer();
  return useMutation({ mutationFn: verifyGateway.verifyCertificate });
};

export const useIssuer = () => {
  const { verifyGateway } = useContainer();
  return useQuery({ queryKey: ['verify', 'issuer'], queryFn: verifyGateway.getIssuer });
};
