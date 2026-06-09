from app.services.storage import StorageProvider, LocalStorageProvider

def get_storage_provider() -> StorageProvider:
    return LocalStorageProvider()
