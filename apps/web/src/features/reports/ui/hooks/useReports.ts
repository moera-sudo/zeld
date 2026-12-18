// SPDX-License-Identifier: AGPL-3.0-or-later
// Server state of the reports.
import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';
import { TaxParams } from '../../domain/reportTypes';

export const reportsKeys = {
  taxes: (params: TaxParams) => ['reports', 'taxes', params] as const,
  forecast: (months: number) => ['reports', 'forecast', months] as const,
};

export const useTaxReport = (params: TaxParams) => {
  const { reportsGateway } = useContainer();
  return useQuery({
    queryKey: reportsKeys.taxes(params),
    queryFn: () => reportsGateway.getTaxes(params),
    placeholderData: keepPreviousData,
  });
};

export const useForecast = (months: number) => {
  const { reportsGateway } = useContainer();
  return useQuery({
    queryKey: reportsKeys.forecast(months),
    queryFn: () => reportsGateway.getForecast(months),
    placeholderData: keepPreviousData,
  });
};
