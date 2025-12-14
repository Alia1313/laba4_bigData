import re
import string
from nltk.stem import PorterStemmer, SnowballStemmer
from nltk.stem import WordNetLemmatizer
import pymorphy3
from nltk.tokenize import word_tokenize
import nltk


class WordCleaner:
    def __init__(self):
        self.morph_analyzer = pymorphy3.MorphAnalyzer()
        self.lemmatizer = WordNetLemmatizer()
        self.word_pattern = re.compile(r'^\w+$', re.UNICODE)

    def is_valid_word(self, word):
        return bool(self.word_pattern.match(word)) and not word.isdigit()
    
    def detect_language(self, word):
        if re.match(r'^[а-яА-ЯёЁ]+$', word):
            return 'ru'
        else:
            return 'en'

    def clean(self, word):
        word = word.lower()
        if str(word).isdigit():
            return word
        if not self.is_valid_word(word):
            return
        word = word.strip(string.punctuation)
        lang = self.detect_language(word)
        if lang == 'ru':
            lemma = self.morph_analyzer.parse(word)[0].normal_form
        else:
            lemma = self.lemmatizer.lemmatize(word)
        
        return lemma