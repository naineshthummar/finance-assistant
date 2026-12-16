"""Compatibility entry point for the archived PDF service and selector benchmark."""
from archive.app import app, retrieve, select_evidence, terms

__all__ = ["app", "retrieve", "select_evidence", "terms"]
