"""
simulator.orchestrator
~~~~~~~~~~~~~~~~~~~~~~
Public facade for the simulation module.  This is the single entry point
that the Jupyter Notebook imports to execute a mock purchase and persist
the resulting transaction.
"""

from pathlib import Path
from typing import Union

from recommender.schemas import FinalRecommendation, TransactionRecord
from simulator.receipts import create_transaction_record
from simulator.writer import append_transaction_to_file


def execute_mock_purchase(
    profile_path: Union[str, Path],
    recommendation_results: FinalRecommendation,
    item_index: int = 0,
) -> TransactionRecord:
    """
    Simulate a user purchasing a recommended item.

    Sequence:
        1. Extract the target ``CatalogItem`` from the recommendation results
           at the given ``item_index``.
        2. Generate a ``TransactionRecord`` receipt via ``receipts.py``.
        3. Persist the receipt to the user's profile file via ``writer.py``.
        4. Return the receipt to the caller.

    Args:
        profile_path:          Path to the user profile JSON file.
        recommendation_results: The ``FinalRecommendation`` output from the pipeline.
        item_index:            Zero-based index into the recommendations list.
                               Defaults to 0 (the top-ranked item).

    Returns:
        The created ``TransactionRecord`` object.

    Raises:
        ValueError: If ``item_index`` is out of bounds for the recommendations list.
    """
    items = recommendation_results.recommendations

    if item_index < 0 or item_index >= len(items):
        raise ValueError(
            f"item_index {item_index} is out of bounds for recommendations "
            f"list of length {len(items)}. Valid range: 0–{len(items) - 1}."
        )

    # Step 1 — extract the target item.
    target_item = items[item_index]

    # Step 2 — generate the receipt.
    transaction = create_transaction_record(target_item)

    # Step 3 — persist to disk.
    append_transaction_to_file(profile_path, transaction)

    # Step 4 — return to caller.
    return transaction
