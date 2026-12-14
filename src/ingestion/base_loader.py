
# base_loader.py

from abc import ABC, abstractmethod

from src.models.document import Document, PageRecord


# All document loaders must implement the same loading interface.
class BaseLoader(ABC):

    @abstractmethod
    def load(self, document: Document) -> list[PageRecord]:
        pass