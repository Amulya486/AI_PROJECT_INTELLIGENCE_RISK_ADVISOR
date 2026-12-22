"""MILESTONE 1 - Task 4: RAG Pipeline (chunking, embeddings, vector store).

1. Chunking   - each document section is cut into small pieces (chunks) of at most ~80 words.
                Chunks never mix two sections, so every chunk knows where it came from.
2. Embeddings - every chunk is turned into a vector of numbers with TF-IDF
                (words that are frequent in this chunk but rare elsewhere get higher numbers).
3. Vector store - all vectors are kept in one matrix and saved to disk.
4. Search     - a question is turned into a vector the same way; the chunks with the highest
                cosine similarity to it are returned, together with their source.

MILESTONE 4 - Task 2: Incremental document upload (KnowledgeBase.add_documents)
   New meeting notes / progress updates are added to the existing knowledge base:
   - only the new files are read and chunked; the chunks of all other files are kept,
   - a file with the same name as an existing one replaces it (e.g. an updated tasks.csv),
   - the embeddings are then refreshed for all chunks (TF-IDF weights depend on every chunk, so
     this keeps search results correct) and every update is written to the history.
"""

import json
import os
import pickle
from dataclasses import asdict, dataclass
from datetime import datetime

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from src.ingestion import Document, Section


@dataclass
class Chunk:
    chunk_id: int
    doc_name: str
    doc_type: str
    section: str
    text: str

    def source(self):
        return f"{self.doc_name} > {self.section}"


def chunk_documents(documents, max_words=80):
    """Split every section into chunks of whole lines, at most `max_words` words each."""
    chunks = []
    for doc in documents:
        for sec in doc.sections:
            current, count = [], 0
            for line in sec.text.splitlines():
                words = len(line.split())
                if current and count + words > max_words:
                    chunks.append(Chunk(len(chunks), doc.name, doc.doc_type, sec.heading, "\n".join(current)))
                    current, count = [], 0
                current.append(line)
                count += words
            if current:
                chunks.append(Chunk(len(chunks), doc.name, doc.doc_type, sec.heading, "\n".join(current)))
    return chunks


class KnowledgeBase:
    """Documents + chunks + embeddings, saved in one folder."""

    def __init__(self, documents, chunks, vectorizer, vectors, history=None):
        self.documents = documents
        self.chunks = chunks
        self.vectorizer = vectorizer
        self.vectors = vectors
        self.history = history or []          # one entry per upload (Milestone 4)

    # ------------------------------------------------------------ build
    @staticmethod
    def _embed(chunks):
        texts = [f"{c.section} {c.text}" for c in chunks]          # section name helps search
        vectorizer = TfidfVectorizer(stop_words="english")
        vectors = vectorizer.fit_transform(texts).toarray()        # one row (embedding) per chunk
        vectors = vectors / (np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-9)
        return vectorizer, vectors

    @classmethod
    def build(cls, documents):
        if not documents:
            raise ValueError("No PDF, DOCX, CSV or TXT files found in that folder.")
        chunks = chunk_documents(documents)
        vectorizer, vectors = cls._embed(chunks)
        kb = cls(documents, chunks, vectorizer, vectors)
        kb._log("Project created", [d.name for d in documents], [], len(chunks), 0)
        return kb

    # ------------------------------------------------------------ Milestone 4: incremental upload
    def add_documents(self, new_documents):
        """Add new documents (or newer versions of existing ones) without rebuilding the others.
        Returns a summary: which files were added / replaced and how many chunks changed."""
        if not new_documents:
            raise ValueError("No PDF, DOCX, CSV or TXT files to add.")
        names = {d.name for d in new_documents}
        replaced = [d.name for d in self.documents if d.name in names]
        added = [d.name for d in new_documents if d.name not in replaced]
        removed_chunks = sum(c.doc_name in names for c in self.chunks)
        kept_docs = [d for d in self.documents if d.name not in names]
        kept_chunks = [c for c in self.chunks if c.doc_name not in names]
        new_chunks = chunk_documents(new_documents)                # only the new files are chunked
        chunks = kept_chunks + new_chunks
        for i, c in enumerate(chunks):                             # keep ids 0..n-1
            c.chunk_id = i
        self.documents, self.chunks = kept_docs + list(new_documents), chunks
        self.vectorizer, self.vectors = self._embed(chunks)       # refresh the embeddings
        return self._log("Documents added", added, replaced, len(new_chunks), removed_chunks)

    def _log(self, action, added, replaced, new_chunks, removed_chunks):
        entry = {"time": datetime.now().strftime("%d %b %Y, %I:%M %p"), "action": action,
                 "added": added, "replaced": replaced, "new_chunks": new_chunks,
                 "removed_chunks": removed_chunks, "total_documents": len(self.documents),
                 "total_chunks": len(self.chunks)}
        self.history.append(entry)
        return entry

    # ------------------------------------------------------------ search
    def search(self, question, k=5):
        """Return the k most similar chunks as (chunk, score) pairs."""
        q = self.vectorizer.transform([question]).toarray()[0]
        q = q / (np.linalg.norm(q) + 1e-9)
        scores = self.vectors @ q                                  # cosine similarity
        best = np.argsort(-scores)[:k]
        return [(self.chunks[i], float(scores[i])) for i in best if scores[i] > 0]

    def task_rows(self):
        """All rows from task-list CSV files (each row also remembers its file name in '_file')."""
        return [{**r, "_file": d.name} for d in self.documents for r in d.rows]

    # ------------------------------------------------------------ save / load
    def save(self, folder):
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "documents.json"), "w") as f:
            json.dump([{**asdict(d)} for d in self.documents], f, indent=2)
        with open(os.path.join(folder, "chunks.json"), "w") as f:
            json.dump([asdict(c) for c in self.chunks], f, indent=2)
        np.save(os.path.join(folder, "vectors.npy"), self.vectors)
        with open(os.path.join(folder, "vectorizer.pkl"), "wb") as f:
            pickle.dump(self.vectorizer, f)
        with open(os.path.join(folder, "history.json"), "w") as f:
            json.dump(self.history, f, indent=2)

    @classmethod
    def load(cls, folder):
        if not os.path.exists(os.path.join(folder, "chunks.json")):
            raise FileNotFoundError("No knowledge base found. Run:  python main.py build <folder>")
        with open(os.path.join(folder, "documents.json")) as f:
            documents = [Document(d["name"], d["file_type"], d["doc_type"],
                                  [Section(**s) for s in d["sections"]], d["rows"]) for d in json.load(f)]
        with open(os.path.join(folder, "chunks.json")) as f:
            chunks = [Chunk(**c) for c in json.load(f)]
        vectors = np.load(os.path.join(folder, "vectors.npy"))
        with open(os.path.join(folder, "vectorizer.pkl"), "rb") as f:
            vectorizer = pickle.load(f)
        history = []
        if os.path.exists(os.path.join(folder, "history.json")):
            with open(os.path.join(folder, "history.json")) as f:
                history = json.load(f)
        return cls(documents, chunks, vectorizer, vectors, history)
