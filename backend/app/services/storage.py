import os
import shutil
from abc import ABC, abstractmethod
from typing import BinaryIO
import uuid

class StorageProvider(ABC):
    @abstractmethod
    def save_file(self, file_obj: BinaryIO, filename: str) -> str:
        pass

    @abstractmethod
    def get_file_path(self, file_path: str) -> str:
        pass

    @abstractmethod
    def delete_file(self, file_path: str) -> bool:
        pass

class LocalStorageProvider(StorageProvider):
    def __init__(self, base_dir: str = "uploads"):
        self.base_dir = base_dir
        if not os.path.exists(self.base_dir):
            os.makedirs(self.base_dir)

    def save_file(self, file_obj: BinaryIO, filename: str) -> str:
        unique_filename = f"{uuid.uuid4()}_{filename}"
        file_path = os.path.join(self.base_dir, unique_filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file_obj, buffer)
        return file_path

    def get_file_path(self, file_path: str) -> str:
        return file_path

    def delete_file(self, file_path: str) -> bool:
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False
