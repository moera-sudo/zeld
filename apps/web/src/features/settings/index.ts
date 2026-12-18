// SPDX-License-Identifier: AGPL-3.0-or-later
// Public interface of the settings feature.
export { AdminSettingsPage } from './ui/pages/AdminSettingsPage/AdminSettingsPage';
export type { ExtraSettingsTab } from './ui/pages/AdminSettingsPage/AdminSettingsPage';
export { NetworkPanel } from './ui/components/NetworkPanel/NetworkPanel';
export { PayoutDaySelect } from './ui/components/PayoutDaySelect/PayoutDaySelect';
export { PublicAddressField } from './ui/components/PublicAddressField/PublicAddressField';
export { TimezoneSelect } from './ui/components/TimezoneSelect/TimezoneSelect';
export { useCompanySettings, useNetworkConnection } from './ui/hooks/useSettings';
export { settingsApi, toCompanySettings } from './service/settingsApi';
export type { CompanySettingsDto } from './service/settingsApi';
export type { SettingsGateway } from './application/ports';
export type { CompanySettings } from './domain/settingsTypes';
export {
  companyNameSchema,
  getBrowserTimezone,
  payoutDaySchema,
  publicUrlSchema,
} from './domain/settingsTypes';
