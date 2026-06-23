"""
simulator.receipts
~~~~~~~~~~~~~~~~~~
Pure business logic for transforming a CatalogItem into a structured
TransactionRecord.  Performs no file I/O.
"""

import uuid
from datetime import datetime, timezone

from recommender.schemas import CatalogItem, TransactionRecord


def create_transaction_record(item: CatalogItem) -> TransactionRecord:
    """
    Build a validated TransactionRecord from a purchased CatalogItem.

    Generated metadata:
        - ``transaction_id``: A unique hex string via ``uuid.uuid4().hex``.
        - ``timestamp``:      Current UTC time in ISO-8601 format.
        - ``status``:         Statically set to ``"success"``.

    Args:
        item: The CatalogItem selected for purchase.

    Returns:
        A fully-validated TransactionRecord Pydantic object.
    """
    return TransactionRecord(
        transaction_id=uuid.uuid4().hex,
        product=item.name,
        category=item.category,
        price=item.price,
        status="success",
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
