# SPDX-License-Identifier: AGPL-3.0-or-later
from fastapi import Depends

from src.exceptions import NotFoundError
from src.features.zns.resolver import MockZnsResolver, ZnsResolver, get_zns_resolver


def get_mock_zns(resolver: ZnsResolver = Depends(get_zns_resolver)) -> MockZnsResolver:
    # The development router is connected only with the mock, this is the second line of defence
    if not isinstance(resolver, MockZnsResolver):
        raise NotFoundError
    return resolver
