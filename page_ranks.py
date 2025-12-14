from abc import ABC, abstractmethod
from graphframes import GraphFrame
from pyspark.sql import SparkSession
from data.repository import build_repository
import sqlite3

class PageRankCalculator(ABC):
    def __init__(self, config):
        self.pageranks = {}
        self.dbPath = config.get("Database", "path")
        self.damping_factor = float(config.get("Algo", "damping_factor"))
        self.num_iters = int(config.get("Algo", "num_iters"))
        self.repository = build_repository(config)
        self.repository.connect_to_db()
    
    def run(self):
        self.calculate()
        self.save_to_db()

    @abstractmethod
    def calculate(self):
        ...

    def save_to_db(self):
        conn = sqlite3.connect(self.dbPath)
        cursor = conn.cursor()
        for doc_id, pagerank in self.pageranks.items():
            cursor.execute("""
                UPDATE docs SET page_rank = ? WHERE id = ?
            """, (pagerank, doc_id))
        conn.commit()

class PregelPageRank(PageRankCalculator):
    def calculate(self):
        spark = SparkSession.builder \
            .config("spark.jars.packages", "graphframes:graphframes:0.8.2-spark3.2-s_2.12") \
            .getOrCreate()
        self.repository.connect_to_db()
        docs = self.repository.get_all_docs()
        docs_ids = []
        for doc in docs:
            docs_ids.append((doc.id, ))
        vertices = spark.createDataFrame(docs_ids, ["id"])
        all_links = self.repository.get_all_links()
        edges = spark.createDataFrame(all_links, ["src", "dst"])
        graph = GraphFrame(vertices, edges)
        results = graph.pageRank(resetProbability=(1 - self.damping_factor), maxIter=self.num_iters)
        rows = results.vertices.select("id", "pagerank").collect()
        for row in rows:
            self.pageranks[row["id"]] = row["pagerank"] / len(docs)

class MapReducePageRank(PageRankCalculator):
    def __init__(self, config):
        super().__init__(config)
        self.docs = self.repository.get_all_docs()
        for doc in self.docs:
            self.pageranks[doc.id] = 1 / len(self.docs)
        self.links = self.repository.get_all_links()
        self.out_links_counts = dict()
        for link in self.links:
            if link[0] in self.out_links_counts:
                self.out_links_counts[link[0]] += 1
            else:
                self.out_links_counts[link[0]] = 1
            
    def calculate(self):
        for i in range(self.num_iters):
            map_res = self.map(self.links)
            shuffle_res = self.shuffle(map_res)
            self.pageranks = self.reduce(shuffle_res)
        total = sum(self.pageranks.values())
        for pagerank_key in self.pageranks:
            self.pageranks[pagerank_key] /= total

    def map(self, links):
        for link in links:
            yield (link[1], self.pageranks[link[0]] / self.out_links_counts[link[0]])

    def shuffle(self, map_res):
        res = {}
        for link, value in map_res:
            if link in res:
                res[link].append(value)
            else:
                res[link] = [value]
        return res

    def reduce(self, shuffle_res):
        res = {}
        for link, valueArr in shuffle_res.items():
            res[link] = (1 - self.damping_factor) / len(self.docs) + self.damping_factor * sum(valueArr)
        return res
