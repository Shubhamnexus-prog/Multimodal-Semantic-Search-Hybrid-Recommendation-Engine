
import {
  useEffect,
  useMemo,
  useState,
  useCallback,
  useRef,
} from "react";

import {
  Search,
  ShoppingBag,
  SlidersHorizontal,
  Star,
  RefreshCw,
  AlertCircle,
  Sparkles,
  TrendingUp,
  ShieldCheck,
  PackageSearch,
  ArrowLeft,
  ArrowUpRight,
  Tag,
  Layers,
  Heart,
  Eye,
  X,
  CheckCircle2,
  RotateCcw,
  Brain,
  RefreshCcw,
  BarChart3,
  Bot,
  Activity,
  SearchCheck,
  ArrowRight,
} from "lucide-react";

import {
  searchProducts,
  checkBackendHealth,
  getWishlist,
  addToWishlist,
  removeFromWishlist,
  trackEvent,
  getPersonalizedRecommendations,
} from "./services/api";

import { getVisitorId } from "./utils/visitor";

import AnalyticsDashboard from "./components/analytics/AnalyticsDashboard";
import DashboardLayout from "./components/dashboard/DashboardLayout";

import "./App.css";
import "./DashboardOverview.css";

// ==========================================
// CONSTANTS
// ==========================================

const CATEGORY_OPTIONS = [
  "Electronics",
  "Video Games",
  "Books",
  "Home & Kitchen",
  "Other",
];

// ==========================================
// HELPERS
// ==========================================

function getCategoryLabel(categoryPath) {
  const path = String(categoryPath || "").toLowerCase();

  if (path.includes("video game") || path.includes("gaming console")) {
    return "Video Games";
  }

  if (path.includes("book") || path.includes("kindle")) {
    return "Books";
  }

  if (
    path.includes("home") ||
    path.includes("kitchen") ||
    path.includes("furniture") ||
    path.includes("bedding") ||
    path.includes("bath")
  ) {
    return "Home & Kitchen";
  }

  if (
    path.includes("electronics") ||
    path.includes("computer") ||
    path.includes("laptop") ||
    path.includes("headphone") ||
    path.includes("audio") ||
    path.includes("camera") ||
    path.includes("cell phone") ||
    path.includes("accessories") ||
    path.includes("pc gaming")
  ) {
    return "Electronics";
  }

  return "Other";
}

function getProductId(product) {
  return String(product?.product_id || product?.title || "");
}

function formatPrice(price) {
  if (
    price === null ||
    price === undefined ||
    Number.isNaN(Number(price))
  ) {
    return "Price unavailable";
  }

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(Number(price));
}

function formatUSD(price) {
  if (
    price === null ||
    price === undefined ||
    Number.isNaN(Number(price))
  ) {
    return "Unavailable";
  }

  return `$${Number(price).toFixed(2)} USD`;
}

function formatScore(value, digits = 4) {
  return Number(value || 0).toFixed(digits);
}

// ==========================================
// PRODUCT IMAGE
// ==========================================

function ProductImage({ src, alt, className = "" }) {
  const [failed, setFailed] = useState(false);

  if (!src || failed) {
    return (
      <div className={`image-placeholder ${className}`}>
        <PackageSearch size={42} />
        <span>Image unavailable</span>
      </div>
    );
  }

  return (
    <img
      className={className}
      src={src}
      alt={alt || "Product"}
      loading="lazy"
      onError={() => setFailed(true)}
    />
  );
}

// ==========================================
// PRODUCT CARD
// ==========================================

function ProductCard({
  product,
  index = 0,
  wishlist,
  onToggleWishlist,
  onViewDetails,
  recommendation = false,
}) {
  const productId = getProductId(product);
  const isFavorite = wishlist.includes(productId);

  return (
    <article className="product-card">
      <div className="product-image">
        <ProductImage
          src={product.image_url}
          alt={product.title}
        />

        <span className="match-badge">
          <Sparkles size={12} />
          {recommendation ? "Recommended" : `Match #${index + 1}`}
        </span>

        <button
          type="button"
          className={`wishlist-button ${isFavorite ? "favorite" : ""}`}
          aria-label={
            isFavorite ? "Remove from wishlist" : "Add to wishlist"
          }
          onClick={() => onToggleWishlist(product)}
        >
          <Heart
            size={18}
            fill={isFavorite ? "currentColor" : "none"}
          />
        </button>
      </div>

      <div className="product-info">
        <span className="product-brand">
          {product.brand || "Featured Product"}
        </span>

        <h3 title={product.title}>{product.title}</h3>

        <div className="rating-row">
          <Star size={15} fill="currentColor" />
          <strong>{product.rating ?? "N/A"}</strong>

          <span>
            ({Number(product.rating_count || 0).toLocaleString("en-IN")} reviews)
          </span>
        </div>

        <div className="price-row">
          <strong>{formatPrice(product.price_inr)}</strong>
          <span>{formatUSD(product.price_usd)}</span>
        </div>

        <div className="product-category">
          {getCategoryLabel(product.category)}
        </div>

        {recommendation && product.recommendation_reasons?.length > 0 && (
          <div className="recommendation-reasons">
            {product.recommendation_reasons.slice(0, 2).map((reason, i) => (
              <span key={i}>
                <CheckCircle2 size={12} />
                {reason}
              </span>
            ))}
          </div>
        )}

        {!recommendation && (
          <div className="match-score">
            <TrendingUp size={14} />
            Hybrid relevance: {formatScore(product.hybrid_score)}
          </div>
        )}

        <button
          className="view-product-button"
          type="button"
          onClick={() => onViewDetails(product, recommendation)}
        >
          View Details <ArrowUpRight size={16} />
        </button>
      </div>
    </article>
  );
}

