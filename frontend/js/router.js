import { appState } from "./state.js";
import { destroyDashboardCharts } from "./charts.js";

/**
 * Single Page Application Router.
 * Listens to state changes for 'currentView' to swap page containers and trigger page controllers.
 */
class Router {
  constructor() {
    this.routes = {};
  }

  /**
   * Register an initialization hook for a specific view.
   * @param {string} viewName - Name of the view (e.g. 'dashboard')
   * @param {function} initCallback - Callback executed when the view mounts
   */
  registerRoute(viewName, initCallback) {
    this.routes[viewName] = initCallback;
  }

  /**
   * Initializes the router, binds event listeners, and mounts the default view.
   */
  init() {
    // 1. Subscribe to view changes in global state
    appState.subscribe("currentView", (newView) => {
      this.renderView(newView);
    });

    // 2. Bind click events on sidebar elements with 'data-view' attributes
    document.querySelectorAll("[data-view]").forEach(navElement => {
      navElement.addEventListener("click", (e) => {
        e.preventDefault();
        const targetView = navElement.getAttribute("data-view");
        appState.set("currentView", targetView);
      });
    });

    // 3. Mount initial view
    const initialView = appState.get("currentView") || "dashboard";
    this.renderView(initialView);
  }

  /**
   * Performs the actual page swap and runs the page's controller hooks.
   * @param {string} viewName - View name to display
   */
  renderView(viewName) {
    // Destroy active charts to prevent canvas overlaps/memory leaks
    destroyDashboardCharts();

    // Update active highlight classes on navigation links
    document.querySelectorAll("[data-view]").forEach(navElement => {
      const targetView = navElement.getAttribute("data-view");
      if (targetView === viewName) {
        navElement.parentElement.classList.add("active");
      } else {
        navElement.parentElement.classList.remove("active");
      }
    });

    // Swap visible page container classes
    document.querySelectorAll(".page-view").forEach(pageView => {
      const viewId = pageView.getAttribute("id");
      if (viewId === `${viewName}-view`) {
        pageView.classList.add("active");
      } else {
        pageView.classList.remove("active");
      }
    });

    // Trigger page-specific data fetching controller
    if (this.routes[viewName]) {
      try {
        this.routes[viewName]();
      } catch (err) {
        console.error(`Failed to trigger route initialization callback for '${viewName}':`, err);
      }
    }
  }
}

export const router = new Router();
