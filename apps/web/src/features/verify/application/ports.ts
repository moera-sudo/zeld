// SPDX-License-Identifier: AGPL-3.0-or-later
// What the public verification page needs from the API.
import { Verification } from '../domain/verifyTypes';

export interface VerifyGateway {
  // Public: no session, a forged file is a result, not an error
  verifyCertificate(document: Record<string, unknown>): Promise<Verification>;
  // Company that signs the certificates of this Zeld, null before the first certificate
  getIssuer(): Promise<string | null>;
}