// ==========================================
// PERSONALIZED RECOMMENDATIONS
// ==========================================

function PersonalizedRecommendations({
  products,
  loading,
  error,
  personalizationActive,
  wishlist,
  onToggleWishlist,
  onViewDetails,
  onRefresh,
}) {
  return (
    <section className="personalized-section">
      <div className="personalized-heading">
        <div className="personalized-title">
          <div className="personalized-icon">
            <Brain size={23} />
          </div>

          <div>
            <span className="section-label">
              AI RECOMMENDATION ENGINE
            </span>

            <h2>Recommended for You</h2>

            <p>
              Discover products based on your searches, interests
              and saved products.
            </p>
          </div>
        </div>

        <button
          type="button"
          className="recommendation-refresh"
          onClick={onRefresh}
          disabled={loading}
        >
          <RefreshCcw size={17} />
          Refresh
        </button>
      </div>

      <div className="personalization-status">
        <Sparkles size={15} />

        {personalizationActive
          ? "Personalized using your activity"
          : "Discover popular products while we learn your preferences"}
      </div>

      {error && (
        <div className="recommendation-error">
          <AlertCircle size={16} />
          {error}
        </div>
      )}

      {loading ? (
        <div className="recommendation-loading">
          <RefreshCw className="spin" size={28} />
          <span>Finding products you may like...</span>
        </div>
      ) : products.length > 0 ? (
        <div className="product-grid">
          {products.map((product, index) => (
            <ProductCard
              key={getProductId(product)}
              product={product}
              index={index}
              wishlist={wishlist}
              onToggleWishlist={onToggleWishlist}
              onViewDetails={onViewDetails}
              recommendation
            />
          ))}
        </div>
      ) : (
        <div className="recommendation-empty">
          <PackageSearch size={34} />
          <h3>No recommendations available</h3>
          <p>Search or explore products to get started.</p>
        </div>
      )}
    </section>
  );
}

// ==========================================
// SCORE METRIC
// ==========================================

function ScoreMetric({ label, value, description }) {
  return (
    <div className="score-metric">
      <div className="score-metric-top">
        <span>{label}</span>
        <strong>{formatScore(value, 5)}</strong>
      </div>

      <div className="score-track">
        <div
          className="score-fill"
          style={{
            width: `${Math.min(
              Math.max(Number(value || 0), 0),
              1
            ) * 100}%`,
          }}
        />
      </div>

      <small>{description}</small>
    </div>
  );
}

// ==========================================
// PRODUCT DETAILS
// ==========================================

