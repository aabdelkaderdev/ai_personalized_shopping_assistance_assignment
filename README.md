# AI Shopping Assistant Test

A highly modular, type-safe, and LLM-powered retail recommendation system. This project demonstrates a CQRS-style architecture by strictly separating the read/inference logic from the state-mutation/write logic, enabling robust and scalable personalized shopping experiences.

## Architecture Overview

The system is built on a clean separation of concerns:
- **The "Brain" (`recommender/`)**: A pure, stateless LangChain LCEL pipeline. It handles all data extraction, mathematical ranking, category filtering, and LLM-driven inference to determine the optimal next purchase based on a user's behavioral history.
- **The "Action" (`simulator/`)**: A state-mutation module focused exclusively on business logic. It handles the generation of transaction receipts, UTC timestamping, UUID assignment, and idempotent file I/O to persist purchases to disk.

**Critical Portability Feature:**
The `recommender/` and `simulator/` folders are designed with strict boundaries, high cohesion, and low coupling. They are **completely portable**. You can drag and drop these two folders into *any* other Python project (such as a FastAPI backend, a Django app, or an event-driven AWS Lambda) and they will work out-of-the-box, provided the caller passes in the correct Pydantic data schemas.

## Project Structure

```text
.
├── recommender/
│   ├── analyzer.py        # Mathematical utilities and inventory tracking
│   ├── filtering.py       # Catalog slicing, ranking, and fallback logic
│   ├── memory.py          # Pydantic-validated JSON loaders
│   ├── pipeline.py        # Top-level LangChain LCEL orchestrator
│   ├── prompts/           # Externalized markdown prompt templates
│   └── schemas.py         # The Pydantic source-of-truth contracts
├── simulator/
│   ├── orchestrator.py    # Public facade linking recommendations to receipts
│   ├── receipts.py        # Transaction generation and UUID/UTC assignment
│   └── writer.py          # Safe, read-mutate-write file system I/O
├── data/
│   ├── catalog.json       # Master retail inventory
│   └── user_*.json        # Various mock user behavioral profiles
├── generate_recommendations.ipynb  # Interactive orchestration layer
└── requirements.txt
```

## Installation

1. Clone the repository and navigate to the root directory.
2. Create and activate a Python virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
3. Install the required dependencies:
   ```bash
   pip install langchain-core langchain-deepseek pydantic python-dotenv
   ```
   *(Note: You can easily swap `langchain-deepseek` for `langchain-openai` depending on your preferred LLM provider).*
4. Create a `.env` file in the root directory to store your LLM API key:
   ```bash
   echo 'DEEPSEEK_API_KEY="your-api-key-here"' > .env
   ```

## Usage - Demo Environment

To see the end-to-end simulation in action:
1. Launch Jupyter Notebook or JupyterLab.
2. Open `generate_recommendations.ipynb`.
3. Run the cells sequentially. The notebook will:
   - Load a user profile and the master catalog.
   - Execute the LCEL recommendation pipeline to fetch 3 context-aware suggestions.
   - Display the LLM's justification.
   - Trigger the `simulator` to "purchase" the top recommendation and permanently append the receipt to the user's JSON file.

## Usage - Standalone Integration

Because the engine is fully decoupled, integrating the "Brain" into your own application is straightforward. Here is a pure Python snippet demonstrating how to import and use the pipeline dynamically:

```python
import os
from dotenv import load_dotenv
from langchain_deepseek import ChatDeepSeek

from recommender.memory import load_profile, load_catalog
from recommender.pipeline import RecommendationPipeline

# 1. Initialize configuration and the LLM
load_dotenv()
llm = ChatDeepSeek(model="deepseek-chat", temperature=0)

# 2. Load your data (validated by Pydantic)
buyer_profile = load_profile("path/to/user.json")
catalog = load_catalog("path/to/catalog.json")

# 3. Instantiate and run the portable pipeline
pipeline = RecommendationPipeline(llm)
results = pipeline.run(buyer_profile, catalog)

# 4. Consume the output
print(f"LLM Reasoning: {results.justification}")
for item in results.recommendations:
    print(f"Suggested: {item.name} (${item.price})")
```
