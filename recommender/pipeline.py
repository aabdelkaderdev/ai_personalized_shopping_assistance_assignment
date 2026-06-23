from typing import List
from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from recommender.schemas import BuyerProfile, CatalogItem, FinalRecommendation, LLMDecision
from recommender.analyzer import calculate_user_metrics, calculate_available_inventory
from recommender.filtering import filter_and_rank_catalog, execute_slot_filling


class RecommendationPipeline:
    """
    Pipeline for generating product recommendations.
    """

    def __init__(self, llm: BaseChatModel) -> None:
        """
        Initialize the RecommendationPipeline and compile the immutable LCEL chain.

        Three instance attributes are set:
            ``self.llm``    — the injected chat model, stored for potential
                             direct access by the ``run()`` method.
            ``self.prompt`` — a ``ChatPromptTemplate`` loaded from the raw text
                             of ``recommender/prompts/recommend.md``.
            ``self.chain``  — the compiled LCEL runnable:
                             ``self.prompt | structured_llm``
                             where ``structured_llm`` is the LLM bound to the
                             ``LLMDecision`` schema via ``with_structured_output``.

        Args:
            llm: An instantiated LangChain ``BaseChatModel`` injected by the caller.

        Raises:
            RuntimeError: If the prompt template file cannot be found or read.
        """
        self.llm = llm

        # --- Load the prompt template from disk ---
        prompt_path = "recommender/prompts/recommend.md"
        try:
            with open(prompt_path, "r", encoding="utf-8") as fh:
                raw_template = fh.read()
        except FileNotFoundError:
            raise RuntimeError(
                f"Prompt template not found at '{prompt_path}'. "
                "Ensure the notebook is executed from the project root."
            ) from None

        self.prompt: ChatPromptTemplate = ChatPromptTemplate.from_template(raw_template)

        # --- Bind structured output schema and compile the LCEL chain ---
        structured_llm = self.llm.with_structured_output(LLMDecision)
        self.chain = self.prompt | structured_llm

    def run(self, buyer_profile: BuyerProfile, catalog: List[CatalogItem]) -> FinalRecommendation:
        """
        Execute the full recommendation orchestration pipeline.

        Sequence:
            1. Analytics  — extract price metrics and purchase blacklist from history.
            2. LLM        — invoke the compiled LCEL chain to obtain a structured
                           ``LLMDecision`` (recommended and secondary categories).
            3. Filtering  — split and rank the unbought catalog into primary and
                           secondary pools by proximity to the user's median price.
            4. Fallback   — build a global fallback pool from the remaining catalog
                           items not already in the primary or secondary pools.
            5. Slot fill  — select exactly 3 distinct items via tiered pool drain.
            6. Package    — wrap the 3 items and LLM justification into a
                           ``FinalRecommendation`` and return it.

        Args:
            buyer_profile: Validated ``BuyerProfile`` representing the user's state.
            catalog:       Validated list of all available ``CatalogItem`` objects.

        Returns:
            A ``FinalRecommendation`` containing exactly 3 items and a justification.
        """
        # --- Step 1: Analytics extraction ---
        metrics = calculate_user_metrics(buyer_profile.history)
        median_price: float = metrics["median_price"]
        min_price: float = metrics["min_price"]
        max_price: float = metrics["max_price"]
        blacklist: set = metrics["blacklist"]

        available_categories = calculate_available_inventory(catalog, blacklist)

        # --- Step 2: LLM invocation via LCEL chain ---
        # self.chain = self.prompt | structured_llm  (compiled in __init__)
        # chain.invoke() accepts a plain dict mapping prompt template variables.
        llm_decision: LLMDecision = self.chain.invoke({
            "user_history": buyer_profile.history,
            "median_price": median_price,
            "min_price": min_price,
            "max_price": max_price,
            "available_categories": available_categories,
        })

        # --- Step 3: Catalog filtering and proximity ranking ---
        pools = filter_and_rank_catalog(
            catalog=catalog,
            blacklist=blacklist,
            decision=llm_decision,
            median_price=median_price,
        )
        primary_pool: List[CatalogItem] = pools["primary_pool"]
        secondary_pool: List[CatalogItem] = pools["secondary_pool"]

        # --- Step 4: Global fallback pool construction ---
        # Collect product_ids already covered by the two pools.
        covered_ids: set = (
            {item.product_id for item in primary_pool}
            | {item.product_id for item in secondary_pool}
        )
        # Remaining: unbought AND not already in primary/secondary, sorted by proximity.
        global_fallback_pool: List[CatalogItem] = sorted(
            [
                item for item in catalog
                if item.product_id not in blacklist
                and item.product_id not in covered_ids
            ],
            key=lambda item: abs(item.price - median_price),
        )

        # --- Step 5: Slot filling — select exactly 3 items ---
        final_items: List[CatalogItem] = execute_slot_filling(
            primary_pool=primary_pool,
            secondary_pool=secondary_pool,
            global_fallback_pool=global_fallback_pool,
        )

        # --- Step 6: Final packaging ---
        return FinalRecommendation(
            recommendations=final_items,
            justification=llm_decision.justification,
        )