function ProductDetails({
  product,
  similarProducts,
  wishlist,
  onToggleWishlist,
  onBack,
  onViewDetails,
}) {
  const productId = getProductId(product);
  const isFavorite = wishlist.includes(productId);

  return (
    <section className="product-details-page">
      <button
        className="back-button"
        type="button"
        onClick={onBack}
      >
        <ArrowLeft size={18} />
        Back
      </button>

      <div className="details-layout">
        <div className="details-image">
          <ProductImage
            src={product.image_url}
            alt={product.title}
          />

          <span className="details-image-label">
            <ShieldCheck size={15} />
            Dataset Product
          </span>
        </div>

        <div className="details-content">
          <span className="section-label">PRODUCT DETAILS</span>

          <span className="details-brand">
            {product.brand || "Featured Brand"}
          </span>

          <h1>{product.title}</h1>

          <div className="details-rating">
            <Star size={19} fill="currentColor" />
            <strong>{product.rating ?? "N/A"}</strong>

            <span>
              {Number(product.rating_count || 0).toLocaleString("en-IN")} reviews
            </span>
          </div>

          <div className="details-price">
            <strong>{formatPrice(product.price_inr)}</strong>
            <span>{formatUSD(product.price_usd)}</span>
          </div>

          <p className="price-disclaimer">
            INR is an illustrative conversion of the dataset's USD price,
            not a live Amazon India price.
          </p>

          <div className="details-divider" />

          <div className="details-specs">
            <div>
              <Tag size={19} />
              <span>Brand</span>
              <strong>{product.brand || "Not available"}</strong>
            </div>

            <div>
              <Layers size={19} />
              <span>Category</span>
              <strong>{getCategoryLabel(product.category)}</strong>
            </div>

            <div>
              <Star size={19} />
              <span>Rating</span>
              <strong>{product.rating ?? "N/A"} / 5</strong>
            </div>

            <div>
              <TrendingUp size={19} />
              <span>Detected intent</span>
              <strong>{product.detected_intent || "general"}</strong>
            </div>
          </div>

          <div className="details-actions">
            <button
              className="primary-details-button"
              type="button"
              onClick={() => onToggleWishlist(product)}
            >
              <Heart
                size={18}
                fill={isFavorite ? "currentColor" : "none"}
              />

              {isFavorite ? "Saved to Wishlist" : "Add to Wishlist"}
            </button>
          </div>

          <div className="product-id">
            Product ID: {product.product_id || "Unavailable"}
          </div>
        </div>
      </div>

      <section className="algorithm-section">
        <div className="algorithm-heading">
          <span className="section-label">SEARCH TRANSPARENCY</span>
          <h2>How this product was ranked</h2>

          <p>
            Individual retrieval scores returned by the hybrid search backend.
            These scores use different scales and should not be compared as
            identical measurements.
          </p>
        </div>

        <div className="score-grid">
          <ScoreMetric
            label="Semantic similarity"
            value={product.semantic_score}
            description="Meaning-based similarity from embeddings."
          />

          <ScoreMetric
            label="TF-IDF"
            value={product.tfidf_score}
            description="Keyword and term-weight relevance."
          />

          <ScoreMetric
            label="BM25"
            value={Math.min(Number(product.bm25_score || 0) / 20, 1)}
            description={`BM25 raw score: ${formatScore(product.bm25_score, 3)}`}
          />

          <ScoreMetric
            label="Hybrid RRF"
            value={Math.min(Number(product.hybrid_score || 0) / 0.1, 1)}
            description={`RRF score: ${formatScore(product.hybrid_score, 5)}`}
          />
        </div>

        <p className="score-note">
          The bars are normalized for display only. They are not
          probabilities of purchase relevance.
        </p>
      </section>

      <section className="recommendation-section">
        <div className="recommendation-heading">
          <div>
            <span className="section-label">DISCOVER MORE</span>
            <h2>Similar Products</h2>
            <p>
              Recommendations based on category and brand information
              in the current search results.
            </p>
          </div>

          <Sparkles size={25} />
        </div>

        {similarProducts.length > 0 ? (
          <div className="product-grid">
            {similarProducts.map((item, index) => (
              <ProductCard
                key={getProductId(item)}
                product={item}
                index={index}
                wishlist={wishlist}
                onToggleWishlist={onToggleWishlist}
                onViewDetails={onViewDetails}
              />
            ))}
          </div>
        ) : (
          <div className="empty-state">
            <PackageSearch size={42} />
            <h3>No similar products in current results</h3>
            <p>Try a broader search to discover more products.</p>
          </div>
        )}
      </section>
    </section>
  );
}

// ==========================================
// DASHBOARD OVERVIEW
// ==========================================

