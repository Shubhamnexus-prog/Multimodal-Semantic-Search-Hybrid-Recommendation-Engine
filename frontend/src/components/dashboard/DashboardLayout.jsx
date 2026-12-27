
import {
  LayoutDashboard,
  Search,
  Sparkles,
  Heart,
  BarChart3,
  Bot,
  ShoppingBag,
  Bell,
  Menu,
  X,
  Activity,
  ChevronRight,
} from "lucide-react";

import { useState } from "react";
import "./DashboardLayout.css";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "search", label: "AI Product Search", icon: Search },
  { id: "recommendations", label: "Recommendations", icon: Sparkles },
  { id: "wishlist", label: "My Wishlist", icon: Heart },
  { id: "analytics", label: "Analytics", icon: BarChart3 },
];

export default function DashboardLayout({
  activeView,
  onNavigate,
  backendOnline,
  wishlistCount,
  children,
}) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const navigate = (view) => {
    onNavigate(view);
    setMobileOpen(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <div className="dashboard-layout">
      {mobileOpen && (
        <button
          className="dashboard-mobile-overlay"
          aria-label="Close navigation"
          onClick={() => setMobileOpen(false)}
        />
      )}

      <aside className={`dashboard-sidebar ${mobileOpen ? "mobile-open" : ""}`}>
        <div className="dashboard-brand">
          <div className="dashboard-brand-icon">
            <ShoppingBag size={23} />
          </div>

          <div>
            <strong>NovaFind</strong>
            <span>AI Discovery Platform</span>
          </div>

          <button
            className="dashboard-mobile-close"
            onClick={() => setMobileOpen(false)}
            aria-label="Close menu"
          >
            <X size={20} />
          </button>
        </div>

        <div className="dashboard-workspace">
          <span className="dashboard-workspace-label">WORKSPACE</span>

          <nav className="dashboard-nav">
            {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                type="button"
                className={`dashboard-nav-item ${
                  activeView === id ? "active" : ""
                }`}
                onClick={() => navigate(id)}
              >
                <Icon size={19} />
                <span>{label}</span>

                {id === "wishlist" && wishlistCount > 0 && (
                  <small>{wishlistCount}</small>
                )}

                {activeView === id && (
                  <ChevronRight className="dashboard-nav-arrow" size={16} />
                )}
              </button>
            ))}
          </nav>
        </div>

        <div className="dashboard-assistant-card">
          <div className="dashboard-assistant-icon">
            <Bot size={21} />
          </div>

          <strong>AI Shopping Assistant</strong>
          <p>Get intelligent product discovery assistance.</p>

          <button
            type="button"
            onClick={() => navigate("assistant")}
          >
            Open Assistant <ChevronRight size={15} />
          </button>
        </div>

        <div className="dashboard-sidebar-footer">
          <div className="dashboard-engine-indicator">
            <span className={backendOnline ? "online" : "offline"} />
            <span>{backendOnline ? "Backend Connected" : "Backend Offline"}</span>
          </div>

          <span className="dashboard-version">NovaFind · Portfolio Edition</span>
        </div>
      </aside>

      <div className="dashboard-main">
        <header className="dashboard-topbar">
          <div className="dashboard-topbar-left">
            <button
              type="button"
              className="dashboard-menu-button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={22} />
            </button>

            <div>
              <span className="dashboard-breadcrumb">NovaFind</span>
              <h2>
                {activeView === "overview" && "Overview"}
                {activeView === "search" && "AI Product Search"}
                {activeView === "recommendations" && "Recommendations"}
                {activeView === "wishlist" && "My Wishlist"}
                {activeView === "analytics" && "Analytics"}
                {activeView === "assistant" && "AI Assistant"}
              </h2>
            </div>
          </div>

          <div className="dashboard-topbar-right">
            <div className={`dashboard-status ${backendOnline ? "online" : "offline"}`}>
              <Activity size={15} />
              {backendOnline ? "Engine Online" : "Engine Offline"}
            </div>

            <button
              type="button"
              className="dashboard-notification"
              title="Notifications are not configured"
              aria-label="Notifications"
            >
              <Bell size={19} />
            </button>

            <div className="dashboard-avatar">NF</div>
          </div>
        </header>

        <main className="dashboard-content">
          {children}
        </main>
      </div>
    </div>
  );
}
