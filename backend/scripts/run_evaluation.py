import argparse
import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.database import connect_to_database
from app.evaluation.service import EvaluationService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run warehouse RAG retrieval evaluation.")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--no-save", action="store_true")
    parser.add_argument("--with-generation", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    asyncio.run(connect_to_database())
    if args.with_generation:
        print("WARNING: --with-generation calls the Gemini chat model for every evaluation query.")
    result = EvaluationService().run(
        top_k=args.top_k,
        save_results=not args.no_save,
        with_generation=args.with_generation,
    )
    print(f"Evaluation ID: {result['evaluation_id']}")
    print(f"Total queries: {result['total_queries']}")
    print(f"Top-1 accuracy: {result['top_1_accuracy']:.2%}")
    print(f"Top-3 accuracy: {result['top_3_accuracy']:.2%}")
    print(f"Module top-3 accuracy: {result['module_top_3_accuracy']:.2%}")
    print(f"Average retrieval time: {result['average_retrieval_time_ms']:.3f} ms")
    print(f"Failed queries: {result['failed_queries']}")
    if result.get("json_report_path"):
        print(f"JSON report: {result['json_report_path']}")
        print(f"CSV report: {result['csv_report_path']}")


if __name__ == "__main__":
    main()
