// SPDX-License-Identifier: AGPL-3.0-or-later
// Downloaded blocks between the network and the scanner of the Zcash library.
use std::{
    collections::BTreeMap,
    convert::Infallible,
    pin::Pin,
    sync::{Mutex, MutexGuard},
};

use zcash_client_backend::{
    data_api::{
        chain::{BlockCache, BlockSource, error::Error as ChainError},
        scanning::ScanRange,
    },
    proto::compact_formats::CompactBlock,
};
use zcash_protocol::consensus::BlockHeight;

use crate::wallet::lock;

/// Downloaded blocks wait here until they are scanned, at most one batch at a time.
#[derive(Default)]
pub struct MemoryBlocks(Mutex<BTreeMap<u32, CompactBlock>>);

type CacheFuture<'a, T> =
    Pin<Box<dyn Future<Output = std::result::Result<T, Infallible>> + Send + 'a>>;

impl MemoryBlocks {
    fn blocks(&self) -> MutexGuard<'_, BTreeMap<u32, CompactBlock>> {
        lock(&self.0)
    }

    fn in_range(&self, range: &ScanRange) -> Vec<CompactBlock> {
        let range = u32::from(range.block_range().start)..u32::from(range.block_range().end);
        let blocks = self.blocks();
        blocks.range(range).map(|(_, block)| block.clone()).collect()
    }
}

impl BlockSource for MemoryBlocks {
    type Error = Infallible;

    fn with_blocks<F, E>(
        &self,
        from_height: Option<BlockHeight>,
        limit: Option<usize>,
        with_block: F,
    ) -> std::result::Result<(), ChainError<E, Infallible>>
    where
        F: FnMut(CompactBlock) -> std::result::Result<(), ChainError<E, Infallible>>,
    {
        let from = from_height.map_or(0, u32::from);
        let blocks = self.blocks();
        let selected = blocks.range(from..).take(limit.unwrap_or(usize::MAX));
        selected.map(|(_, block)| block.clone()).try_for_each(with_block)
    }
}

// The trait is declared with async_trait, these are the same signatures without the macro
impl BlockCache for MemoryBlocks {
    fn get_tip_height(
        &self,
        range: Option<&ScanRange>,
    ) -> std::result::Result<Option<BlockHeight>, Infallible> {
        let height = match range {
            Some(range) => self.in_range(range).last().map(CompactBlock::height),
            None => self.blocks().keys().last().map(|h| (*h).into()),
        };
        Ok(height)
    }

    fn read<'a, 'b, 'c>(&'a self, range: &'b ScanRange) -> CacheFuture<'c, Vec<CompactBlock>>
    where
        'a: 'c,
        'b: 'c,
        Self: 'c,
    {
        Box::pin(async { Ok(self.in_range(range)) })
    }

    fn insert<'a, 'c>(&'a self, blocks: Vec<CompactBlock>) -> CacheFuture<'c, ()>
    where
        'a: 'c,
        Self: 'c,
    {
        let blocks = blocks.into_iter().map(|block| (u32::from(block.height()), block));
        self.blocks().extend(blocks);
        Box::pin(async { Ok(()) })
    }

    fn delete<'a, 'c>(&'a self, range: ScanRange) -> CacheFuture<'c, ()>
    where
        'a: 'c,
        Self: 'c,
    {
        let range = range.block_range();
        let range = u32::from(range.start)..u32::from(range.end);
        // Deleted at once: the caller awaits it only after the whole synchronization
        self.blocks().retain(|height, _| !range.contains(height));
        Box::pin(async { Ok(()) })
    }
}

#[cfg(test)]
mod tests {
    use zcash_client_backend::data_api::scanning::ScanPriority;

    use super::*;

    fn range(start: u32, end: u32) -> ScanRange {
        ScanRange::from_parts(start.into()..end.into(), ScanPriority::Historic)
    }

    #[tokio::test]
    async fn blocks_are_kept_only_until_deleted() {
        let cache = MemoryBlocks::default();
        let block = |height| CompactBlock { height, ..Default::default() };
        cache.insert((1..=5).map(block).collect()).await.unwrap();
        assert_eq!(cache.get_tip_height(None).unwrap(), Some(5.into()));
        assert_eq!(cache.get_tip_height(Some(&range(1, 4))).unwrap(), Some(3.into()));
        assert_eq!(cache.read(&range(2, 4)).await.unwrap().len(), 2);

        let mut heights = vec![];
        let collect = |block: CompactBlock| {
            heights.push(block.height);
            Ok(())
        };
        cache.with_blocks::<_, Infallible>(Some(2.into()), Some(3), collect).unwrap();
        assert_eq!(heights, [2, 3, 4]);

        cache.delete(range(1, 5)).await.unwrap();
        assert_eq!(cache.read(&range(1, 9)).await.unwrap().len(), 1);
    }
}
