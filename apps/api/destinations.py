"""Operator-controlled mapping for isolated Connect test exercises."""

import json
import os
import re
from uuid import UUID

from .main import check


def destination(room):
    if os.getenv("PAW_STRIPE_TEST") != "1":
        return None
    try:
        accounts = json.loads(os.getenv("PAW_CONNECT_TEST_ACCOUNTS", "{}"))
        valid = (
            isinstance(accounts, dict)
            and all(
                str(UUID(k)) == k
                and isinstance(v, str)
                and re.fullmatch(r"acct_[a-zA-Z0-9]+", v)
                for k, v in accounts.items()
            )
            and len(set(accounts.values())) == len(accounts)
        )
    except (TypeError, ValueError):
        valid = False
    check(valid, "Invalid Connect sandbox mapping", 503)
    return accounts.get(str(room))
