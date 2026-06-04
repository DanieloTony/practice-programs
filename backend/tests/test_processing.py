import pytest
from app.services.chunker import RecursiveTextSplitter
from app.services.text_extractor import TextExtractor
import os

def test_recursive_text_splitter():
    splitter = RecursiveTextSplitter(chunk_size=15, chunk_overlap=2)
    text = "Hello world. This is a test. How are you?"
    chunks = splitter.split_text(text)

    assert len(chunks) > 1
    assert chunks[0] == "Hello world."

def test_text_extractor_txt(tmp_path):
    test_file = tmp_path / "test.txt"
    test_file.write_text("This is test text.")

    text = TextExtractor.extract_text(str(test_file), "txt")
    assert text == "This is test text."
