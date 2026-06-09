import re
from typing import List

class RecursiveTextSplitter:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split_text(self, text: str) -> List[str]:
        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + self.chunk_size
            if end >= text_length:
                chunks.append(text[start:text_length])
                break

            break_point = end
            for separator in ['\n\n', '\n', '. ', ' ']:
                sep_index = text.rfind(separator, start, end)
                if sep_index != -1 and sep_index > start + (self.chunk_size // 2):
                    break_point = sep_index + len(separator)
                    break

            chunks.append(text[start:break_point].strip())
            start = break_point - self.chunk_overlap
            if start < 0:
                start = 0
            if break_point <= start:
                start = break_point
        return chunks
