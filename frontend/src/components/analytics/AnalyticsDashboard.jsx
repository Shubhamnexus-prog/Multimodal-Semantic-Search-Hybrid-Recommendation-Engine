
import { useCallback, useEffect, useState } from "react";

import {
  Activity,
  Search,
  Eye,
  MousePointerClick,
  Heart,
  RefreshCw,
  BarChart3,
  TrendingUp,
  AlertCircle,
  Clock,
  Database,
  UserRound,
} from "lucide-react";

import { getAnalytics } from "../../services/api";
import "./AnalyticsDashboard.css";

// ==========================================
// METRIC CARD
// ==========================================

const MetricCard = ({ icon: Icon, label, value, color, description }) => (
  <div className="analytics-metric-card">
    <div className={`analytics-metric-icon ${color}`}>
      <Icon size={22} />
    </div>

    <div>
      <p>{label}</p>

      <h2>
        {Number(value || 0).toLocaleString("en-IN")}
      </h2>

      {description && <small>{description}</small>}
    </div>
  </div>
);

// ==========================================
// ANALYTICS PANEL
// ==========================================

const AnalyticsPanel = ({
  title,
  subtitle,
  icon: Icon,
  items,
  color,
  labelKey,
  emptyMessage,
}) => {
  const maxValue = Math.max(
    1,
    ...items.map((item) => Number(item.count || 0))
  );

  return (
    <div className="analytics-panel">
      <div className="analytics-panel-heading">
        <div>
          <h3>
            <Icon size={18} />
            {title}
          </h3>

          <p>{subtitle}</p>
        </div>
      </div>

      {items.length > 0 ? (
        <div className="analytics-bars">
          {items.map((item, index) => {
            const count = Number(item.count || 0);
            const width = (count / maxValue) * 100;

            return (
              <div
                className="analytics-bar-row"
                key={`${item[labelKey] || "item"}-${index}`}
              >
                <div className="analytics-bar-label">
                  <span title={item[labelKey]}>
                    {item[labelKey] || "Unknown"}
                  </span>

                  <strong>
                    {count.toLocaleString("en-IN")}
                  </strong>
                </div>

                <div className="analytics-bar-track">
                  <div
                    className={`analytics-bar-fill ${color}`}
                    style={{ width: `${width}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <div className="analytics-empty">
          <Database size={25} />
          <p>{emptyMessage}</p>
        </div>
      )}
    </div>
  );
};

// ==========================================
// MAIN ANALYTICS DASHBOARD
// ==========================================

const AnalyticsDashboard = ({ visitorId }) => {
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [lastUpdated, setLastUpdated] = useState(null);

  // ========================================
  // LOAD ANALYTICS
  // ========================================

  const loadAnalytics = useCallback(async (manualRefresh = false) => {
    try {
      if (manualRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      setError("");

      // IMPORTANT:
      // getAnalytics() already returns response.data.
      // Do not use response.data again here.

      const data = await getAnalytics(visitorId);

      if (!data || typeof data !== "object") {
        throw new Error("Invalid analytics response from backend.");
      }

      if (data.success === false) {
        throw new Error("Backend could not load analytics.");
      }

      console.log("NovaFind Analytics API Response:", data);

      setAnalytics({
        total_events: Number(data.total_events || 0),
        total_searches: Number(data.total_searches || 0),
        total_product_views: Number(data.total_product_views || 0),
        recommendation_clicks: Number(data.recommendation_clicks || 0),
        wishlist_count: Number(data.wishlist_count || 0),

        top_queries: Array.isArray(data.top_queries)
          ? data.top_queries
          : [],

        category_distribution: Array.isArray(data.category_distribution)
          ? data.category_distribution
          : [],
      });

      setLastUpdated(new Date());
    } catch (err) {
      console.error("NovaFind Analytics Error:", err);

      setError(
        err.message || "Failed to load analytics."
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [visitorId]);

  // ========================================
  // INITIAL LOAD
  // ========================================

  useEffect(() => {
    loadAnalytics();

  }, [loadAnalytics]);

  // ========================================
  // SAFE DATA
  // ========================================

  const totalEvents = analytics?.total_events || 0;
  const totalSearches = analytics?.total_searches || 0;
  const productViews = analytics?.total_product_views || 0;
  const recommendationClicks = analytics?.recommendation_clicks || 0;
  const wishlistCount = analytics?.wishlist_count || 0;

  const topQueries = analytics?.top_queries || [];
  const categories = analytics?.category_distribution || [];

  // ========================================
  // LOADING STATE
  // ========================================

  if (loading) {
    return (
      <section className="analytics-dashboard">
        <div className="analytics-loading">
          <RefreshCw className="analytics-spin" size={30} />

          <h3>Loading Analytics</h3>

          <p>Fetching your NovaFind activity...</p>
        </div>
      </section>
    );
  }

  // ========================================
  // ERROR STATE
  // ========================================

  if (error && !analytics) {
    return (
      <section className="analytics-dashboard">
        <div className="analytics-error">
          <AlertCircle size={25} />

          <div>
            <strong>Analytics unavailable</strong>
            <p>{error}</p>
          </div>

          <button
            type="button"
            onClick={() => loadAnalytics(true)}
          >
            Try Again
          </button>
        </div>
      </section>
    );
  }

  // ========================================
  // MAIN UI
  // ========================================

  return (
    <section className="analytics-dashboard">

      {/* HEADER */}

      <div className="analytics-header">
        <div>
          <span className="analytics-eyebrow">
            <Activity size={14} />
            PERFORMANCE OVERVIEW
          </span>

          <h1>Search Analytics</h1>

          <p>
            Track searches, product engagement and user activity.
          </p>
        </div>

        <button
          type="button"
          className="analytics-refresh"
          onClick={() => loadAnalytics(true)}
          disabled={refreshing}
        >
          <RefreshCw
            size={16}
            className={refreshing ? "analytics-spin" : ""}
          />

          {refreshing ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      {/* REFRESH ERROR */}

      {error && (
        <div className="analytics-error">
          <AlertCircle size={18} />
          <span>{error}</span>
        </div>
      )}

      {/* ACTIVITY INFORMATION */}

      <div className="analytics-info-strip">
        <div>
          <UserRound size={17} />

          <span>
            Visitor ID:{" "}
            <strong>
              {visitorId ? `${visitorId.slice(0, 12)}...` : "All Visitors"}
            </strong>
          </span>
        </div>

        <div>
          <Clock size={17} />

          <span>
            Last updated:{" "}
            <strong>
              {lastUpdated
                ? lastUpdated.toLocaleTimeString("en-IN")
                : "Not available"}
            </strong>
          </span>
        </div>
      </div>

      {/* METRICS */}

      <div className="analytics-metrics-grid">

        <MetricCard
          icon={Activity}
          label="Total Events"
          value={totalEvents}
          color="purple"
          description="Recorded user activities"
        />

        <MetricCard
          icon={Search}
          label="Total Searches"
          value={totalSearches}
          color="blue"
          description="Product search requests"
        />

        <MetricCard
          icon={Eye}
          label="Product Views"
          value={productViews}
          color="orange"
          description="Products opened"
        />

        <MetricCard
          icon={MousePointerClick}
          label="Recommendation Clicks"
          value={recommendationClicks}
          color="pink"
          description="Recommendation engagement"
        />

        <MetricCard
          icon={Heart}
          label="Wishlist Products"
          value={wishlistCount}
          color="pink"
          description="Saved products"
        />

      </div>

      {/* ANALYTICS PANELS */}

      <div className="analytics-section-grid">

        <AnalyticsPanel
          title="Top Searches"
          subtitle="Your most frequently searched queries"
          icon={TrendingUp}
          items={topQueries}
          labelKey="query"
          color="purple-fill"
          emptyMessage="No search activity yet."
        />

        <AnalyticsPanel
          title="Category Distribution"
          subtitle="Product engagement by category"
          icon={BarChart3}
          items={categories}
          labelKey="category"
          color="blue-fill"
          emptyMessage="No category activity yet."
        />

      </div>

      {/* EMPTY ACTIVITY INFORMATION */}

      {totalEvents === 0 && (
        <div className="analytics-empty-state">
          <Activity size={30} />

          <h3>No activity recorded for this visitor</h3>

          <p>
            Search for products, open product details or save products
            to start generating analytics.
          </p>
        </div>
      )}

      {/* FOOTER */}

      <div className="analytics-footer">
        <Activity size={16} />

        Analytics are based on activity recorded by NovaFind.
      </div>

    </section>
  );
};

export default AnalyticsDashboard;