function DashboardOverview({
  backendOnline,
  wishlistCount,
  recommendations,
  recommendationsLoading,
  onNavigate,
}) {
  return (
    <div className="overview-page">
      <section className="overview-welcome">
        <div>
          <span className="overview-eyebrow">
            <Sparkles size={15} />
            INTELLIGENT PRODUCT DISCOVERY
          </span>

          <h1>
            Discover smarter with <span>NovaFind.</span>
          </h1>

          <p>
            Search, explore and discover relevant products using
            AI-powered hybrid retrieval and recommendations.
          </p>

          <button
            type="button"
            onClick={() => onNavigate("search")}
          >
            Explore Products <ArrowRight size={17} />
          </button>
        </div>

        <div className="overview-welcome-visual">
          <div className="overview-orbit orbit-one" />
          <div className="overview-orbit orbit-two" />

          <div className="overview-ai-symbol">
            <Brain size={57} />
            <Sparkles className="overview-ai-sparkle" size={22} />
          </div>
        </div>
      </section>

      <div className="overview-section-heading">
        <div>
          <span className="section-label">YOUR WORKSPACE</span>
          <h2>Discovery Overview</h2>
          <p>Your current platform status and discovery activity.</p>
        </div>
      </div>

      <div className="overview-stats-grid">
        <div className="overview-stat-card">
          <div className="overview-stat-icon purple">
            <Activity size={22} />
          </div>

          <div>
            <span>Backend Status</span>
            <strong>{backendOnline ? "Connected" : "Offline"}</strong>
            <small>
              {backendOnline
                ? "API health check successful"
                : "Check your FastAPI server"}
            </small>
          </div>
        </div>

        <div className="overview-stat-card">
          <div className="overview-stat-icon pink">
            <Heart size={22} />
          </div>

          <div>
            <span>Saved Products</span>
            <strong>{wishlistCount}</strong>
            <small>Your wishlist items</small>
          </div>
        </div>

        <div className="overview-stat-card">
          <div className="overview-stat-icon blue">
            <Sparkles size={22} />
          </div>

          <div>
            <span>Recommendations</span>
            <strong>
              {recommendationsLoading ? "..." : recommendations.length}
            </strong>
            <small>Currently available results</small>
          </div>
        </div>

        <div className="overview-stat-card">
          <div className="overview-stat-icon orange">
            <SearchCheck size={22} />
          </div>

          <div>
            <span>Discovery Engine</span>
            <strong>Hybrid AI</strong>
            <small>Semantic + keyword retrieval</small>
          </div>
        </div>
      </div>

      <div className="overview-section-heading">
        <div>
          <span className="section-label">QUICK ACCESS</span>
          <h2>Explore NovaFind</h2>
          <p>Choose a workspace to continue.</p>
        </div>
      </div>

      <div className="overview-quick-grid">
        <button
          className="overview-quick-card"
          onClick={() => onNavigate("search")}
        >
          <div className="overview-quick-icon purple">
            <Search size={23} />
          </div>
          <strong>AI Product Search</strong>
          <p>Find products using natural-language queries.</p>
          <span>Start searching <ArrowRight size={15} /></span>
        </button>

        <button
          className="overview-quick-card"
          onClick={() => onNavigate("recommendations")}
        >
          <div className="overview-quick-icon blue">
            <Brain size={23} />
          </div>
          <strong>Recommendations</strong>
          <p>Discover products selected from your activity.</p>
          <span>Explore recommendations <ArrowRight size={15} /></span>
        </button>

        <button
          className="overview-quick-card"
          onClick={() => onNavigate("wishlist")}
        >
          <div className="overview-quick-icon pink">
            <Heart size={23} />
          </div>
          <strong>My Wishlist</strong>
          <p>Access your saved products in one place.</p>
          <span>View wishlist <ArrowRight size={15} /></span>
        </button>

        <button
          className="overview-quick-card"
          onClick={() => onNavigate("analytics")}
        >
          <div className="overview-quick-icon orange">
            <BarChart3 size={23} />
          </div>
          <strong>Analytics</strong>
          <p>Understand searches and product engagement.</p>
          <span>View analytics <ArrowRight size={15} /></span>
        </button>
      </div>

      <div className="overview-engine-info">
        <div className="overview-engine-icon">
          <Brain size={25} />
        </div>

        <div>
          <strong>Powered by Hybrid Retrieval</strong>
          <p>
            NovaFind combines semantic similarity, TF-IDF, BM25
            and ranking techniques to retrieve relevant products.
          </p>
        </div>

        <ShieldCheck size={23} />
      </div>
    </div>
  );
}

// ==========================================
// AI ASSISTANT PAGE
// ==========================================

function AIAssistantPage({ onSearch }) {
  const [assistantQuery, setAssistantQuery] = useState("");

  const submitQuery = (event) => {
    event.preventDefault();

    const cleanQuery = assistantQuery.trim();

    if (!cleanQuery) return;

    onSearch(cleanQuery);
  };

  const suggestions = [
    "Wireless headphones for daily use",
    "Gaming laptop",
    "Bluetooth speaker",
    "Popular books",
  ];

  return (
    <section className="assistant-page">
      <div className="assistant-page-header">
        <div className="assistant-large-icon">
          <Bot size={35} />
          <Sparkles size={17} />
        </div>

        <span className="section-label">NOVAFIND AI</span>
        <h1>Your AI Shopping Assistant</h1>

        <p>
          Describe what you are looking for. NovaFind will use its
          product search engine to find relevant matches.
        </p>
      </div>

      <div className="assistant-chat-panel">
        <div className="assistant-message">
          <div className="assistant-message-avatar">
            <Bot size={19} />
          </div>

          <div>
            <strong>NovaFind Assistant</strong>
            <p>
              Welcome! Tell me which products you want to discover.
              I can submit your request to the existing AI product search.
            </p>
          </div>
        </div>

        <form
          className="assistant-input-form"
          onSubmit={submitQuery}
        >
          <input
            value={assistantQuery}
            onChange={(event) => setAssistantQuery(event.target.value)}
            placeholder="Describe the product you are looking for..."
            aria-label="Describe a product"
          />

          <button type="submit" disabled={!assistantQuery.trim()}>
            <Search size={18} />
            Search
          </button>
        </form>

        <div className="assistant-suggestions">
          <span>Try these searches</span>

          <div>
            {suggestions.map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => onSearch(item)}
              >
                {item}
              </button>
            ))}
          </div>
        </div>

        <div className="assistant-connection-note">
          <Activity size={16} />
          <span>
            Product search is connected. Conversational AI chat
            requires a separate backend chat endpoint.
          </span>
        </div>
      </div>
    </section>
  );
}

