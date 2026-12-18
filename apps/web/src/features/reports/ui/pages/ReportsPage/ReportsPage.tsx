// SPDX-License-Identifier: AGPL-3.0-or-later
// Planning reports of the accountant: taxes and the money forecast.
import React from 'react';
import { PageHeader } from '../../../../../shared/ui/PageHeader/PageHeader';
import { ForecastCard } from '../../components/ForecastCard/ForecastCard';
import { TaxesCard } from '../../components/TaxesCard/TaxesCard';

export const ReportsPage: React.FC = () => (
  <>
    <PageHeader title="Reports" />
    <ForecastCard />
    <TaxesCard />
  </>
);
