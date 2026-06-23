import json
from pathlib import Path
from typing import List, Union

from pydantic import TypeAdapter

from recommender.schemas import CatalogItem, BuyerProfile


def load_catalog(catalog_path: Union[str, Path]) -> List[CatalogItem]:
    """
    Load and validate a product catalog from a JSON file.

    Args:
        catalog_path: Absolute or relative path to the catalog JSON file.
                      The file must contain a JSON array whose elements
                      conform to the CatalogItem schema.

    Returns:
        A validated list of CatalogItem objects.

    Raises:
        RuntimeError: If the file cannot be found or the JSON is malformed /
                      fails Pydantic schema validation.
    """
    catalog_path = Path(catalog_path)

    try:
        with open(catalog_path, "r", encoding="utf-8") as fh:
            raw_data = json.load(fh)
    except FileNotFoundError:
        raise RuntimeError(
            f"Catalog file not found: '{catalog_path}'. "
            "Ensure the path passed by the caller is correct."
        ) from None
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Failed to parse catalog JSON at '{catalog_path}': {exc}"
        ) from exc

    try:
        adapter = TypeAdapter(List[CatalogItem])
        return adapter.validate_python(raw_data)
    except Exception as exc:
        raise RuntimeError(
            f"Catalog data at '{catalog_path}' failed schema validation: {exc}"
        ) from exc

def load_profile(profile_path: Union[str, Path]) -> BuyerProfile:
    """
    Load and validate a buyer profile from a JSON file.

    Args:
        profile_path: Absolute or relative path to the user profile JSON file.
                      The file must contain a JSON object conforming to the
                      BuyerProfile schema, including nested ``history`` and
                      ``transactions`` lists.

    Returns:
        A validated BuyerProfile object with fully-typed nested records.

    Raises:
        RuntimeError: If the file cannot be found, the JSON is malformed, or
                      the data fails Pydantic schema validation.
    """
    profile_path = Path(profile_path)

    try:
        with open(profile_path, "r", encoding="utf-8") as fh:
            raw_data = json.load(fh)
    except FileNotFoundError:
        raise RuntimeError(
            f"Profile file not found: '{profile_path}'. "
            "Ensure the path passed by the caller is correct."
        ) from None
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Failed to parse profile JSON at '{profile_path}': {exc}"
        ) from exc

    try:
        return BuyerProfile.model_validate(raw_data)
    except Exception as exc:
        raise RuntimeError(
            f"Profile data at '{profile_path}' failed schema validation: {exc}"
        ) from exc