// ==========================================
// MAIN APP
// ==========================================

function App() {
  const [visitorId] = useState(() => getVisitorId());

  const [activeView, setActiveView] = useState("overview");

  const [query, setQuery] = useState("");
  const [products, setProducts] = useState([]);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [backendOnline, setBackendOnline] = useState(false);
  const [searched, setSearched] = useState(false);

  const [category, setCategory] = useState("All");
  const [sortBy, setSortBy] = useState("relevance");
  const [maxPrice, setMaxPrice] = useState(100000);

  const [selectedProduct, setSelectedProduct] = useState(null);

  const [wishlist, setWishlist] = useState([]);
  const [wishlistProducts, setWishlistProducts] = useState([]);
  const [wishlistLoading, setWishlistLoading] = useState(true);
  const [wishlistUpdating, setWishlistUpdating] = useState(false);

  const [recommendations, setRecommendations] = useState([]);
  const [recommendationsLoading, setRecommendationsLoading] = useState(true);
  const [recommendationsError, setRecommendationsError] = useState("");
  const [personalizationActive, setPersonalizationActive] = useState(false);

  const trackedViewRef = useRef(null);

  // ========================================
  // NAVIGATION
  // ========================================

  const handleNavigate = (view) => {
    setActiveView(view);
    setSelectedProduct(null);
    setError("");

    window.scrollTo({
      top: 0,
      behavior: "smooth",
    });
  };

  // ========================================
  // ACTIVITY TRACKING
  // ========================================

  const sendActivity = useCallback(
    async (eventType, product) => {
      const productId = getProductId(product);

      if (!visitorId || !productId) return false;

      try {
        await trackEvent({
          visitor_id: visitorId,
          event_type: eventType,
          product_id: productId,
          category: getCategoryLabel(product.category),
        });

        return true;
      } catch (err) {
        console.error(`${eventType} tracking failed:`, err);
        return false;
      }
    },
    [visitorId]
  );

  // ========================================
  // LOAD RECOMMENDATIONS
  // ========================================

  const loadRecommendations = useCallback(async () => {
    setRecommendationsLoading(true);
    setRecommendationsError("");

    try {
      const data = await getPersonalizedRecommendations(visitorId, 10);

      setRecommendations(
        Array.isArray(data.results) ? data.results : []
      );

      setPersonalizationActive(
        Boolean(data.personalization_active)
      );
    } catch (err) {
      setRecommendationsError(
        err.message || "Unable to load recommendations."
      );
    } finally {
      setRecommendationsLoading(false);
    }
  }, [visitorId]);

  // ========================================
  // INITIALIZE APP
  // ========================================

  useEffect(() => {
    let active = true;

    const initializeApp = async () => {
      try {
        await checkBackendHealth();

        if (active) {
          setBackendOnline(true);
        }
      } catch {
        if (active) {
          setBackendOnline(false);
        }
      }

      try {
        const data = await getWishlist(visitorId);

        if (active) {
          const savedProducts =
            data.results || data.products || data.wishlist || [];

          const savedIds = savedProducts
            .map((item) =>
              typeof item === "string"
                ? item
                : String(item.product_id || item.title || "")
            )
            .filter(Boolean);

          setWishlist(savedIds);

          setWishlistProducts(
            savedProducts.filter(
              (item) => typeof item === "object" && item !== null
            )
          );
        }
      } catch (err) {
        if (active) {
          setError(`Wishlist could not be loaded: ${err.message}`);
        }
      } finally {
        if (active) {
          setWishlistLoading(false);
        }
      }

      if (active) {
        await loadRecommendations();
      }
    };

    initializeApp();

    return () => {
      active = false;
    };
  }, [visitorId, loadRecommendations]);

  // ========================================
  // SEARCH
  // ========================================

  const handleSearch = async (searchText = query) => {
    const cleanQuery = String(searchText || "").trim();

    if (!cleanQuery) {
      setError("Please enter a product name to search.");
      return;
    }

    setLoading(true);
    setError("");
    setQuery(cleanQuery);
    setCategory("All");
    setMaxPrice(100000);
    setSelectedProduct(null);
    setSearched(true);
    setActiveView("search");

    try {
      const data = await searchProducts(cleanQuery, 30, visitorId);

      setProducts(
        Array.isArray(data.results) ? data.results : []
      );

      setBackendOnline(true);

      await loadRecommendations();
    } catch (err) {
      setProducts([]);
      setBackendOnline(false);
      setError(err.message || "Unable to search products.");
    } finally {
      setLoading(false);
    }
  };

  // ========================================
  // WISHLIST
  // ========================================

  const toggleWishlist = async (product) => {
    const productId = getProductId(product);

    if (!productId || wishlistUpdating) return;

    const isAlreadySaved = wishlist.includes(productId);

    setWishlistUpdating(true);
    setError("");

    try {
      if (isAlreadySaved) {
        await removeFromWishlist(visitorId, productId);

        setWishlist((previous) =>
          previous.filter((id) => id !== productId)
        );

        setWishlistProducts((previous) =>
          previous.filter(
            (item) => getProductId(item) !== productId
          )
        );
      } else {
        await addToWishlist(visitorId, productId);

        setWishlist((previous) =>
          previous.includes(productId)
            ? previous
            : [...previous, productId]
        );

        setWishlistProducts((previous) =>
          previous.some(
            (item) => getProductId(item) === productId
          )
            ? previous
            : [...previous, product]
        );
      }

      await loadRecommendations();
    } catch (err) {
      setError(err.message || "Unable to update wishlist.");
    } finally {
      setWishlistUpdating(false);
    }
  };

  // ========================================
  // PRODUCT DETAILS
  // ========================================

  const handleViewDetails = async (
    product,
    fromRecommendation = false
  ) => {
    const productId = getProductId(product);

    if (!productId) return;

    setSelectedProduct(product);

    window.scrollTo({
      top: 0,
      behavior: "smooth",
    });

    if (trackedViewRef.current === productId) return;

    trackedViewRef.current = productId;

    if (fromRecommendation) {
      await sendActivity("recommendation_click", product);
    }

    await sendActivity("product_view", product);
  };

  // ========================================
  // CATEGORIES
  // ========================================

  const categories = useMemo(() => {
    const available = new Set(
      products.map((product) =>
        getCategoryLabel(product.category)
      )
    );

    return [
      "All",
      ...CATEGORY_OPTIONS.filter((item) =>
        available.has(item)
      ),
    ];
  }, [products]);

  // ========================================
  // FILTER + SORT
  // ========================================

  const filteredProducts = useMemo(() => {
    return products
      .filter((product) => {
        const matchesCategory =
          category === "All" ||
          getCategoryLabel(product.category) === category;

        const price = Number(product.price_inr);

        const matchesPrice =
          !Number.isFinite(price) || price <= maxPrice;

        return matchesCategory && matchesPrice;
      })
      .sort((a, b) => {
        if (sortBy === "price-low") {
          return Number(a.price_inr || 0) - Number(b.price_inr || 0);
        }

        if (sortBy === "price-high") {
          return Number(b.price_inr || 0) - Number(a.price_inr || 0);
        }

        if (sortBy === "rating") {
          return Number(b.rating || 0) - Number(a.rating || 0);
        }

        return Number(b.hybrid_score || 0) - Number(a.hybrid_score || 0);
      });
  }, [products, category, maxPrice, sortBy]);

  // ========================================
  // SIMILAR PRODUCTS
  // ========================================

  const similarProducts = useMemo(() => {
    if (!selectedProduct) return [];

    const selectedCategory = getCategoryLabel(selectedProduct.category);
    const selectedBrand = String(
      selectedProduct.brand || ""
    ).toLowerCase();

    const selectedId = getProductId(selectedProduct);

    return products
      .filter(
        (product) => getProductId(product) !== selectedId
      )
      .map((product) => {
        let similarity = 0;

        if (
          getCategoryLabel(product.category) === selectedCategory
        ) {
          similarity += 2;
        }

        if (
          selectedBrand &&
          String(product.brand || "").toLowerCase() === selectedBrand
        ) {
          similarity += 1;
        }

        return { ...product, similarity };
      })
      .filter((product) => product.similarity > 0)
      .sort((a, b) => {
        if (b.similarity !== a.similarity) {
          return b.similarity - a.similarity;
        }

        return (
          Number(b.hybrid_score || 0) -
          Number(a.hybrid_score || 0)
        );
      })
      .slice(0, 4);
  }, [products, selectedProduct]);

  // ========================================
  // WISHLIST PRODUCT RESOLUTION
  // ========================================

  const resolvedWishlistProducts = useMemo(() => {
    const allProducts = [
      ...wishlistProducts,
      ...products,
      ...recommendations,
    ];

    const uniqueProducts = new Map();

    allProducts.forEach((product) => {
      const id = getProductId(product);

      if (id && wishlist.includes(id)) {
        uniqueProducts.set(id, product);
      }
    });

    return Array.from(uniqueProducts.values());
  }, [wishlistProducts, products, recommendations, wishlist]);

  // ========================================
  // RESET FILTERS
  // ========================================

  const clearFilters = () => {
    setCategory("All");
    setMaxPrice(100000);
    setSortBy("relevance");
  };

  const detectedIntent = products[0]?.detected_intent || "general";

  // ========================================
  // SEARCH PAGE
  // ========================================

  const renderSearchPage = () => (
    <>
      {selectedProduct ? (
        <ProductDetails
          product={selectedProduct}
          similarProducts={similarProducts}
          wishlist={wishlist}
          onToggleWishlist={toggleWishlist}
          onBack={() => {
            trackedViewRef.current = null;
            setSelectedProduct(null);
          }}
          onViewDetails={handleViewDetails}
        />
      ) : (
        <>
          <section className="hero">
            <div className="hero-badge">
              <Sparkles size={14} />
              AI-POWERED PRODUCT DISCOVERY
            </div>

            <h1>
              Discover products.
              <br />
              <span>Search smarter.</span>
            </h1>

            <p>
              Find relevant products using semantic understanding,
              keyword retrieval and hybrid ranking.
            </p>

            <form
              className="search-box"
              onSubmit={(event) => {
                event.preventDefault();
                handleSearch();
              }}
            >
              <Search size={21} />

              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Try wireless headphones, gaming laptop, books..."
                aria-label="Search products"
              />

              {query && (
                <button
                  type="button"
                  className="clear-query"
                  onClick={() => setQuery("")}
                  aria-label="Clear search"
                >
                  <X size={17} />
                </button>
              )}

              <button type="submit" disabled={loading}>
                {loading ? "Searching..." : "Search"}
                {!loading && <ArrowUpRight size={16} />}
              </button>
            </form>

            <div className="suggestions">
              <span>Popular searches:</span>

              {[
                "wireless headphones",
                "gaming laptop",
                "books",
                "bluetooth speaker",
              ].map((item) => (
                <button
                  key={item}
                  type="button"
                  onClick={() => handleSearch(item)}
                  disabled={loading}
                >
                  {item}
                </button>
              ))}
            </div>

            <div className="hero-capabilities">
              <span>
                <CheckCircle2 size={14} /> Semantic search
              </span>

              <span>
                <CheckCircle2 size={14} /> BM25 + TF-IDF
              </span>

              <span>
                <CheckCircle2 size={14} /> Hybrid ranking
              </span>
            </div>
          </section>

          <section className="results-section">
            <div className="results-heading">
              <div>
                <span className="section-label">PRODUCT EXPLORER</span>

                <h2>
                  {searched ? "Search Results" : "Start Exploring"}
                </h2>

                <p>
                  {searched
                    ? `${filteredProducts.length} of ${products.length} products shown`
                    : "Search for something you want to discover."}
                </p>
              </div>

              {searched && products.length > 0 && (
                <div className="sort-control">
                  <SlidersHorizontal size={18} />

                  <select
                    value={sortBy}
                    onChange={(event) =>
                      setSortBy(event.target.value)
                    }
                    aria-label="Sort products"
                  >
                    <option value="relevance">Most Relevant</option>
                    <option value="rating">Highest Rated</option>
                    <option value="price-low">Price: Low to High</option>
                    <option value="price-high">Price: High to Low</option>
                  </select>
                </div>
              )}
            </div>

            {searched && products.length > 0 && (
              <>
                <div className="search-insight">
                  <div className="insight-icon">
                    <Sparkles size={19} />
                  </div>

                  <div>
                    <strong>Search intent detected</strong>

                    <p>
                      Your query was classified as{" "}
                      <b>{detectedIntent.replaceAll("_", " ")}</b>.
                    </p>
                  </div>

                  <span className="intent-tag">
                    {detectedIntent}
                  </span>
                </div>

                <div className="filter-row">
                  <div className="category-filters">
                    {categories.map((item) => (
                      <button
                        key={item}
                        type="button"
                        className={category === item ? "active" : ""}
                        onClick={() => setCategory(item)}
                      >
                        {item}
                      </button>
                    ))}
                  </div>

                  <div className="price-filter">
                    <label htmlFor="maxPrice">
                      Max price: {formatPrice(maxPrice)}
                    </label>

                    <input
                      id="maxPrice"
                      type="range"
                      min="500"
                      max="100000"
                      step="500"
                      value={maxPrice}
                      onChange={(event) =>
                        setMaxPrice(Number(event.target.value))
                      }
                    />
                  </div>

                  <button
                    type="button"
                    className="reset-filters"
                    onClick={clearFilters}
                  >
                    <RotateCcw size={14} />
                    Reset
                  </button>
                </div>
              </>
            )}

            {loading ? (
              <div className="loading-state">
                <RefreshCw className="spin" size={35} />

                <h3>Finding the best matches...</h3>

                <p>
                  Semantic search, TF-IDF, BM25 and hybrid ranking
                  are working on your query.
                </p>
              </div>
            ) : filteredProducts.length > 0 ? (
              <div className="product-grid">
                {filteredProducts.map((product, index) => (
                  <ProductCard
                    key={getProductId(product)}
                    product={product}
                    index={index}
                    wishlist={wishlist}
                    onToggleWishlist={toggleWishlist}
                    onViewDetails={handleViewDetails}
                  />
                ))}
              </div>
            ) : (
              <div className="empty-state">
                <PackageSearch size={48} />

                <h3>
                  {searched
                    ? "No matching products found"
                    : "Ready to discover?"}
                </h3>

                <p>
                  {searched
                    ? "Try another query or reset your filters."
                    : "Enter a product name in the search box above."}
                </p>

                {searched && products.length > 0 && (
                  <button
                    type="button"
                    className="reset-empty-button"
                    onClick={clearFilters}
                  >
                    Reset filters
                  </button>
                )}
              </div>
            )}
          </section>
        </>
      )}
    </>
  );

  // ========================================
  // MAIN RENDER
  // ========================================

  return (
    <DashboardLayout
      activeView={activeView}
      onNavigate={handleNavigate}
      backendOnline={backendOnline}
      wishlistCount={wishlist.length}
    >
      {error && (
        <div className="error-message">
          <AlertCircle size={19} />
          <span>{error}</span>

          <button
            type="button"
            onClick={() => setError("")}
          >
            <X size={16} />
          </button>
        </div>
      )}

      {activeView === "overview" && (
        <DashboardOverview
          backendOnline={backendOnline}
          wishlistCount={wishlist.length}
          recommendations={recommendations}
          recommendationsLoading={recommendationsLoading}
          onNavigate={handleNavigate}
        />
      )}

      {activeView === "search" && renderSearchPage()}

      {activeView === "recommendations" && (
        <PersonalizedRecommendations
          products={recommendations}
          loading={recommendationsLoading}
          error={recommendationsError}
          personalizationActive={personalizationActive}
          wishlist={wishlist}
          onToggleWishlist={toggleWishlist}
          onViewDetails={(product) =>
            handleViewDetails(product, true)
          }
          onRefresh={loadRecommendations}
        />
      )}

      {activeView === "wishlist" && (
        <section className="wishlist-page">
          <div className="results-heading">
            <div>
              <span className="section-label">YOUR COLLECTION</span>
              <h2>My Wishlist</h2>
              <p>
                {wishlist.length} saved products
              </p>
            </div>
          </div>

          {wishlistLoading ? (
            <div className="loading-state">
              <RefreshCw className="spin" size={30} />
              <h3>Loading wishlist...</h3>
            </div>
          ) : resolvedWishlistProducts.length > 0 ? (
            <div className="product-grid">
              {resolvedWishlistProducts.map((product, index) => (
                <ProductCard
                  key={getProductId(product)}
                  product={product}
                  index={index}
                  wishlist={wishlist}
                  onToggleWishlist={toggleWishlist}
                  onViewDetails={handleViewDetails}
                />
              ))}
            </div>
          ) : (
            <div className="empty-state">
              <Heart size={42} />

              <h3>Your wishlist is empty</h3>

              <p>
                Explore products and save the ones you like.
              </p>

              <button
                type="button"
                className="reset-empty-button"
                onClick={() => handleNavigate("search")}
              >
                Explore Products
              </button>
            </div>
          )}
        </section>
      )}

      {activeView === "analytics" && (
        <AnalyticsDashboard visitorId={visitorId} />
      )}

      {activeView === "assistant" && (
        <AIAssistantPage onSearch={handleSearch} />
      )}

      <footer className="dashboard-footer">
        <div>
          <strong>NovaFind</strong>
          <p>
            Multimodal Semantic Search & Hybrid Recommendation Engine
          </p>
        </div>

        <span>AI Engineering Portfolio Project</span>
      </footer>
    </DashboardLayout>
  );
}

export default App;
