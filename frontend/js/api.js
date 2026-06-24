import { appState } from "./state.js";

const BASE_URL = "http://127.0.0.1:8000";

/**
 * Standard fetch helper handling response parsing and global error state dispatching.
 */
async function request(endpoint, options = {}) {
  const url = `${BASE_URL}${endpoint}`;
  
  const headers = {
    "Content-Type": "application/json",
    ...options.headers
  };
  
  const config = {
    ...options,
    headers
  };
  
  try {
    const response = await fetch(url, config);
    
    if (!response.ok) {
      let errorDetail = `HTTP error! Status: ${response.status}`;
      try {
        const errorData = await response.json();
        errorDetail = errorData.detail || errorDetail;
      } catch (jsonErr) {
        // Failed to parse JSON error details, fallback to status code
      }
      throw new Error(errorDetail);
    }
    
    if (response.status === 204) {
      return null;
    }
    
    return await response.json();
  } catch (error) {
    console.error(`API Client Error on request to '${endpoint}':`, error);
    appState.set("errorMessage", error.message);
    throw error;
  }
}

export const api = {
  /**
   * Fetches dashboard statistics.
   * GET /api/dashboard
   */
  async fetchDashboard() {
    return await request("/api/dashboard");
  },
  
  /**
   * Fetches trades lists.
   * GET /api/trades
   */
  async fetchTrades() {
    return await request("/api/trades");
  },
  
  /**
   * Submits a new trade log to initiate multi-stage agent pipeline.
   * POST /api/trades
   */
  async submitTrade(journalText, rMultiple) {
    return await request("/api/trades", {
      method: "POST",
      body: JSON.stringify({
        journal_text: journalText,
        r_multiple: parseFloat(rMultiple)
      })
    });
  },
  
  /**
   * Fetches playbook entries.
   * GET /api/playbook
   */
  async fetchPlaybook(status = null) {
    const query = status ? `?status=${encodeURIComponent(status)}` : "";
    return await request(`/api/playbook${query}`);
  },
  
  /**
   * Fetches version bump changelogs.
   * GET /api/evolution
   */
  async fetchEvolution() {
    return await request("/api/evolution");
  },
  
  /**
   * Fetches research hypotheses.
   * GET /api/hypotheses
   */
  async fetchHypotheses() {
    return await request("/api/hypotheses");
  },
  
  /**
   * Formulates a new hypothesis from raw observations.
   * POST /api/hypotheses
   */
  async submitHypothesis(observation) {
    return await request("/api/hypotheses", {
      method: "POST",
      body: JSON.stringify({
        observation: observation
      })
    });
  },
  
  /**
   * Fetches the current settings summary.
   * GET /api/settings
   */
  async fetchSettings() {
    return await request("/api/settings");
  },

  /**
   * Updates threshold controls or simulation flags.
   * POST /api/settings
   */
  async updateSettings(settings) {
    return await request("/api/settings", {
      method: "POST",
      body: JSON.stringify(settings)
    });
  },
  
  /**
   * Resets database back to Decision Intelligence seed baseline.
   * POST /api/reset
   */
  async resetDatabase() {
    return await request("/api/reset", {
      method: "POST"
    });
  }
};
