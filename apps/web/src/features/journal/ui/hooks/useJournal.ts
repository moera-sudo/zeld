// SPDX-License-Identifier: AGPL-3.0-or-later
// Server state of the journal and its Excel export.
import { keepPreviousData, useMutation, useQuery } from '@tanstack/react-query';
import { useContainer } from '../../../../app/di/ContainerContext';
import { saveBlob } from '../../../../shared/lib/download';
import { JOURNAL_PAGE_SIZE, JournalFilter } from '../../domain/journalTypes';

export const journalKeys = {
  page: (filter: JournalFilter, page: number) => ['journal', filter, page] as const,
};

export const useJournal = (filter: JournalFilter, page: number) => {
  const { journalGateway } = useContainer();
  return useQuery({
    queryKey: journalKeys.page(filter, page),
    queryFn: () => journalGateway.getPage(filter, page, JOURNAL_PAGE_SIZE),
    placeholderData: keepPreviousData,
  });
};

// The browser saves the file, a plain link would not carry the access token
export const useJournalExport = () => {
  const { journalGateway } = useContainer();
  return useMutation({
    mutationFn: async (filter: JournalFilter) =>
      saveBlob(
        await journalGateway.exportExcel(filter),
        `zeld-journal-${new Date().toISOString().slice(0, 10)}.xlsx`,
      ),
  });
};
