import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.rag.router import RAGRouter
from app.database import connect_to_database


def main() -> None:
    asyncio.run(connect_to_database())
    router = RAGRouter()
    print("Using the existing index. This script does not index PDFs automatically.")

    questions = [
        (
            "What should I do if damaged goods are found during receiving?",
            {"receiving_standard_operating_procedure.pdf", "warehouse_exception_handling_guide.pdf"},
        ),
        (
            "What is the difference between available quantity and reserved quantity?",
            {"inventory_control_standard_operating_procedure.pdf"},
        ),
        (
            "What should a picker do if an item is not found in the assigned location?",
            {"picking_and_packing_standard_operating_procedure.pdf", "warehouse_exception_handling_guide.pdf"},
        ),
        (
            "Who can upload warehouse SOP documents?",
            {"wms_security_and_role_access_guide.pdf"},
        ),
    ]

    for question, expected_documents in questions:
        response = router.query(question)
        citations = response.get("citations", [])
        retrieved_docs = [citation.get("document") for citation in citations]
        pages = [citation.get("page") for citation in citations]
        retrieved_chunks = response.get("retrieved_chunks", [])
        assert str(response.get("answer", "")).strip(), "Answer is empty"
        assert citations, "Citations are missing"
        assert retrieved_chunks, "Retrieved chunks are missing"
        assert all(isinstance(page, int) and page > 0 for page in pages), "Citation page is missing"
        assert expected_documents.intersection(retrieved_docs), (
            f"Expected one of {sorted(expected_documents)}, retrieved {retrieved_docs}"
        )
        print(f"\nQuestion: {question}")
        print(f"Answer: {response.get('answer', '')}")
        print(f"Citations: {citations}")
        print(f"Retrieved document names: {retrieved_docs}")
        print(f"Retrieved page numbers: {pages}")
        print(f"Retrieved chunks count: {len(retrieved_chunks)}")
        print("Verification: PASS")


if __name__ == "__main__":
    main()
