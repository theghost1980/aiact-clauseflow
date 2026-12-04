"""Clause modules and the registry."""
from .article_9 import Article9Clause
from .base import ClauseProtocol, ClauseRegistry, registry
from .iso_42001_6_1_2 import Iso42001Clause0612

__all__ = [
    "ClauseProtocol",
    "ClauseRegistry",
    "registry",
    "Article9Clause",
    "Iso42001Clause0612",
]
