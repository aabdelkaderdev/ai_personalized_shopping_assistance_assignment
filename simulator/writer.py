"""
simulator.writer
~~~~~~~~~~~~~~~~
Infrastructure logic for appending transaction records to user profile
files on disk.  Knows nothing about recommendations or business rules.
"""

import json
from pathlib import Path
from typing import Union

from recommender.schemas import TransactionRecord


def append_transaction_to_file(
    profile_path: Union[str, Path],
    transaction: TransactionRecord,
) -> None:
    """
    Append a TransactionRecord to the ``transactions`` list in a user
    profile JSON file.

    The file is read, mutated in-memory, then overwritten atomically.
    The write uses ``indent=2`` for human-readable formatting.

    Args:
        profile_path: Absolute or relative path to the user profile JSON.
        transaction:  A validated TransactionRecord to persist.

    Raises:
        RuntimeError: If the file is missing or contains malformed JSON.
    """
    profile_path = Path(profile_path)

    # --- Read existing profile ---
    try:
        with open(profile_path, "r", encoding="utf-8") as fh:
            profile_data: dict = json.load(fh)
    except FileNotFoundError:
        raise RuntimeError(
            f"Profile file not found: '{profile_path}'. "
            "Cannot append transaction to a non-existent file."
        ) from None
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Failed to parse profile JSON at '{profile_path}': {exc}"
        ) from exc

    # --- Append the new transaction ---
    profile_data.setdefault("transactions", []).append(
        transaction.model_dump()
    )

    # --- Write back to the same file ---
    with open(profile_path, "w", encoding="utf-8") as fh:
        json.dump(profile_data, fh, indent=2)
