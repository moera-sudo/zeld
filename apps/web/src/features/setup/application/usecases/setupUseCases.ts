import { DomainError } from '../../../../shared/domain/types';
import { SetupDraft } from '../../domain/setupTypes';
import { verifySeedCheckWords } from '../../domain/setupValidation';
import { SetupGateway } from '../ports';

export const makeCheckLightwalletd = (gw: SetupGateway) => async (url: string) => {
  const clean = url.trim();
  if (!clean.startsWith('https://') && !clean.startsWith('http://')) {
    throw new DomainError('INVALID_URL', 'Адрес должен начинаться с https:// или http://');
  }
  return gw.checkLightwalletd(clean);
};

export const makeCompleteSetup = (gw: SetupGateway) => async (draft: SetupDraft) => {
  if (draft.network === 'mainnet') {
    throw new DomainError('MAINNET_BLOCKED', 'Mainnet заблокирован до прохождения аудита');
  }
  if (!draft.lightwalletdVerified) {
    throw new DomainError('NODE_NOT_VERIFIED', 'Сначала проверьте подключение к lightwalletd');
  }
  if (draft.walletMode === 'create' && !draft.walletVerifiedWords) {
    throw new DomainError('SEED_NOT_VERIFIED', 'Подтвердите контрольные слова №3, №11, №19');
  }
  return gw.completeSetup(draft);
};

export { verifySeedCheckWords };