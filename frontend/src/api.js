/**
 * API client for the Fake News Detector backend.
 *
 * All requests are proxied through Vite's dev server to avoid CORS during development.
 * In production, set VITE_API_BASE_URL to your backend URL.
 */

const BASE_URL = import.meta.env.VITE_API_BASE_URL || '';

/**
 * Submit an article for fake/real classification.
 *
 * @param {string} title - Article headline (may be empty)
 * @param {string} text  - Article body text
 * @returns {Promise<Object>} Prediction result with label, confidence, display_text, top_features
 */
export async function predict(title, text) {
  const response = await fetch(`${BASE_URL}/predict`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title: title.trim(), text: text.trim() }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `Server error: ${response.status}`);
  }

  return response.json();
}

/**
 * Fetch training evaluation metrics from the backend.
 *
 * @returns {Promise<Object>} Metrics object with accuracy, precision, recall, f1, etc.
 */
export async function fetchMetrics() {
  const response = await fetch(`${BASE_URL}/model/metrics`);
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `Server error: ${response.status}`);
  }
  return response.json();
}

/**
 * Submit user feedback on a prediction.
 *
 * @param {number} articleId - The article_id returned by /predict
 * @param {boolean} isCorrect - True if the model was right
 * @param {string|null} comment - Optional comment
 * @returns {Promise<Object>} Feedback confirmation
 */
export async function submitFeedback(articleId, isCorrect, comment = null) {
  const response = await fetch(`${BASE_URL}/feedback`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ article_id: articleId, is_correct: isCorrect, comment }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `Server error: ${response.status}`);
  }
  return response.json();
}
