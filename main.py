import configparser
from data.prepare_data import DataPreparer
from doc_searcher import TermAtTimeSearcher, DocAtTimeSearcher
from page_ranks import PregelPageRank, MapReducePageRank
import sys

if __name__ == "__main__":
    config = configparser.ConfigParser()
    config.read(sys.argv[1])
    dataPreparer = DataPreparer(config.get('Database', 'path'), config.get('Docs', 'path'))
    dataPreparer.prepare_data()

    if config.get('Algo', 'search') == 'term':
        searcher = TermAtTimeSearcher(config)
    else:
        searcher = DocAtTimeSearcher(config)
    
    if config.get("Algo", "page_rank") == "pregel ":
        pageRankCalculator = PregelPageRank(config)
    else:
        pageRankCalculator = MapReducePageRank(config)

    pageRankCalculator.run()
    

    while True:
        print('Введите запрос:')
        query = input()
        results = searcher.search(query)
        print('Результат по запросу:', results)
