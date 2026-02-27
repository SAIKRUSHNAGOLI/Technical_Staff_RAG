"""Patent Word Search Dependency Injection"""

from .patent_word_search_di import (
    provide_patent_word_search_service,
    provide_search_presenter,
    provide_search_usecase,
)

__all__ = [
    "provide_search_presenter",
    "provide_search_usecase",
    "provide_patent_word_search_service",
]
