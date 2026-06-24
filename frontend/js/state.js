/**
 * Central State Store using a Publish/Subscribe pattern.
 * Manages global views, API caches, loader states, and ingestion logs.
 */
class StateStore {
  constructor() {
    this.state = {
      // Current View state (managed by SPA router)
      currentView: "dashboard",

      // Cached Database Records
      dashboardData: null,
      trades: [],
      playbook: [],
      evolution: [],
      hypotheses: [],
      config: null,

      // Live Trade Ingestion Pipeline State
      pipelineActive: false,
      pipelineStage: 0,
      pipelineLogs: [],
      lastAnalysisResult: null,

      // Component loader indicators
      loadingStates: {
        dashboard: false,
        trades: false,
        playbook: false,
        hypotheses: false,
        evolution: false,
        settings: false
      },
      
      // Global error banner state
      errorMessage: null
    };

    // Subscriptions mapped by property keys
    this.subscribers = {};
  }

  /**
   * Subscribe to property changes.
   * @param {string} key - State property to watch
   * @param {function} callback - Function called with (newValue, oldValue)
   * @returns {function} Unsubscribe callback
   */
  subscribe(key, callback) {
    if (!this.subscribers[key]) {
      this.subscribers[key] = [];
    }
    this.subscribers[key].push(callback);

    // Return an unsubscribe handler
    return () => {
      this.subscribers[key] = this.subscribers[key].filter(cb => cb !== callback);
    };
  }

  /**
   * Set state property value and trigger change events.
   * @param {string} key - Property key to modify
   * @param {any} value - New property value
   */
  set(key, value) {
    const oldValue = this.state[key];
    this.state[key] = value;

    if (this.subscribers[key]) {
      this.subscribers[key].forEach(callback => {
        try {
          callback(value, oldValue);
        } catch (err) {
          console.error(`Error in subscriber callback for key "${key}":`, err);
        }
      });
    }
  }

  /**
   * Get current state property value.
   * @param {string} key - Property key to retrieve
   * @returns {any} Current value
   */
  get(key) {
    return this.state[key];
  }

  /**
   * Helper to set nested page loading status.
   * @param {string} view - View name
   * @param {boolean} isLoading - Loading state
   */
  setLoading(view, isLoading) {
    const oldLoading = { ...this.state.loadingStates };
    this.state.loadingStates[view] = isLoading;
    
    if (this.subscribers["loadingStates"]) {
      this.subscribers["loadingStates"].forEach(callback => callback(this.state.loadingStates, oldLoading));
    }
  }

  /**
   * Get current page loading status.
   * @param {string} view - View name
   * @returns {boolean} Loading state
   */
  isLoading(view) {
    return this.state.loadingStates[view] || false;
  }
}

export const appState = new StateStore();
