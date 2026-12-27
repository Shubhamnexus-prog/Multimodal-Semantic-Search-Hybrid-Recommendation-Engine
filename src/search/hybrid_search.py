
from pathlib import Path
import re
import sys
import json
import hashlib

import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from rank_bm25 import BM25Okapi
from fastembed import TextEmbedding


# =========================================================
# CONFIGURATION
# =========================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

DATA_PATH = ROOT_DIR / "data" / "processed" / "amazon_products.csv"

MODEL_DIR = ROOT_DIR / "models" / "semantic_index"
EMBEDDINGS_PATH = MODEL_DIR / "product_embeddings.npy"
METADATA_PATH = MODEL_DIR / "metadata.json"

MODEL_NAME = "BAAI/bge-small-en-v1.5"

TOP_K = 10
RRF_K = 60
CANDIDATE_LIMIT = 200

SEMANTIC_MIN_SCORE = 0.30
USD_TO_INR = 95.0


# =========================================================
# PRODUCT INTENT CONFIGURATION
# Specific intents must come before generic intents.
# =========================================================

PRODUCT_INTENTS = {

    # -----------------------------------------------------
    # GAMING LAPTOP
    # -----------------------------------------------------

    "gaming_laptop": {

        "pattern": (
            r"\b(?:gaming laptops?|gaming notebooks?)\b"
        ),

        "include": (
            r"\b(?:laptops?|notebooks?|chromebooks?|macbooks?)\b"
        ),

        "gaming_signal": (
            r"\b(?:gaming|gamer|geforce|rtx|gtx|"
            r"radeon|nvidia)\b"
        ),

        "exclude": (
            r"\b(?:bag|bags|backpack|sleeve|case|cases|"
            r"cover|covers|charger|chargers|adapter|adapters|"
            r"stand|stands|cooling pad|keyboard|mouse|"
            r"headset|headphones|controller|screen protector|"
            r"replacement parts?)\b"
        ),
    },

    # -----------------------------------------------------
    # PROGRAMMING BOOKS
    # -----------------------------------------------------

    "programming_books": {

        "pattern": (
            r"\b(?:programming books?|coding books?|"
            r"computer science books?|books for programming)\b"
        ),

        "include": (
            r"\b(?:books?|textbooks?)\b"
        ),

        "category": (
            r"\bbooks\b"
        ),

        "topic_signal": (
            r"\b(?:programming|programmer|coding|python|java|"
            r"javascript|c\+\+|software development|"
            r"algorithms?|data structures|computer science|"
            r"machine learning|artificial intelligence|"
            r"web development|database|sql|deep learning|"
            r"neural networks|software engineering|"
            r"operating systems)\b"
        ),

        "exclude": (
            r"\b(?:bookcase|bookshelf|book cover|book stand)\b"
        ),
    },

    # -----------------------------------------------------
    # WIRELESS HEADPHONES
    # -----------------------------------------------------

    "wireless_headphones": {

        "pattern": (
            r"\b(?:wireless headphones?|bluetooth headphones?|"
            r"wireless earbuds?|bluetooth earbuds?|"
            r"wireless earphones?|bluetooth earphones?|"
            r"wireless headsets?|bluetooth headsets?)\b"
        ),

        "include": (
            r"\b(?:headphones?|earbuds?|earphones?|headsets?)\b"
        ),

        "wireless_signal": (
            r"\b(?:wireless|bluetooth|true wireless|tws|"
            r"2\.4\s*ghz|rf wireless)\b"
        ),

        "wired_exclude": (
            r"\b(?:wired|corded|wired headphones?|"
            r"wired earphones?|wired earbuds?)\b"
        ),

        "exclude": (
            r"\b(?:replacement pads?|ear tips?|ear cushions?|"
            r"replacement cables?|carrying case|protective case|"
            r"headphone stand|headphone adapter|"
            r"earbud tips?|earbud covers?|"
            r"replacement earpads?|headphone parts?)\b"
        ),
    },

    # -----------------------------------------------------
    # BLUETOOTH SPEAKERS
    # -----------------------------------------------------

    "bluetooth_speaker": {

        "pattern": (
            r"\b(?:bluetooth speakers?|wireless speakers?)\b"
        ),

        "include": (
            r"\b(?:speakers?|soundbars?)\b"
        ),

        "wireless_signal": (
            r"\b(?:bluetooth|wireless|wi[\s-]?fi)\b"
        ),

        "exclude": (
            r"\b(?:car speakers?|car audio|"
            r"ceiling speakers?|wall speakers?|"
            r"speaker stands?|speaker mounts?|"
            r"speaker cables?|speaker wires?|"
            r"speaker plugs?|banana plugs?|"
            r"speaker replacement|replacement speakers?|"
            r"speaker enclosures?|speaker brackets?|"
            r"speaker adapters?|speaker connectors?|"
            r"speaker handles?|tweeters?|speaker drivers?)\b"
        ),
    },

    # -----------------------------------------------------
    # GENERIC LAPTOP
    # -----------------------------------------------------

    "laptop": {

        "pattern": (
            r"\b(?:laptop|laptops|notebook computer|"
            r"chromebook|macbook)\b"
        ),

        "include": (
            r"\b(?:laptop|notebook|chromebook|macbook)\b"
        ),

        "category": (
            r"\b(?:traditional laptops|gaming laptops|"
            r"2-in-1 laptops|chromebooks)\b"
        ),

        "exclude": (
            r"\b(?:bag|bags|backpack|sleeve|case|cases|"
            r"cover|covers|skin|skins|decal|stickers?|"
            r"charger|chargers|adapter|adapters|stand|stands|"
            r"cooling pad|cooling pads|keyboard cover|"
            r"screen protector|replacement battery|"
            r"memory|ram|ddr[345]|ssd|hard drive|"
            r"security lock|cable lock|docking station|"
            r"replacement keyboard|replacement screen|"
            r"fan|cooling fan|laptop parts?|laptop accessories)\b"
        ),
    },

    # -----------------------------------------------------
    # GENERIC HEADPHONES
    # -----------------------------------------------------

    "headphones": {

        "pattern": (
            r"\b(?:headphones?|earbuds?|earphones?|headsets?)\b"
        ),

        "include": (
            r"\b(?:headphones?|earbuds?|earphones?|headsets?)\b"
        ),

        "exclude": (
            r"\b(?:replacement pads?|ear tips?|ear cushions?|"
            r"replacement cables?|carrying case|"
            r"protective case|headphone stand|"
            r"headphone adapter)\b"
        ),
    },

    # -----------------------------------------------------
    # GAMING CONTROLLER
    # -----------------------------------------------------

    "gaming_controller": {

        "pattern": (
            r"\b(?:controllers?|gamepads?|gaming controller)\b"
        ),

        "include": (
            r"\b(?:controllers?|gamepads?|nunchuk)\b"
        ),

        "exclude": (
            r"\b(?:controller case|controller cover|"
            r"replacement joystick|thumb grips?|"
            r"charging dock|controller skin|"
            r"controller holder|controller cable)\b"
        ),
    },

    # -----------------------------------------------------
    # GENERIC BOOKS
    # -----------------------------------------------------

    "books": {

        "pattern": (
            r"\b(?:book|books|textbook|textbooks|novel|novels)\b"
        ),

        "include": (
            r"\b(?:book|books|textbook|textbooks|novel|novels)\b"
        ),

        "category": (
            r"\bbooks\b"
        ),

        "exclude": (
            r"\b(?:bookcase|bookshelf|book cover|book stand)\b"
        ),
    },

    # -----------------------------------------------------
    # GENERIC SPEAKER
    # -----------------------------------------------------

    "speaker": {

        "pattern": (
            r"\b(?:speaker|speakers|bluetooth speaker)\b"
        ),

        "include": (
            r"\b(?:speaker|speakers)\b"
        ),

        "exclude": (
            r"\b(?:speaker stand|speaker mount|"
            r"speaker cable|speaker replacement|"
            r"speaker enclosure|speaker handle strap)\b"
        ),
    },
}


