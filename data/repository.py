from abc import ABC, abstractmethod
from data.models import Word, Document
from typing import List, Tuple
import sqlite3

class Repository(ABC):
    @abstractmethod
    def get_all_docs(self) -> List[Document]:
        ...

    @abstractmethod
    def get_word(self, word: str) -> Word:
        ...

    @abstractmethod
    def get_word_tf(self, word_id: int, doc_id: int) -> float:
        ...

    @abstractmethod
    def get_all_links(self) -> List[Tuple[int, int]]:
        ...

    @abstractmethod
    def get_page_rank(self, doc_id: int) -> float:
        ...


class SQLiteRepositrory(Repository):
    def __init__(self, dbPath):
        self.dbPath = dbPath

    def connect_to_db(self):
        self.conn = sqlite3.connect(self.dbPath)
        self.cursor = self.conn.cursor()

    def get_all_docs(self):
        self.cursor.execute("""
            SELECT id, domain FROM docs                 
        """)
        docs = []
        for row in self.cursor.fetchall():
            docs.append(Document(row[0], row[1]))
        return docs

    def get_word(self, word):
        self.cursor.execute("""
            SELECT * FROM words WHERE word = ?                 
        """, (word, ))
        for row in self.cursor.fetchall():
            return Word(row[0], row[1], row[2])
        return Word(0, "", 0)
    
    def get_word_tf(self, word_id, doc_id):
        self.cursor.execute("""
            SELECT tf FROM posting_list WHERE word_id = ? AND doc_id = ?
        """, (word_id, doc_id))
        for row in self.cursor.fetchall():
            return row[0]
        return 0
    
    def get_all_links(self):
        self.cursor.execute("""
            SELECT doc_id_from, doc_id_to FROM links
        """)
        result = []
        for row in self.cursor.fetchall():
            result.append((row[0], row[1]))
        return result
    
    def get_page_rank(self, doc_id):
        self.cursor.execute("""
            SELECT page_rank FROM docs WHERE id = ?
        """, (doc_id,))
        for row in self.cursor.fetchall():
            return row[0]
        return 0

def build_repository(config):
    if config.get("Database", "path"):
        return SQLiteRepositrory(config.get("Database", "path"))
    else:
        raise RuntimeError("Incorrect repository")
