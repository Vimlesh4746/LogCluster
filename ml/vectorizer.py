from sklearn.feature_extraction.text import TfidfVectorizer


def build_tfidf(texts, max_features=5000, ngram_range=(1, 2)):
    """TF-IDF on processed messages. Returns a SciPy sparse matrix (never densified)."""
    vec = TfidfVectorizer(max_features=max_features, ngram_range=ngram_range, sublinear_tf=True)
    return vec.fit_transform(texts), vec
