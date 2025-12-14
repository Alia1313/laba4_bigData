from dataclasses import dataclass

@dataclass
class Word:
    id: int
    word: str
    count: int

@dataclass
class Document:
    id: int
    domain: str

@dataclass
class PostingList:
    id: int
    doc_id: int
    word_id: int
    tf: float

@dataclass
class Links:
    id: int
    doc_id_from: int
    doc_id_to: int     
