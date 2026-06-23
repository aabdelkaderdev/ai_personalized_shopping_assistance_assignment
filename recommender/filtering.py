from typing import Dict, List, Set
from recommender.schemas import CatalogItem, LLMDecision


def filter_and_rank_catalog(
    catalog: List[CatalogItem],
    blacklist: Set[str],
    decision: LLMDecision,
    median_price: float,
) -> Dict[str, List[CatalogItem]]:
    """
    Filter the master catalog and produce two independently ranked item pools.

    Filtering:
        Any item whose ``product_id`` is present in the ``blacklist`` is
        unconditionally excluded before any further processing.

    Pool separation:
        Remaining items are split into two mutually exclusive pools based on
        the LLM's category choices:
        - ``primary_pool``   — items whose category matches ``decision.recommended_category``.
        - ``secondary_pool`` — items whose category matches ``decision.secondary_category``.

    Proximity ranking:
        Both pools are sorted independently in ascending order by:
            distance = abs(item.price - median_price)
        Items closest to the user's median price appear first (index 0).

    Args:
        catalog:      The full list of validated CatalogItem objects.
        blacklist:    A set of ``product_id`` strings representing purchased items.
        decision:     The validated LLMDecision object from the LLM response.
        median_price: The mathematical median price of the user's purchase history.

    Returns:
        A dict with two keys:
            ``"primary_pool"``   — ranked list matching the recommended category.
            ``"secondary_pool"`` — ranked list matching the secondary category.
    """
    available = [item for item in catalog if item.product_id not in blacklist]

    primary_pool = [
        item for item in available
        if item.category == decision.recommended_category
    ]
    secondary_pool = [
        item for item in available
        if item.category == decision.secondary_category
    ]

    rank_key = lambda item: abs(item.price - median_price)  
    primary_pool.sort(key=rank_key)
    secondary_pool.sort(key=rank_key)

    return {
        "primary_pool": primary_pool,
        "secondary_pool": secondary_pool,
    }


def execute_slot_filling(
    primary_pool: List[CatalogItem],
    secondary_pool: List[CatalogItem],
    global_fallback_pool: List[CatalogItem],
) -> List[CatalogItem]:
    """
    Select exactly 3 distinct items via a tiered fallback cascade.

    Tiers are drained in priority order until the final list reaches 3 items:
        Tier 1 — ``primary_pool``:        items from the LLM's recommended category.
        Tier 2 — ``secondary_pool``:      items from the LLM's secondary category.
        Tier 3 — ``global_fallback_pool``: all remaining unbought items.

    Each pool is assumed to be pre-sorted by proximity to the user's median price
    (closest first). A ``seen_ids`` set prevents duplicate ``product_id``s from
    being added even if the input pools unexpectedly overlap.

    Args:
        primary_pool:        Pre-sorted unbought items matching the primary category.
        secondary_pool:      Pre-sorted unbought items matching the secondary category.
        global_fallback_pool: Pre-sorted unbought items from all remaining categories.

    Returns:
        A list of exactly 3 CatalogItem objects.
    """
    final: List[CatalogItem] = []
    seen_ids: set = set()

    def _drain(pool: List[CatalogItem]) -> None:
        for item in pool:
            if len(final) == 3:
                break
            if item.product_id not in seen_ids:
                final.append(item)
                seen_ids.add(item.product_id)

    _drain(primary_pool)
    _drain(secondary_pool)
    _drain(global_fallback_pool)

    return final
