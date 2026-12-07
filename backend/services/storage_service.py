
import json
import shutil

from pathlib import Path
from uuid import uuid4, UUID
from datetime import datetime, timezone


# Dataset storage directory
UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def get_dataset_directory(dataset_id):

    try:
        valid_id = str(UUID(str(dataset_id)))
    except (ValueError, TypeError):
        raise ValueError("Invalid dataset ID")

    return UPLOAD_DIR / valid_id


def save_dataset(filename, content, profile):

    extension = Path(filename).suffix.lower()

    if extension not in {".csv", ".xlsx"}:
        raise ValueError("Unsupported file format")

    dataset_id = str(uuid4())

    dataset_dir = get_dataset_directory(dataset_id)

    dataset_dir.mkdir(exist_ok=False)

    stored_filename = f"data{extension}"

    metadata = {
        "id": dataset_id,
        "name": filename,
        "stored_filename": stored_filename,
        "size": len(content),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "profile": profile
    }

    try:

        # Save the original dataset
        file_path = dataset_dir / stored_filename

        file_path.write_bytes(content)

        # Save dataset metadata
        metadata_path = dataset_dir / "metadata.json"

        with metadata_path.open("w", encoding="utf-8") as file:

            json.dump(
                metadata,
                file,
                indent=4,
                ensure_ascii=False,
                allow_nan=False
            )

    except Exception:

        shutil.rmtree(dataset_dir, ignore_errors=True)

        raise

    return metadata


def get_dataset(dataset_id):

    dataset_dir = get_dataset_directory(dataset_id)

    metadata_path = dataset_dir / "metadata.json"

    if not metadata_path.is_file():
        raise FileNotFoundError("Dataset not found")

    with metadata_path.open("r", encoding="utf-8") as file:

        metadata = json.load(file)

    return metadata


def get_dataset_file(dataset_id):

    metadata = get_dataset(dataset_id)

    dataset_dir = get_dataset_directory(dataset_id)

    file_path = dataset_dir / metadata["stored_filename"]

    if not file_path.is_file():
        raise FileNotFoundError("Dataset file not found")

    return file_path


def list_datasets():

    datasets = []

    for dataset_dir in UPLOAD_DIR.iterdir():

        if not dataset_dir.is_dir():
            continue

        try:

            metadata = get_dataset(dataset_dir.name)

            datasets.append(metadata)

        except (ValueError, FileNotFoundError, json.JSONDecodeError):

            continue

    datasets.sort(
        key=lambda item: item["created_at"],
        reverse=True
    )

    return datasets


def delete_dataset(dataset_id):

    dataset_dir = get_dataset_directory(dataset_id)

    # Verify that the dataset exists
    get_dataset(dataset_id)

    shutil.rmtree(dataset_dir)

    return {
        "id": dataset_id,
        "message": "Dataset deleted successfully"
    }
