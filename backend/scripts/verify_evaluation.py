import asyncio
import sys
from pathlib import Path

import chromadb

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.config import get_backend_root, settings
from app.database import connect_to_database
from app.evaluation.service import EvaluationService


def main() -> None:
    asyncio.run(connect_to_database())
    service = EvaluationService()
    assert service.dataset_path.exists(), f"Missing evaluation CSV: {service.dataset_path}"
    assert len(service._load_rows()) >= 50, "Evaluation CSV must contain at least 50 queries"
    chroma_path = get_backend_root() / settings.chroma_persist_dir.removeprefix("./")
    vectors = chromadb.PersistentClient(path=str(chroma_path)).get_collection("warehouse_documents").count()
    assert vectors > 0, "ChromaDB has no indexed vectors"

    result = service.run(top_k=3, save_results=True, with_generation=False)
    assert result["total_queries"] >= 50
    assert result["failed_queries"] == 0
    assert isinstance(result["top_3_accuracy"], float)
    assert result["per_query_results"]
    assert Path(result["json_report_path"]).exists()
    assert Path(result["csv_report_path"]).exists()

    print("Evaluation verification: PASS")
    print(f"Total queries: {result['total_queries']}")
    print(f"Top-1 accuracy: {result['top_1_accuracy']:.2%}")
    print(f"Top-3 accuracy: {result['top_3_accuracy']:.2%}")
    print(f"Module top-3 accuracy: {result['module_top_3_accuracy']:.2%}")
    print(f"Average retrieval time: {result['average_retrieval_time_ms']:.3f} ms")
    print(f"JSON report: {result['json_report_path']}")
    print(f"CSV report: {result['csv_report_path']}")


if __name__ == "__main__":
    main()
