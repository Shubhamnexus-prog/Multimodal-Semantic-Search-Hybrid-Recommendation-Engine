
import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

// ==========================================
// ERROR HANDLER
// ==========================================

const handleApiError = (error, fallback) => {
  const message =
    error.response?.data?.detail ||
    error.message ||
    fallback;

  throw new Error(message);
};

// ==========================================
// PRODUCT SEARCH
// ==========================================

export const searchProducts = async (
  query,
  topK = 10,
  visitorId = null
) => {
  if (!query || !query.trim()) {
    throw new Error("Please enter a product search query.");
  }

  try {
    const response = await api.post("/api/search/", {
      query: query.trim(),
      top_k: topK,
      visitor_id: visitorId,
    });

    return response.data;
  } catch (error) {
    handleApiError(error, "Unable to search products.");
  }
};

// ==========================================
// BACKEND HEALTH
// ==========================================

export const checkBackendHealth = async () => {
  try {
    const response = await api.get("/api/health");
    return response.data;
  } catch (error) {
    handleApiError(error, "Backend server is not reachable.");
  }
};

// ==========================================
// WISHLIST
// ==========================================

export const getWishlist = async (visitorId) => {
  try {
    const response = await api.get(
      `/api/wishlist/${encodeURIComponent(visitorId)}`
    );

    return response.data;
  } catch (error) {
    handleApiError(error, "Unable to load wishlist.");
  }
};

export const addToWishlist = async (visitorId, productId) => {
  try {
    const response = await api.post("/api/wishlist/", {
      visitor_id: visitorId,
      product_id: String(productId),
    });

    return response.data;
  } catch (error) {
    handleApiError(error, "Unable to save product.");
  }
};

export const removeFromWishlist = async (
  visitorId,
  productId
) => {
  try {
    const response = await api.delete(
      `/api/wishlist/${encodeURIComponent(visitorId)}/${encodeURIComponent(productId)}`
    );

    return response.data;
  } catch (error) {
    handleApiError(error, "Unable to remove product.");
  }
};

// ==========================================
// PRODUCT RECOMMENDATIONS
// ==========================================

export const getProductRecommendations = async (
  productId,
  topK = 8
) => {
  try {
    const response = await api.get(
      `/api/recommendations/product/${encodeURIComponent(productId)}`,
      {
        params: { top_k: topK },
      }
    );

    return response.data;
  } catch (error) {
    handleApiError(error, "Unable to load similar products.");
  }
};

// ==========================================
// PERSONALIZED RECOMMENDATIONS
// ==========================================

export const getPersonalizedRecommendations = async (
  visitorId,
  topK = 10
) => {
  try {
    const response = await api.get(
      `/api/recommendations/personalized/${encodeURIComponent(visitorId)}`,
      {
        params: { top_k: topK },
      }
    );

    return response.data;
  } catch (error) {
    handleApiError(error, "Unable to load personalized recommendations.");
  }
};

// ==========================================
// USER ACTIVITY TRACKING
// ==========================================

export const trackEvent = async (eventData) => {
  try {
    const response = await api.post("/api/events/", eventData);
    return response.data;
  } catch (error) {
    handleApiError(error, "Unable to track activity.");
  }
};

// ==========================================
// ANALYTICS
// ==========================================

export const getAnalytics = async (visitorId = null) => {
  try {
    const response = await api.get("/api/analytics/overview", {
      params: visitorId ? { visitor_id: visitorId } : {},
    });

    // Return the actual backend JSON payload, not Axios response.
    return response.data;
  } catch (error) {
    handleApiError(error, "Unable to load analytics.");
  }
};

export default api;
