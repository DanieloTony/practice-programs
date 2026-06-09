import pytest
from app.services.storage import LocalStorageProvider
import os

def test_local_storage_provider(tmp_path):
    storage_dir = tmp_path / "uploads"
    provider = LocalStorageProvider(base_dir=str(storage_dir))

    # Test save
    test_file = tmp_path / "test.txt"
    test_file.write_text("Hello")

    with open(test_file, "rb") as f:
        saved_path = provider.save_file(f, "test.txt")

    assert os.path.exists(saved_path)
    assert "test.txt" in saved_path

    # Test delete
    result = provider.delete_file(saved_path)
    assert result is True
    assert not os.path.exists(saved_path)
