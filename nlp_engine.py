"""
nlp_engine.py
--------------
Lightweight NLP engine for the AI Interview Assistant.

Implements, from first principles (no heavyweight external NLP libraries
required at runtime):
    1. Text preprocessing (tokenization, stopword removal, normalization)
    2. TF-IDF vectorization
    3. Cosine similarity for semantic-relevance scoring against a model answer
    4. Keyword coverage scoring
    5. Filler-word / hedging detection
    6. Fluency & structure heuristics (length, sentence variety)
    7. Aggregate scoring + qualitative feedback generation

This keeps the project dependency-light (pure Python + numpy) while still
demonstrating real NLP/IR concepts for a portfolio project.
"""

import re
import math
from collections import Counter
import numpy as np

STOPWORDS = set("""
a an the is are was were be been being am do does did doing have has had
having i you he she it we they me him her us them my your his its our their
this that these those to of in on at for with as by from up down out over
under again further then once here there when where why how all any both
each few more most other some such no nor not only own same so than too very
can will just should now and or but if because until while about above below
between into through during before after
""".split())

FILLER_WORDS = {
    "um", "uh", "like", "basically", "actually", "literally", "you know",
    "sort of", "kind of", "i mean", "well", "so yeah", "stuff", "things",
    "maybe", "probably", "i guess", "i think"
}


def tokenize(text: str):
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    tokens = text.split()
    return tokens


def remove_stopwords(tokens):
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


def sentence_split(text: str):
    sentences = re.split(r'[.!?]+', text)
    return [s.strip() for s in sentences if s.strip()]


class TfidfVectorizer:
    """Minimal TF-IDF vectorizer built on two documents: the candidate's
    answer and the reference model answer. Sufficient for pairwise
    similarity scoring without needing sklearn."""

    def __init__(self):
        self.vocab = {}

    def fit_transform(self, docs):
        tokenized_docs = [remove_stopwords(tokenize(d)) for d in docs]

        vocab = sorted(set(tok for doc in tokenized_docs for tok in doc))
        self.vocab = {word: i for i, word in enumerate(vocab)}
        n_docs = len(docs)
        n_vocab = len(vocab)

        tf = np.zeros((n_docs, n_vocab))
        for i, doc in enumerate(tokenized_docs):
            counts = Counter(doc)
            total = max(len(doc), 1)
            for word, c in counts.items():
                tf[i, self.vocab[word]] = c / total

        df = np.count_nonzero(tf > 0, axis=0)
        idf = np.log((1 + n_docs) / (1 + df)) + 1

        tfidf = tf * idf
        return tfidf


def cosine_similarity(vec_a, vec_b):
    dot = np.dot(vec_a, vec_b)
    norm_a = np.linalg.norm(vec_a)
    norm_b = np.linalg.norm(vec_b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(dot / (norm_a * norm_b))


def semantic_similarity_score(answer: str, model_answer: str) -> float:
    """Returns 0-100 semantic relevance score via TF-IDF cosine similarity."""
    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform([answer, model_answer])
    if tfidf_matrix.shape[1] == 0:
        return 0.0
    sim = cosine_similarity(tfidf_matrix[0], tfidf_matrix[1])
    return round(min(sim, 1.0) * 100, 1)


def keyword_coverage_score(answer: str, keywords: list) -> dict:
    """Checks which expected concept-keywords appear (allowing partial /
    stem-like substring matches) in the candidate's answer."""
    answer_lower = answer.lower()
    matched = []
    missed = []
    for kw in keywords:
        kw_lower = kw.lower()
        if kw_lower in answer_lower:
            matched.append(kw)
        else:
            # Loose match: check if most significant words of a multi-word
            # keyword appear individually.
            parts = [p for p in kw_lower.split() if p not in STOPWORDS]
            if parts and all(p in answer_lower for p in parts):
                matched.append(kw)
            else:
                missed.append(kw)

    coverage_pct = round((len(matched) / len(keywords)) * 100, 1) if keywords else 0.0
    return {"matched": matched, "missed": missed, "coverage_pct": coverage_pct}


def filler_word_analysis(answer: str) -> dict:
    text = answer.lower()
    found = Counter()
    for phrase in FILLER_WORDS:
        count = text.count(phrase)
        if count:
            found[phrase] = count
    total_words = max(len(tokenize(answer)), 1)
    filler_ratio = round((sum(found.values()) / total_words) * 100, 1)
    return {"filler_counts": dict(found), "filler_ratio_pct": filler_ratio}


def structure_analysis(answer: str) -> dict:
    sentences = sentence_split(answer)
    words = tokenize(answer)
    word_count = len(words)
    sentence_count = len(sentences)
    avg_sentence_len = round(word_count / sentence_count, 1) if sentence_count else 0

    if word_count < 15:
        length_verdict = "too_short"
    elif word_count > 220:
        length_verdict = "too_long"
    else:
        length_verdict = "good"

    return {
        "word_count": word_count,
        "sentence_count": sentence_count,
        "avg_sentence_length": avg_sentence_len,
        "length_verdict": length_verdict,
    }


def compute_overall_score(semantic_score, coverage_pct, filler_ratio, length_verdict):
    """Weighted composite score (0-100)."""
    score = 0.55 * semantic_score + 0.35 * coverage_pct
    filler_penalty = min(filler_ratio * 1.5, 15)
    score -= filler_penalty
    if length_verdict == "too_short":
        score -= 15
    elif length_verdict == "too_long":
        score -= 5
    return round(max(0, min(100, score)), 1)


def generate_feedback(question: str, answer: str, model_answer: str, keywords: list) -> dict:
    """Runs the full analysis pipeline and returns a structured feedback report."""
    semantic_score = semantic_similarity_score(answer, model_answer)
    keyword_result = keyword_coverage_score(answer, keywords)
    filler_result = filler_word_analysis(answer)
    structure_result = structure_analysis(answer)

    overall = compute_overall_score(
        semantic_score,
        keyword_result["coverage_pct"],
        filler_result["filler_ratio_pct"],
        structure_result["length_verdict"],
    )

    tips = []
    if structure_result["length_verdict"] == "too_short":
        tips.append("Your answer is quite brief — try expanding with a concrete example or more technical depth.")
    elif structure_result["length_verdict"] == "too_long":
        tips.append("Your answer runs long — practice tightening it to the most relevant points for a concise, confident delivery.")

    if keyword_result["missed"]:
        preview = ", ".join(keyword_result["missed"][:4])
        tips.append(f"Consider mentioning key concepts you missed, such as: {preview}.")

    if filler_result["filler_ratio_pct"] > 3:
        tips.append("Reduce filler words/hedging phrases (e.g. 'um', 'like', 'I think') to sound more confident.")

    if semantic_score < 40:
        tips.append("Your answer's core content diverges from what strong answers typically cover — revisit the topic fundamentals.")
    elif semantic_score >= 75:
        tips.append("Great alignment with the core concepts expected for this question.")

    if not tips:
        tips.append("Solid, well-structured answer — keep practicing to build consistency under time pressure.")

    if overall >= 80:
        verdict = "Excellent"
    elif overall >= 60:
        verdict = "Good"
    elif overall >= 40:
        verdict = "Needs Improvement"
    else:
        verdict = "Weak"

    return {
        "overall_score": overall,
        "verdict": verdict,
        "semantic_score": semantic_score,
        "keyword_coverage": keyword_result,
        "filler_analysis": filler_result,
        "structure": structure_result,
        "tips": tips,
    }
