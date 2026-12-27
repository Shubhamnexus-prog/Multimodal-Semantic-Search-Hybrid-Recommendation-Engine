
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

PROJECT_ROOT = Path(__file__).resolve().parents[3]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DATASET_PATH = PROJECT_ROOT / "data" / "processed" / "amazon_products.csv"


def clean_text(value):
    if value is None:
        return ""

    if isinstance(value, list):
        return " ".join(str(item) for item in value)

    return str(value)


def safe_number(value, default=0.0):
    try:
        number = float(value)
        return number if np.isfinite(number) else default
    except (TypeError, ValueError):
        return default


class RecommendationService:
    def __init__(self):
        self.df = None
        self.products = []
        self.product_index = {}
        self.vectorizer = None
        self.product_matrix = None

        self.load_products()

    def load_products(self):
        if not DATASET_PATH.exists():
            raise FileNotFoundError(
                f"Processed dataset not found: {DATASET_PATH}"
            )

        self.df = pd.read_csv(DATASET_PATH).fillna("")

        text_columns = [
            "title",
            "description",
            "features",
            "category_path",
            "brand",
            "search_text"
        ]

        for column in text_columns:
            if column not in self.df.columns:
                self.df[column] = ""

        self.df["product_id"] = self.df["product_id"].astype(str)

        self.products = self.df.to_dict(orient="records")

        for index, product in enumerate(self.products):
            self.product_index[str(product["product_id"])] = index

        combined_text = []

        for product in self.products:
            text = " ".join([
                clean_text(product.get("title")),
                clean_text(product.get("description")),
                clean_text(product.get("features")),
                clean_text(product.get("category_path")),
                clean_text(product.get("brand")),
                clean_text(product.get("search_text"))
            ])
            combined_text.append(text)

        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            max_features=30000,
            sublinear_tf=True
        )

        self.product_matrix = self.vectorizer.fit_transform(combined_text)

        print(
            f"Recommendation engine loaded: {len(self.products)} products"
        )

    def get_product(self, product_id):
        index = self.product_index.get(str(product_id))

        if index is None:
            return None

        return self.products[index]

    def get_products_by_ids(self, product_ids):
        result = []

        for product_id in product_ids:
            product = self.get_product(product_id)

            if product:
                result.append(product)

        return result

    def _similarity_scores(self, source_index):
        source_vector = self.product_matrix[source_index]
        scores = cosine_similarity(
            source_vector,
            self.product_matrix
        ).flatten()

        return scores

    def _build_recommendation(self, product, score, reasons):
        return {
            **product,
            "recommendation_score": round(float(score), 4),
            "recommendation_reasons": reasons
        }

    def recommend_for_product(self, product_id, top_k=8):
        source_index = self.product_index.get(str(product_id))

        if source_index is None:
            return []

        source = self.products[source_index]
        similarities = self._similarity_scores(source_index)

        source_category = clean_text(
            source.get("category_path")
        ).lower()

        source_brand = clean_text(
            source.get("brand")
        ).lower()

        source_price = safe_number(source.get("price_inr"))

        candidates = []

        for index, product in enumerate(self.products):
            if index == source_index:
                continue

            text_score = float(similarities[index])

            category = clean_text(
                product.get("category_path")
            ).lower()

            brand = clean_text(
                product.get("brand")
            ).lower()

            category_score = float(
                bool(source_category and category == source_category)
            )

            brand_score = float(
                bool(source_brand and brand == source_brand)
            )

            rating = safe_number(product.get("rating"))
            rating_score = min(rating / 5.0, 1.0)

            candidate_price = safe_number(product.get("price_inr"))

            if source_price > 0 and candidate_price > 0:
                price_score = 1.0 - min(
                    abs(source_price - candidate_price) /
                    max(source_price, candidate_price),
                    1.0
                )
            else:
                price_score = 0.0

            final_score = (
                0.55 * text_score
                + 0.20 * category_score
                + 0.10 * brand_score
                + 0.10 * rating_score
                + 0.05 * price_score
            )

            reasons = []

            if text_score >= 0.15:
                reasons.append("Similar product content")

            if category_score:
                reasons.append("Same category")

            if brand_score:
                reasons.append("Same brand")

            if rating_score >= 0.8:
                reasons.append("Strong customer rating")

            candidates.append(
                self._build_recommendation(
                    product,
                    final_score,
                    reasons
                )
            )

        candidates.sort(
            key=lambda item: item["recommendation_score"],
            reverse=True
        )

        return candidates[:top_k]

    def recommend_for_user(self, visitor_id, activity, top_k=10):
        if not activity:
            return self.popular_products(top_k)

        recent_searches = [
            event.get("query", "")
            for event in activity
            if event.get("event_type") == "search"
            and event.get("query")
        ]

        viewed_ids = [
            str(event.get("product_id"))
            for event in activity
            if event.get("event_type") == "product_view"
            and event.get("product_id")
        ]

        saved_ids = [
            str(event.get("product_id"))
            for event in activity
            if event.get("event_type") == "wishlist_add"
            and event.get("product_id")
        ]

        profile_query = " ".join(recent_searches[:15]).strip()

        query_scores = np.zeros(len(self.products))

        if profile_query:
            query_vector = self.vectorizer.transform([profile_query])
            query_scores = cosine_similarity(
                query_vector,
                self.product_matrix
            ).flatten()

        viewed_scores = np.zeros(len(self.products))
        valid_view_indices = [
            self.product_index[product_id]
            for product_id in viewed_ids
            if product_id in self.product_index
        ]

        if valid_view_indices:
            viewed_matrix = self.product_matrix[valid_view_indices]
            viewed_scores = np.asarray(
                cosine_similarity(
                    viewed_matrix,
                    self.product_matrix
                ).mean(axis=0)
            ).flatten()

        saved_scores = np.zeros(len(self.products))
        valid_saved_indices = [
            self.product_index[product_id]
            for product_id in saved_ids
            if product_id in self.product_index
        ]

        if valid_saved_indices:
            saved_matrix = self.product_matrix[valid_saved_indices]
            saved_scores = np.asarray(
                cosine_similarity(
                    saved_matrix,
                    self.product_matrix
                ).mean(axis=0)
            ).flatten()

        excluded_ids = set(viewed_ids + saved_ids)

        candidates = []

        for index, product in enumerate(self.products):
            product_id = str(product.get("product_id"))

            if product_id in excluded_ids:
                continue

            rating = safe_number(product.get("rating"))
            rating_score = min(rating / 5.0, 1.0)

            final_score = (
                0.45 * float(query_scores[index])
                + 0.35 * float(viewed_scores[index])
                + 0.15 * float(saved_scores[index])
                + 0.05 * rating_score
            )

            reasons = []

            if query_scores[index] > 0.05:
                reasons.append("Based on your searches")

            if viewed_scores[index] > 0.05:
                reasons.append("Similar to products you viewed")

            if saved_scores[index] > 0.05:
                reasons.append("Related to your wishlist")

            if not reasons:
                reasons.append("Popular product suggestion")

            candidates.append(
                self._build_recommendation(
                    product,
                    final_score,
                    reasons
                )
            )

        candidates.sort(
            key=lambda item: item["recommendation_score"],
            reverse=True
        )

        return candidates[:top_k]

    def popular_products(self, top_k=10):
        candidates = []

        for product in self.products:
            rating = safe_number(product.get("rating"))
            rating_count = safe_number(product.get("rating_count"))

            popularity = (
                (rating / 5.0) * np.log1p(rating_count)
                if rating > 0 and rating_count > 0
                else 0
            )

            candidates.append(
                self._build_recommendation(
                    product,
                    popularity,
                    ["Popular product based on rating and review volume"]
                )
            )

        candidates.sort(
            key=lambda item: item["recommendation_score"],
            reverse=True
        )

        return candidates[:top_k]


recommendation_service = None


def get_recommendation_service():
    global recommendation_service

    if recommendation_service is None:
        recommendation_service = RecommendationService()

    return recommendation_service
