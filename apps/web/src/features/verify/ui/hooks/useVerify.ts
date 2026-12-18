// SPDX-License-Identifier: AGPL-3.0-or-later
// Sends a certificate file to the server for the check.
import { useMutation } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';

export const useVerifyCertificate = () => {
  const { verifyGateway } = useContainer();
  return useMutation({ mutationFn: verifyGateway.verifyCertificate });
};
