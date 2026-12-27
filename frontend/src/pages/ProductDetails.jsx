
import {
  ArrowLeft,
  Star,
  ShoppingBag,
  ShieldCheck,
  TrendingUp,
  Sparkles,
  Package,
} from "lucide-react";

import "./ProductDetails.css";

function ProductDetails({ product, products = [], onBack, onSelectProduct }) {
  if (!product) return null;

  const formatPrice = (price) => {
    if (price === null || price === undefined) {
      return "Price unavailable";
    }

    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 0,
    }).format(price);
  };

  const productCategory = (product.category || "")
    .split(">")
    .slice(-1)[0]
    ?.trim();

  const similarProducts = products
    .filter((item) => item.product_id !== product.product_id)
    .map((item) => {
      const sameCategory =
        item.category === product.category ||
        (item.category || "").split(">").slice(-1)[0]?.trim() ===
          productCategory;

      return { ...item, similarity: sameCategory ? 2 : 0 };
    })
    .filter((item) => item.similarity > 0)
    .slice(0, 4);

  return (
    <main className="details-page">
      <button className="back-button" onClick={onBack}>
        <ArrowLeft size={18} />
        Back to search results
      </button>

      <div className="details-breadcrumb">
        Home / Products / {productCategory || "Product"}
      </div>

      <section className="details-layout">
        <div className="details-image">
          {product.image_url ? (
            <img src={product.image_url} alt={product.title} />
          ) : (
            <Package size={70} />
          )}

          <span className="details-image-badge">
            <Sparkles size={13} />
            Search Match
          </span>
        </div>

        <div className="details-content">
          <span className="details-brand">
            {product.brand || "Featured Product"}
          </span>

          <h1>{product.title}</h1>

          <div className="details-rating">
            <Star size={18} fill="currentColor" />
            <strong>{product.rating ?? "N/A"}</strong>
            <span>
              ({Number(product.rating_count || 0).toLocaleString("en-IN")} reviews)
            </span>
          </div>

          <div className="details-price">
            <h2>{formatPrice(product.price_inr)}</h2>

            {product.price_usd != null && (
              <span>${Number(product.price_usd).toFixed(2)} USD</span>
            )}

            <p>
              INR amount is an illustrative currency conversion, not a verified
              Amazon India selling price.
            </p>
          </div>

          <div className="details-divider" />

          <div className="details-information">
            <div>
              <span>Brand</span>
              <strong>{product.brand || "Not available"}</strong>
            </div>

            <div>
              <span>Category</span>
              <strong>{productCategory || "General"}</strong>
            </div>

            <div>
              <span>Product ID</span>
              <strong>{product.product_id || "Not available"}</strong>
            </div>
          </div>

          <div className="details-category">
            <strong>Full Category</strong>
            <p>{product.category || "Category not available"}</p>
          </div>

          <div className="details-relevance">
            <TrendingUp size={17} />
            Hybrid Search Score:
            <strong>
              {Number(product.hybrid_score || 0).toFixed(5)}
            </strong>
          </div>

          <div className="details-note">
            <ShieldCheck size={19} />
            <span>
              Product information is based on the available research dataset.
              Current stock and seller availability are not verified.
            </span>
          </div>
        </div>
      </section>

      <section className="similar-section">
        <div className="similar-heading">
          <div>
            <span>DISCOVER MORE</span>
            <h2>Similar Products</h2>
            <p>Explore more products from the same category.</p>
          </div>

          <ShoppingBag size={27} />
        </div>

        {similarProducts.length > 0 ? (
          <div className="similar-grid">
            {similarProducts.map((item) => (
              <button
                className="similar-card"
                key={item.product_id}
                onClick={() => onSelectProduct(item)}
              >
                <div className="similar-image">
                  {item.image_url ? (
                    <img src={item.image_url} alt={item.title} />
                  ) : (
                    <Package size={35} />
                  )}
                </div>

                <div className="similar-info">
                  <strong>{item.brand || "Featured Product"}</strong>
                  <h3>{item.title}</h3>

                  <div className="similar-price">
                    {formatPrice(item.price_inr)}
                  </div>

                  <div className="similar-rating">
                    <Star size={13} fill="currentColor" />
                    {item.rating ?? "N/A"}
                  </div>
                </div>
              </button>
            ))}
          </div>
        ) : (
          <div className="no-similar">
            No similar products found in the current search results.
            Try a broader search to discover more products.
          </div>
        )}
      </section>
    </main>
  );
}

export default ProductDetails;
