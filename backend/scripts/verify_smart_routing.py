import sys
from pathlib import Path

import httpx

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.config import settings


BASE_URL = "http://127.0.0.1:8001"
TESTS = [
    ("Show low-stock items in WH-01.", "low_stock"),
    ("Where is SKU-1042 located?", "inventory_lookup"),
    ("Which items need replenishment?", "replenishment"),
    ("What should I do if barcode scanning fails during picking?", "document_rag"),
    ("What should I do if damaged goods are found during receiving?", "document_rag"),
    ("Which low-stock items need reorder and what is the reorder point rule?", "hybrid"),
]


def main() -> None:
    assert settings.llm_provider == "gemini", "LLM_PROVIDER must be gemini"
    assert settings.allow_openai is False, "ALLOW_OPENAI must be false"
    assert not settings.openai_api_key, "OPENAI_API_KEY must be empty"

    with httpx.Client(base_url=BASE_URL, timeout=120.0) as client:
        login = client.post(
            "/auth/login",
            json={"email": "admin@example.com", "password": "Admin@123"},
        )
        login.raise_for_status()
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        failures = []
        for question, expected_route in TESTS:
            print(f"\nQuestion: {question}")
            try:
                response = client.post(
                    "/chat/query",
                    headers=headers,
                    json={"question": question, "top_k": 3, "limit": 10},
                )
                response.raise_for_status()
                result = response.json()
                route = result.get("route_used")
                data = result.get("data") or []
                citations = result.get("citations") or []
                chunks = result.get("retrieved_chunks") or []
                documents = sorted({item.get("document", "") for item in citations})

                assert route == expected_route, f"expected {expected_route}, got {route}"
                assert str(result.get("answer", "")).strip(), "answer is empty"
                if route in {"inventory_lookup", "low_stock", "replenishment"}:
                    assert data, "inventory route returned no data"
                    assert not citations and not chunks, "pure inventory route called document RAG"
                elif route == "document_rag":
                    assert citations and chunks, "document route is missing citations or chunks"
                elif route == "hybrid":
                    assert data and citations and chunks, "hybrid route is missing data or RAG context"

                print(f"Route used: {route}")
                print(f"Answer preview: {result['answer'][:240].replace(chr(10), ' ')}")
                print(f"Data count: {len(data)}")
                print(f"Citations count: {len(citations)}")
                print(f"Retrieved documents: {documents}")
                print("Verification: PASS")
            except Exception as exc:
                failures.append(f"{question}: {exc}")
                print(f"Verification: FAIL - {exc}")

    if failures:
        raise AssertionError("\n".join(failures))
    print("\nAll smart-routing checks passed. OpenAI was not used.")


if __name__ == "__main__":
    main()
