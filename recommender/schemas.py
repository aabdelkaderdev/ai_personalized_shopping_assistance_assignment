from typing import List
from pydantic import BaseModel, Field

class PastPurchase(BaseModel):
    """
    Contract 0a: PastPurchase
    Represents a single historical purchase with product details.
    """
    product_id: str
    product: str
    category: str
    price: float

class TransactionRecord(BaseModel):
    """
    Contract 0b: TransactionRecord
    A fully-validated receipt for an executed purchase.
    """
    transaction_id: str
    product: str
    category: str
    price: float
    status: str
    timestamp: str

class CatalogItem(BaseModel):
    """
    Contract 1: CatalogItem
    Input: Raw dictionary from catalog.json.
    Output: Validated object enforcing product_id, name, category, and price.
    """
    product_id: str
    name: str
    category: str
    price: float

class BuyerProfile(BaseModel):
    """
    Contract 2: BuyerProfile
    Input: Raw dictionary from userX.json.
    Output: Validated object enforcing user_id, history (list of past purchases), and transactions (the append-only log).
    """
    user_id: str
    history: List[PastPurchase] = Field(description="List of past purchases")
    transactions: List[TransactionRecord] = Field(default_factory=list, description="The append-only transaction log")

class LLMDecision(BaseModel):
    """
    Contract 3: LLMDecision
    Input: The raw string/JSON output from the LLM.
    Output: A strict object requiring recommended_category, secondary_category, and justification.
    """
    recommended_category: str
    secondary_category: str
    justification: str

class FinalRecommendation(BaseModel):
    """
    Contract 4: FinalRecommendation
    Input: Python objects passed from the final pipeline step.
    Output: An object containing the top 3 CatalogItems and the LLMDecision justification to display to the user.
    """
    recommendations: List[CatalogItem] = Field(
        description="The top 3 CatalogItems"
    )
    justification: str = Field(
        description="The LLMDecision justification to display to the user"
    )
