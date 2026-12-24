"""Shared helper: run the summary with a given documents.md."""
from tests import test_v041


def run_docs(inputs, documents):
    old, test_v041.DOCS = test_v041.DOCS, documents
    try:
        return test_v041.run(inputs)
    finally:
        test_v041.DOCS = old
