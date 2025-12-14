from bs4 import BeautifulSoup
import sqlite3
import glob
from word_cleaner import WordCleaner
import os

class DataPreparer:
    def __init__(self, dbPath, docsPath):
        self.conn = sqlite3.connect(dbPath)
        self.cursor = self.conn.cursor()
        self.html_paths = glob.glob(docsPath)
        self.docs_ids = {}
        self.words_ids = {}
        self.word_cleaner = WordCleaner()

    def prepare_data(self):
        self.prepare_db()
        for html_path in self.html_paths:  
            self.add_doc_to_db(self.get_html_name(html_path))
        for html_path in self.html_paths:
            with open(html_path, 'r') as file: 
                soup = BeautifulSoup(file.read(), 'html.parser')
                html_name = self.get_html_name(html_path)
                words = self.get_words_from_html(soup)
                self.process_doc_words(html_name, words)
                links = self.get_links_from_html(soup)
                self.process_doc_links(html_name, links)
        self.conn.commit()

    def prepare_db(self):
        self.cursor.execute("""
            DROP TABLE IF EXISTS words;
        """)
        self.cursor.execute("""
            DROP TABLE IF EXISTS docs;
        """)
        self.cursor.execute("""
            DROP TABLE IF EXISTS posting_list;
        """)
        self.cursor.execute("""
            DROP TABLE IF EXISTS links;
        """)
        self.cursor.execute("""
            CREATE TABLE words (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                word TEXT UNIQUE,
                count INTEGER
            );
        """)
        self.cursor.execute("""
            CREATE TABLE docs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domain TEXT UNIQUE,
                page_rank REAL
            );
        """)
        self.cursor.execute("""
            CREATE TABLE posting_list (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id INTEGER,
                word_id INTEGER,
                tf REAL
            );
        """)
        self.cursor.execute("""
            CREATE TABLE links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id_from INTEGER,
                doc_id_to INTEGER
            );
        """)

    def add_doc_to_db(self, domain):
        self.cursor.execute("""
            INSERT INTO docs (domain) VALUES (?)
        """, (domain,))
        self.docs_ids[domain] = self.cursor.lastrowid

    def get_html_name(self, html_path):
        html_name = os.path.basename(html_path)
        return html_name.replace(".html", "")
    
    def get_words_from_html(self, soup):
        for element in soup(["script", "style"]):
            element.decompose()
        words = []
        for text in soup.stripped_strings:
            words.extend([word.strip('.,!?;:()[]{}"\'') for word in text.split()])
        words = [self.word_cleaner.clean(word) for word in words]
        words = [word for word in words if word]
        return words
    
    def process_doc_words(self, doc_name, words):
        unique_words = set(words)
        word_counts = {}
        for unique_word in unique_words:
            word_counts[unique_word] = len(list(filter(lambda x: x == unique_word, words)))
            self.add_word_to_db(unique_word)
            cur_tf = word_counts[unique_word] / len(words) 
            self.add_word_to_posting_list(unique_word, cur_tf, doc_name)

    def add_word_to_db(self, word):
        self.cursor.execute("""
            INSERT INTO words (word, count)
            VALUES (?, 1)
            ON CONFLICT (word) DO UPDATE SET count = count + 1;
        """, (word,))
        if word not in self.words_ids:
            self.words_ids[word] = self.cursor.lastrowid
            

    def add_word_to_posting_list(self, word, tf, doc_name):
        self.cursor.execute("""
            INSERT INTO posting_list (doc_id, word_id, tf)
            VALUES (?,?,?)
        """, (self.docs_ids[doc_name], self.words_ids[word], tf))

    def get_links_from_html(self, soup):
        links = []
        for link in soup.find_all('a', href=True):
            href = link['href']
            if "http" in href and "xn--" not in href:
                href = href.replace("http://", "")
                href = href.replace("https://", "")
                if "/" in href:
                    href = href[0:href.find("/")]
                if "%" not in href:
                    links.append(href)
        return links

    def process_doc_links(self, doc_name, links):
        for link in links:
            if link in self.docs_ids:
                self.add_link_to_db(doc_name, link)

    def add_link_to_db(self, doc_from, doc_to):
        self.cursor.execute("""
            INSERT INTO links (doc_id_from, doc_id_to)
            VALUES (?,?)            
        """, (self.docs_ids[doc_from], self.docs_ids[doc_to]))
