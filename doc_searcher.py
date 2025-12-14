from abc import ABC, abstractmethod
from data.repository import build_repository
import math
from word_cleaner import WordCleaner

class DocSearcher(ABC):
    def __init__(self, config):
        self.repository = build_repository(config)
        self.word_cleaner = WordCleaner()
    
    def search(self, query):
        self.repository.connect_to_db()
        relevances = self.calculate_relevances(query)
        relevances = dict(sorted(relevances.items(), key=lambda x: -x[1]))
        result = []
        for domain, score in relevances.items():
            if score > 0:
                result.append(domain)
        return result

    @abstractmethod
    def calculate_relevances(self, query):
        ...

class DocAtTimeSearcher(DocSearcher):
    def calculate_relevances(self, query):
        docs = self.repository.get_all_docs()
        terms = query.split()
        relevances = {}
        for doc in docs:
            doc_relevacnce = 0
            for term in terms:
                term = self.word_cleaner.clean(term)
                dbTerm = self.repository.get_word(term)
                if dbTerm.id == 0:
                    continue
                idf = math.log(len(docs) / dbTerm.count)
                doc_relevacnce += self.repository.get_word_tf(dbTerm.id, doc.id) * idf
            relevances[doc.domain] = self.repository.get_page_rank(doc.id) * doc_relevacnce
        return relevances
    
class TermAtTimeSearcher(DocSearcher):
    def calculate_relevances(self, query):
        docs = self.repository.get_all_docs()
        terms = query.split()
        relevances = {}
        for term in terms:
            dbTerm = self.repository.get_word(self.word_cleaner.clean(term))
            if dbTerm.id != 0:
                for doc in docs:
                    idf = math.log(len(docs) / dbTerm.count)
                    tf = self.repository.get_word_tf(dbTerm.id, doc.id)
                    if doc.domain in relevances:
                        relevances[doc.domain] += tf * idf
                    else:
                        relevances[doc.domain] = tf * idf
        for doc in docs:
            if doc.domain in relevances:
                relevances[doc.domain] *= self.repository.get_page_rank(doc.id)
        return relevances
