import asyncio
import sys
from argparse import ArgumentParser
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.rag.ingestion import DocumentIngestionService
from app.database import connect_to_database


def parse_args() -> tuple[str | None, bool, bool]:
    parser = ArgumentParser(description="Index warehouse SOP documents safely.")
    parser.add_argument("--file", type=str, help="Relative filename to index from Data/documents")
    parser.add_argument("--all", action="store_true", help="Index all documents in Data/documents")
    parser.add_argument("--yes", action="store_true", help="Confirm indexing all documents without prompting")
    parser.add_argument("--force", action="store_true", help="Force reindexing even if documents already exist")
    args = parser.parse_args()
    return args.file, args.all, args.yes, args.force


if __name__ == "__main__":
    asyncio.run(connect_to_database())
    file_name, all_files, yes_flag, force_flag = parse_args()

    ingestion_service = DocumentIngestionService()
    data_dir = Path(__file__).resolve().parents[2] / "Data" / "documents"

    if all_files:
        if not yes_flag:
            print("WARNING: You are about to index all available PDF documents.")
            confirm = input("Type YES to continue: ")
            if confirm.strip().upper() != "YES":
                print("Indexing aborted.")
                sys.exit(0)
        results = ingestion_service.index_existing_documents(data_dir=data_dir, all_files=True, force=force_flag)
    elif file_name:
        results = ingestion_service.index_existing_documents(data_dir=data_dir, filename=file_name, force=force_flag)
    else:
        print("No file specified. Use --file <filename.pdf> or --all --yes.")
        sys.exit(0)

    print("Indexing results:")
    for item in results:
        print(item)
