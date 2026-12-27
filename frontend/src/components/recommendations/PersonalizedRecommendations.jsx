
import { useEffect, useState } from "react";

import {
  Sparkles,
  Heart,
  Star,
  ArrowUpRight,
  RefreshCw,
  PackageSearch,
  TrendingUp,
} from "lucide-react";

import {
  getPersonalizedRecommendations,
  trackEvent,
} from "../../services/api";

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

function ProductImage({ src, alt }) {
  const [failed, setFailed] = useState(false);

  if (!src || failed) {
    return (
      <div className="image-placeholder">
        <PackageSearch size={35} />
        <span>Image unavailable</span>
      </div>
    );
  }

  return (
    <img
      src={src}
      alt={alt || "Product"}
      loading="lazy"
      onError={() => setFailed(true)}
    />
  );
}

function PersonalizedRecommendations({
  visitorId,
  wishlist,
  onToggleWishlist,
  onViewDetails,
  refreshKey = 0,
}) {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [personalizationActive, setPersonalizationActive] =
    useState(false);

  const loadRecommendations = async () => {
    setLoading(true);
    setError("");

    try {
      const data = await getPersonalizedRecommendations(
        visitorId,
        10
      );

      setProducts(
        Array.isArray(data.results) ? data.results : []
      );

      setPersonalizationActive(
        Boolean(data.personalization_active)
      );
    } catch (err) {
      setError(
        err.message || "Unable to load recommendations."
      );
      setProducts([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let active = true;

    const load = async () => {
      setLoading(true);
      setError("");

      try {
        const data = await getPersonalizedRecommendations(
          visitorId,
          10
        );

        if (!active) return;

        setProducts(
          Array.isArray(data.results) ? data.results : []
        );

        setPersonalizationActive(
          Boolean(data.personalization_active)
        );
      } catch (err) {
        if (!active) return;

        setError(
          err.message || "Unable to load recommendations."
        );

        setProducts([]);
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    if (visitorId) {
      load();
    }

    return () => {
      active = false;
    };
  }, [visitorId, refreshKey]);

  const handleRecommendationClick = async (product) => {
    try {
      await trackEvent({
        visitor_id: visitorId,
        event_type: "recommendation_click",
        product_id: String(
          product.product_id || product.title
        ),
        category: product.category || "Other",
      });
    } catch (err) {
      console.error(
        "Recommendation tracking failed:",
        err
      );
    }

    onViewDetails(product);
  };

  return (
    <section className="recommendation-section personalized-section">
      <div className="recommendation-heading">
        <div>
          <span className="section-label">
            AI PERSONALIZED DISCOVERY
          </span>

          <h2>Recommended For You</h2>

          <p>
            Product suggestions based on your searches,
            browsing activity and saved products.
          </p>
        </div>

        <button
          type="button"
          className="recommendation-refresh"
          onClick={loadRecommendations}
          disabled={loading}
          aria-label="Refresh recommendations"
          title="Refresh recommendations"
        >
          <RefreshCw
            size={19}
            className={loading ? "spin" : ""}
          />
        </button>
      </div>

      {personalizationActive && !loading && (
        <div className="personalization-status">
          <Sparkles size={15} />
          Personalized using your activity
        </div>
      )}

      {!personalizationActive && !loading && products.length > 0 && (
        <div className="personalization-status">
          <TrendingUp size={15} />
          Popular picks to get you started
        </div>
      )}

      {loading ? (
        <div className="loading-state">
          <RefreshCw className="spin" size={30} />
          <h3>Finding products for you...</h3>
          <p>
            Analyzing your preferences and product activity.
          </p>
        </div>
      ) : error ? (
        <div className="empty-state">
          <PackageSearch size={38} />
          <h3>Recommendations unavailable</h3>
          <p>{error}</p>

          <button
            type="button"
            className="reset-empty-button"
            onClick={loadRecommendations}
          >
            Try again
          </button>
        </div>
      ) : products.length > 0 ? (
        <div className="product-grid">
          {products.map((product, index) => {
            const productId = String(
              product.product_id || product.title
            );

            const isFavorite = wishlist.includes(productId);

            return (
              <article
                className="product-card"
                key={productId}
              >
                <div className="product-image">
                  <ProductImage
                    src={product.image_url}
                    alt={product.title}
                  />

                  <span className="match-badge">
                    <Sparkles size={12} />
                    Pick #{index + 1}
                  </span>

                  <button
                    type="button"
                    className={`wishlist-button ${
                      isFavorite ? "favorite" : ""
                    }`}
                    aria-label={
                      isFavorite
                        ? "Remove from wishlist"
                        : "Add to wishlist"
                    }
                    onClick={() => onToggleWishlist(product)}
                  >
                    <Heart
                      size={18}
                      fill={
                        isFavorite ? "currentColor" : "none"
                      }
                    />
                  </button>
                </div>

                <div className="product-info">
                  <span className="product-brand">
                    {product.brand || "Featured Product"}
                  </span>

                  <h3 title={product.title}>
                    {product.title}
                  </h3>

                  <div className="rating-row">
                    <Star size={15} fill="currentColor" />
                    <strong>{product.rating ?? "N/A"}</strong>
                    <span>
                      ({Number(
                        product.rating_count || 0
                      ).toLocaleString("en-IN")} reviews)
                    </span>
                  </div>

                  <div className="price-row">
                    <strong>
                      {formatPrice(product.price_inr)}
                    </strong>
                  </div>

                  {Array.isArray(
                    product.recommendation_reasons
                  ) &&
                    product.recommendation_reasons.length > 0 && (
                      <div className="recommendation-reasons">
                        {product.recommendation_reasons
                          .slice(0, 2)
                          .map((reason, reasonIndex) => (
                            <span key={reasonIndex}>
                              {reason}
                            </span>
                          ))}
                      </div>
                    )}

                  <button
                    type="button"
                    className="view-product-button"
                    onClick={() =>
                      handleRecommendationClick(product)
                    }
                  >
                    Explore Product
                    <ArrowUpRight size={16} />
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <div className="empty-state">
          <PackageSearch size={42} />
          <h3>No recommendations yet</h3>
          <p>
            Search for products and explore a few items.
            Your recommendations will improve as activity is collected.
          </p>
        </div>
      )}
    </section>
  );
}

export default PersonalizedRecommendations;
