import statistics
from collections import defaultdict
from typing import Dict, List, Set, Any

from recommender.schemas import CatalogItem, PastPurchase


def calculate_user_metrics(history: List[PastPurchase]) -> Dict[str, Any]:
    """
    Derive price boundaries and a purchase blacklist from a user's history.

    Handles three edge cases:
    - Cold start (0 items): all numeric metrics return 0.0; blacklist is empty.
    - Single purchase (1 item): median equals the item's price; a ±40% synthetic
      range is applied (min = price * 0.6, max = price * 1.4) to give the
      downstream pipeline actionable breathing room.
    - Standard (2+ items): median via statistics.median(); true min/max bounds.

    Args:
        history: A list of validated PastPurchase objects from the buyer profile.

    Returns:
        A dictionary with keys:
            "median_price" (float): Central price tendency.
            "min_price"    (float): Lower price bound.
            "max_price"    (float): Upper price bound.
            "blacklist"    (set[str]): Deduplicated set of already-purchased product names.
    """
    blacklist: Set[str] = {item.product_id for item in history}

    if len(history) == 0:
        return {
            "median_price": 0.0,
            "min_price": 0.0,
            "max_price": 0.0,
            "blacklist": blacklist,
        }

    if len(history) == 1:
        price = history[0].price
        return {
            "median_price": price,
            "min_price": round(price * 0.6, 2),
            "max_price": round(price * 1.4, 2),
            "blacklist": blacklist,
        }

    prices: List[float] = [item.price for item in history]
    return {
        "median_price": statistics.median(prices),
        "min_price": min(prices),
        "max_price": max(prices),
        "blacklist": blacklist,
    }


def calculate_available_inventory(inventory: List[CatalogItem], blacklist: Set[str]) -> Dict[str, int]:
    """
    Count available (unbought) items per category across the full catalog.

    Every category present in the catalog is guaranteed to appear in the output,
    even if all its items are blacklisted (count = 0). This ensures the downstream
    LLM prompt has complete category visibility and never recommends from a
    depleted category.

    Strategy:
    - Pass 1: Seed every discovered category at 0 to enforce complete representation.
    - Pass 2: Increment a category's count only when the item's ``product_id``
              is absent from the blacklist.

    Args:
        inventory: The full list of validated CatalogItem objects.
        blacklist: A set of ``product_id`` strings for already-purchased items.

    Returns:
        A dict mapping each category name to its integer available stock count.
    """
    available: Dict[str, int] = defaultdict(int)

    # Pass 1 — seed all categories at 0 to guarantee complete representation.
    for item in inventory:
        if item.category not in available:
            available[item.category] = 0

    # Pass 2 — count only items whose product_id is not in the blacklist.
    for item in inventory:
        if item.product_id not in blacklist:
            available[item.category] += 1

    return dict(available)
