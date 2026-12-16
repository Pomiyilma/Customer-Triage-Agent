from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import FeatureUnion

from rules import INTENT_EXAMPLES


class SemanticIntentClassifier:
    """Offline TF-IDF + cosine similarity classifier using word and character n-grams."""

    def __init__(self, examples_by_category: dict[str, list[str]]) -> None:
        self._labels: list[str] = []
        corpus: list[str] = []
        for category, phrases in examples_by_category.items():
            for phrase in phrases:
                self._labels.append(category)
                corpus.append(phrase.lower())

        # Word n-grams capture phrasing; char_wb n-grams tolerate typos and word stems.
        self._vectorizer = FeatureUnion(
            [
                ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
                ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))),
            ]
        )
        self._matrix = self._vectorizer.fit_transform(corpus)
        self._categories = list(examples_by_category.keys())

    def score(self, text: str) -> dict[str, float]:
        """Return max cosine similarity [0.0, 1.0] per category for the given text."""
        if not text or not text.strip():
            return {cat: 0.0 for cat in self._categories}

        query_vec = self._vectorizer.transform([text.lower()])
        sims = cosine_similarity(query_vec, self._matrix)[0]

        best_per_cat = {cat: 0.0 for cat in self._categories}
        for label, sim in zip(self._labels, sims):
            val = float(sim)
            if val > best_per_cat[label]:
                best_per_cat[label] = val

        return {cat: round(score, 3) for cat, score in best_per_cat.items()}


_CLASSIFIER = SemanticIntentClassifier(INTENT_EXAMPLES)


def semantic_scores(text: str) -> dict[str, float]:
    """Compute offline TF-IDF cosine similarity scores per category."""
    return _CLASSIFIER.score(text)