# =========================================================
# TEXT UTILITIES
# =========================================================

def tokenize(text):

    if pd.isna(text):
        return []

    return re.findall(
        r"\b[\w]+\b",
        str(text).lower(),
    )


def normalize_vectors(vectors):

    vectors = np.asarray(
        vectors,
        dtype=np.float32,
    )

    if vectors.ndim != 2:
        raise ValueError(
            "Embedding vectors must be a 2D array."
        )

    norms = np.linalg.norm(
        vectors,
        axis=1,
        keepdims=True,
    )

    norms[norms == 0] = 1e-12

    return vectors / norms


def get_dataset_fingerprint(texts):

    hasher = hashlib.sha256()

    for text in texts:

        hasher.update(
            str(text).encode("utf-8")
        )

        hasher.update(b"\n")

    return hasher.hexdigest()


# =========================================================
# HYBRID SEARCH ENGINE
# =========================================================

class HybridSearchEngine:

    def __init__(self, data_path=DATA_PATH):

        print("\nLoading product dataset...")

        data_path = Path(data_path)

        if not data_path.exists():

            raise FileNotFoundError(
                f"Dataset not found: {data_path}"
            )

        self.df = pd.read_csv(data_path)

        if self.df.empty:

            raise ValueError(
                "Product dataset is empty."
            )

        required_columns = [
            "product_id",
            "title",
            "description",
            "features",
            "search_text",
            "price",
            "price_inr",
            "rating",
            "rating_count",
            "image_url",
            "brand",
            "category_path",
        ]

        for column in required_columns:

            if column not in self.df.columns:
                self.df[column] = np.nan

        self.df["title"] = (
            self.df["title"]
            .fillna("Unknown Product")
            .astype(str)
        )

        self.df["category_path"] = (
            self.df["category_path"]
            .fillna("")
            .astype(str)
        )

        self.df["search_text"] = (
            self.df["search_text"]
            .fillna(self.df["title"])
            .astype(str)
            .str.strip()
        )

        empty_text = self.df["search_text"].eq("")

        self.df.loc[
            empty_text,
            "search_text"
        ] = self.df.loc[
            empty_text,
            "title"
        ]

        for column in [
            "price",
            "price_inr",
            "rating",
            "rating_count",
        ]:

            self.df[column] = pd.to_numeric(
                self.df[column],
                errors="coerce",
            )

        missing_inr = (
            self.df["price_inr"].isna()
            & self.df["price"].notna()
        )

        self.df.loc[
            missing_inr,
            "price_inr"
        ] = (
            self.df.loc[
                missing_inr,
                "price"
            ] * USD_TO_INR
        )

        self.df = self.df.drop_duplicates(
            subset=["product_id"]
        ).reset_index(drop=True)

        if self.df.empty:

            raise ValueError(
                "No valid products available."
            )

        # Searchable text fields

        self.title_text = (
            self.df["title"].str.lower()
        )

        self.category_text = (
            self.df["category_path"].str.lower()
        )

        self.search_text_lower = (
            self.df["search_text"].str.lower()
        )

        print(
            f"Products loaded: {len(self.df)}"
        )

        self.semantic_enabled = False
        self.embedding_model = None
        self.product_embeddings = None

        self._build_indexes()

    # =====================================================
    # BUILD INDEXES
    # =====================================================

    def _build_indexes(self):

        print("\nBuilding TF-IDF index...")

        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=100000,
            sublinear_tf=True,
            stop_words="english",
        )

        self.tfidf_matrix = (
            self.vectorizer.fit_transform(
                self.df["search_text"]
            )
        )

        print("TF-IDF index ready!")

        print("\nBuilding BM25 index...")

        tokenized_documents = [
            tokenize(text)
            for text in self.df["search_text"]
        ]

        self.bm25 = BM25Okapi(
            tokenized_documents
        )

        print("BM25 index ready!")

        self._build_semantic_index()

    # =====================================================
    # SEMANTIC INDEX
    # =====================================================

    def _build_semantic_index(self):

        print("\nInitializing FastEmbed...")

        try:

            self.embedding_model = TextEmbedding(
                model_name=MODEL_NAME
            )

            MODEL_DIR.mkdir(
                parents=True,
                exist_ok=True,
            )

            product_texts = (
                self.df["search_text"].tolist()
            )

            fingerprint = get_dataset_fingerprint(
                product_texts
            )

            if (
                EMBEDDINGS_PATH.exists()
                and METADATA_PATH.exists()
            ):

                with open(
                    METADATA_PATH,
                    "r",
                    encoding="utf-8",
                ) as file:

                    metadata = json.load(file)

                cache_valid = (
                    metadata.get("fingerprint") == fingerprint
                    and metadata.get("model") == MODEL_NAME
                    and metadata.get("product_count") == len(self.df)
                )

                if cache_valid:

                    embeddings = np.load(
                        EMBEDDINGS_PATH
                    )

                    if (
                        embeddings.ndim == 2
                        and embeddings.shape[0] == len(self.df)
                    ):

                        self.product_embeddings = (
                            normalize_vectors(embeddings)
                        )

                        self.semantic_enabled = True

                        print(
                            "Existing semantic embeddings loaded!"
                        )

                        return

            print(
                "\nGenerating product embeddings..."
            )

            embeddings = list(
                self.embedding_model.passage_embed(
                    product_texts,
                    batch_size=64,
                )
            )

            embeddings = np.asarray(
                embeddings,
                dtype=np.float32,
            )

            if (
                embeddings.ndim != 2
                or embeddings.shape[0] != len(self.df)
            ):

                raise ValueError(
                    "Generated embeddings have invalid shape."
                )

            self.product_embeddings = (
                normalize_vectors(embeddings)
            )

            np.save(
                EMBEDDINGS_PATH,
                self.product_embeddings,
            )

            metadata = {
                "model": MODEL_NAME,
                "product_count": len(self.df),
                "embedding_dimension": int(
                    self.product_embeddings.shape[1]
                ),
                "fingerprint": fingerprint,
            }

            with open(
                METADATA_PATH,
                "w",
                encoding="utf-8",
            ) as file:

                json.dump(
                    metadata,
                    file,
                    indent=4,
                )

            self.semantic_enabled = True

            print(
                "Semantic embeddings generated successfully!"
            )

        except Exception as error:

            self.semantic_enabled = False
            self.embedding_model = None
            self.product_embeddings = None

            print(
                "\nWARNING: Semantic search unavailable."
            )

            print(
                f"Reason: {error}"
            )

            print(
                "Continuing with TF-IDF + BM25."
            )

    # =====================================================
    # SEMANTIC QUERY
    # =====================================================

    def _get_semantic_scores(self, query):

        if (
            not self.semantic_enabled
            or self.embedding_model is None
            or self.product_embeddings is None
        ):

            return np.zeros(
                len(self.df),
                dtype=np.float32,
            )

        query_embedding = next(
            self.embedding_model.query_embed(query)
        )

        query_embedding = np.asarray(
            query_embedding,
            dtype=np.float32,
        )

        query_norm = np.linalg.norm(
            query_embedding
        )

        if query_norm == 0:

            return np.zeros(
                len(self.df),
                dtype=np.float32,
            )

        query_embedding /= query_norm

        scores = np.dot(
            self.product_embeddings,
            query_embedding,
        )

        return scores.astype(np.float32)

    # =====================================================
    # INTENT DETECTION
    # =====================================================

    def detect_intent(self, query):

        query = str(query).lower()

        for intent_name, config in PRODUCT_INTENTS.items():

            if re.search(
                config["pattern"],
                query,
                flags=re.IGNORECASE,
            ):

                return intent_name

        return None

    # =====================================================
    # CATEGORY-AWARE CANDIDATE FILTERING
    # =====================================================

    def get_candidate_mask(self, query):

        intent = self.detect_intent(query)

        if intent is None:

            return (
                np.ones(
                    len(self.df),
                    dtype=bool,
                ),
                None,
            )

        config = PRODUCT_INTENTS[intent]

        title_match = self.title_text.str.contains(
            config["include"],
            regex=True,
            na=False,
        )

        category_match = pd.Series(
            False,
            index=self.df.index,
        )

        if config.get("category"):

            category_match = (
                self.category_text.str.contains(
                    config["category"],
                    regex=True,
                    na=False,
                )
            )

        candidate_mask = (
            title_match | category_match
        )

        # GAMING LAPTOP

        if intent == "gaming_laptop":

            gaming_signal = (
                self.title_text.str.contains(
                    config["gaming_signal"],
                    regex=True,
                    na=False,
                )
            )

            candidate_mask &= gaming_signal

        # PROGRAMMING BOOKS

        elif intent == "programming_books":

            topic_signal = (
                self.title_text.str.contains(
                    config["topic_signal"],
                    regex=True,
                    na=False,
                )
            )

            candidate_mask = (
                category_match & topic_signal
            )

        # WIRELESS HEADPHONES

        elif intent == "wireless_headphones":

            wireless_signal = (
                self.search_text_lower.str.contains(
                    config["wireless_signal"],
                    regex=True,
                    na=False,
                )
            )

            wired_products = (
                self.title_text.str.contains(
                    config["wired_exclude"],
                    regex=True,
                    na=False,
                )
            )

            candidate_mask &= wireless_signal
            candidate_mask &= ~wired_products

        # BLUETOOTH SPEAKERS

        elif intent == "bluetooth_speaker":

            wireless_signal = (
                self.search_text_lower.str.contains(
                    config["wireless_signal"],
                    regex=True,
                    na=False,
                )
            )

            candidate_mask &= wireless_signal

        # ACCESSORY EXCLUSION

        if config.get("exclude"):

            excluded_title = (
                self.title_text.str.contains(
                    config["exclude"],
                    regex=True,
                    na=False,
                )
            )

            excluded_category = (
                self.category_text.str.contains(
                    config["exclude"],
                    regex=True,
                    na=False,
                )
            )

            excluded = (
                excluded_title | excluded_category
            )

            candidate_mask &= ~excluded

        return (
            candidate_mask.to_numpy(),
            intent,
        )

    # =====================================================
    # TOP INDICES
    # =====================================================

    @staticmethod
    def get_top_indices(
        scores,
        candidate_indices,
        limit,
    ):

        if len(candidate_indices) == 0:
            return []

        candidate_scores = scores[
            candidate_indices
        ]

        valid = np.isfinite(
            candidate_scores
        )

        candidate_indices = (
            candidate_indices[valid]
        )

        candidate_scores = (
            candidate_scores[valid]
        )

        if len(candidate_indices) == 0:
            return []

        order = np.argsort(
            -candidate_scores,
            kind="stable",
        )

        return candidate_indices[
            order[:limit]
        ].tolist()

    # =====================================================
    # MAIN SEARCH
    # =====================================================

    def search(self, query, top_k=TOP_K):

        query = str(query).strip()

        if not query or top_k <= 0:
            return []

        candidate_mask, intent = (
            self.get_candidate_mask(query)
        )

        candidate_indices = np.where(
            candidate_mask
        )[0]

        if len(candidate_indices) == 0:

            print(
                f"\nNo candidates found for intent: {intent}"
            )

            return []

        # TF-IDF scores

        query_vector = (
            self.vectorizer.transform([query])
        )

        tfidf_scores = cosine_similarity(
            query_vector,
            self.tfidf_matrix,
        ).flatten()

        # BM25 scores

        query_tokens = tokenize(query)

        bm25_scores = np.asarray(
            self.bm25.get_scores(query_tokens),
            dtype=np.float32,
        )

        # Semantic scores

        semantic_scores = (
            self._get_semantic_scores(query)
        )

        # RRF scores

        rrf_scores = np.zeros(
            len(self.df),
            dtype=np.float64,
        )

        # TF-IDF ranking

        tfidf_candidates = candidate_indices[
            tfidf_scores[candidate_indices] > 0
        ]

        tfidf_ranking = self.get_top_indices(
            tfidf_scores,
            tfidf_candidates,
            CANDIDATE_LIMIT,
        )

        # BM25 ranking

        bm25_candidates = candidate_indices[
            bm25_scores[candidate_indices] > 0
        ]

        bm25_ranking = self.get_top_indices(
            bm25_scores,
            bm25_candidates,
            CANDIDATE_LIMIT,
        )

        # Semantic ranking

        semantic_ranking = []

        if self.semantic_enabled:

            semantic_candidates = candidate_indices[
                semantic_scores[candidate_indices]
                >= SEMANTIC_MIN_SCORE
            ]

            semantic_ranking = self.get_top_indices(
                semantic_scores,
                semantic_candidates,
                CANDIDATE_LIMIT,
            )

        # Reciprocal Rank Fusion

        rankings = [
            tfidf_ranking,
            bm25_ranking,
        ]

        if self.semantic_enabled:
            rankings.append(semantic_ranking)

        for ranking in rankings:

            for rank, index in enumerate(
                ranking,
                start=1,
            ):

                rrf_scores[index] += (
                    1.0 / (RRF_K + rank)
                )

        # Valid ranked products

        ranked_indices = np.where(
            rrf_scores > 0
        )[0]

        if len(ranked_indices) == 0:
            return []

        final_order = np.argsort(
            -rrf_scores[ranked_indices],
            kind="stable",
        )

        final_ranking = ranked_indices[
            final_order[:top_k]
        ]

        results = []

        for index in final_ranking:

            product = self.df.iloc[index]

            result = {

                "product_id": self._value(
                    product,
                    "product_id",
                ),

                "title": self._value(
                    product,
                    "title",
                ),

                "brand": self._value(
                    product,
                    "brand",
                ),

                "category": self._value(
                    product,
                    "category_path",
                ),

                "price_usd": self._number(
                    product,
                    "price",
                ),

                "price_inr": self._number(
                    product,
                    "price_inr",
                ),

                "rating": self._number(
                    product,
                    "rating",
                ),

                "rating_count": self._number(
                    product,
                    "rating_count",
                ),

                "image_url": self._value(
                    product,
                    "image_url",
                ),

                "tfidf_score": round(
                    float(tfidf_scores[index]),
                    5,
                ),

                "bm25_score": round(
                    float(bm25_scores[index]),
                    5,
                ),

                "semantic_score": round(
                    float(semantic_scores[index]),
                    5,
                ),

                "hybrid_score": round(
                    float(rrf_scores[index]),
                    6,
                ),

                "detected_intent": (
                    intent or "general"
                ),
            }

            results.append(result)

        return results

    # =====================================================
    # SAFE VALUE HELPERS
    # =====================================================

    @staticmethod
    def _value(row, column):

        value = row.get(
            column,
            None,
        )

        if pd.isna(value):
            return "N/A"

        return (
            str(value).strip() or "N/A"
        )

    @staticmethod
    def _number(row, column):

        value = row.get(
            column,
            np.nan,
        )

        if pd.isna(value):
            return None

        return float(value)

    # =====================================================
    # DISPLAY RESULTS
    # =====================================================

    def display_results(self, results):

        if not results:

            print(
                "\nNo matching products found."
            )

            return

        print("\n" + "=" * 75)

        print(
            "NOVAFIND - INTENT-AWARE HYBRID SEARCH"
        )

        print("=" * 75)

        for position, product in enumerate(
            results,
            start=1,
        ):

            print(
                f"\n[{position}] {product['title']}"
            )

            print("-" * 75)

            print(
                f"Product ID : {product['product_id']}"
            )

            print(
                f"Brand      : {product['brand']}"
            )

            print(
                f"Category   : {product['category']}"
            )

            print(
                f"Intent     : {product['detected_intent']}"
            )

            if product["price_usd"] is not None:

                print(
                    f"Price USD  : ${product['price_usd']:.2f}"
                )

            else:

                print("Price USD  : N/A")

            if product["price_inr"] is not None:

                print(
                    f"Price INR  : Rs. "
                    f"{product['price_inr']:,.2f}"
                )

                print(
                    "             (Illustrative conversion, "
                    f"1 USD = Rs. {USD_TO_INR})"
                )

            else:

                print("Price INR  : N/A")

            if product["rating"] is not None:

                print(
                    f"Rating     : {product['rating']:.1f}/5"
                )

            else:

                print("Rating     : N/A")

            if product["rating_count"] is not None:

                print(
                    f"Reviews    : "
                    f"{int(product['rating_count']):,}"
                )

            else:

                print("Reviews    : N/A")

            print(
                f"Image URL  : {product['image_url']}"
            )

            print("\nSEARCH SCORES")

            print(
                f"TF-IDF     : {product['tfidf_score']}"
            )

            print(
                f"BM25       : {product['bm25_score']}"
            )

            print(
                f"Semantic   : {product['semantic_score']}"
            )

            print(
                f"Hybrid RRF : {product['hybrid_score']}"
            )

        print("\n" + "=" * 75)


# =========================================================
# INTERACTIVE CLI
# =========================================================

def main():

    try:

        engine = HybridSearchEngine()

    except Exception as error:

        print(
            f"\nERROR: {error}"
        )

        sys.exit(1)

    print("\n" + "=" * 60)

    print(
        "NOVAFIND MULTIMODAL PRODUCT SEARCH ENGINE"
    )

    print("=" * 60)

    print(
        "Search products using natural language."
    )

    print(
        "Type 'exit' to stop."
    )

    print(
        "Semantic search:",
        "Enabled" if engine.semantic_enabled else "Disabled",
    )

    while True:

        try:

            query = input(
                "\nEnter your product search: "
            ).strip()

            if query.lower() in [
                "exit",
                "quit",
            ]:

                print(
                    "\nSearch engine stopped."
                )

                break

            if not query:

                print(
                    "Please enter a search query."
                )

                continue

            results = engine.search(
                query,
                top_k=TOP_K,
            )

            engine.display_results(
                results
            )

        except KeyboardInterrupt:

            print(
                "\nSearch engine stopped."
            )

            break

        except Exception as error:

            print(
                f"\nSearch error: {error}"
            )


if __name__ == "__main__":
    main()
