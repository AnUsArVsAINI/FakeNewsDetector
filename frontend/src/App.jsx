/**
 * App — Root component for the Fake News Detector.
 *
 * Layout: dark mesh background, centered card, header with model metrics badge,
 * ArticleInput form, ResultCard, error/loading states.
 */

import React, { useState, useCallback } from 'react';
import ArticleInput from './components/ArticleInput';
import ResultCard from './components/ResultCard';
import { predict, submitFeedback } from './api';

// ── Metrics panel ──────────────────────────────────────────────────────────

function MetricsBadge({ metrics }) {
  if (!metrics) return null;
  return (
    <div className="flex items-center gap-3 flex-wrap justify-center">
      {[
        { label: 'Accuracy', value: `${(metrics.accuracy * 100).toFixed(1)}%` },
        { label: 'F1', value: metrics.f1?.toFixed(3) },
        { label: 'Precision', value: metrics.precision?.toFixed(3) },
        { label: 'Recall', value: metrics.recall?.toFixed(3) },
      ].map(({ label, value }) => (
        <div
          key={label}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white/5 border border-white/10 text-xs"
        >
          <span className="text-slate-500">{label}</span>
          <span className="font-mono font-semibold text-brand-300">{value}</span>
        </div>
      ))}
      <div className="text-xs text-slate-600 font-mono">
        TF-IDF + LogReg
      </div>
    </div>
  );
}

// ── Error banner ──────────────────────────────────────────────────────────

function ErrorBanner({ message, onDismiss }) {
  return (
    <div className="
      flex items-start gap-3 p-4 rounded-xl
      bg-red-950/40 border border-fake/30 text-red-300 text-sm
      animate-fade-in
    ">
      <svg className="w-5 h-5 flex-shrink-0 mt-0.5 text-fake" fill="currentColor" viewBox="0 0 20 20">
        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
      </svg>
      <div className="flex-1">
        <p className="font-semibold text-red-200">Analysis Failed</p>
        <p className="text-xs mt-1 text-red-400 leading-relaxed">{message}</p>
      </div>
      <button
        onClick={onDismiss}
        className="text-red-500 hover:text-red-300 transition-colors"
        aria-label="Dismiss error"
      >
        <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
          <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
        </svg>
      </button>
    </div>
  );
}

// ── Loading skeleton ───────────────────────────────────────────────────────

function LoadingSkeleton() {
  return (
    <div className="glass-card-lg p-6 space-y-4 animate-fade-in border border-white/10">
      <div className="space-y-2">
        <div className="h-6 w-36 rounded-full shimmer" />
        <div className="h-5 w-3/4 rounded shimmer" />
        <div className="h-4 w-full rounded shimmer" />
      </div>
      <div className="space-y-2">
        <div className="h-3 w-24 rounded shimmer" />
        <div className="h-2 w-full rounded-full shimmer" />
      </div>
      <div className="flex gap-2 flex-wrap">
        {[...Array(6)].map((_, i) => (
          <div key={i} className="h-7 w-20 rounded-lg shimmer" />
        ))}
      </div>
    </div>
  );
}

// ── Main App ───────────────────────────────────────────────────────────────

export default function App() {
  const [title, setTitle] = useState('');
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const [feedbackSubmitted, setFeedbackSubmitted] = useState(false);
  const [feedbackSubmitting, setFeedbackSubmitting] = useState(false);
  const [feedbackValue, setFeedbackValue] = useState(null);

  // Fetch metrics once on mount (non-blocking)
  const [metrics, setMetrics] = useState(null);
  React.useEffect(() => {
    import('./api').then(({ fetchMetrics }) => {
      fetchMetrics().then(setMetrics).catch(() => {/* silently ignore */});
    });
  }, []);

  const handleSubmit = useCallback(async () => {
    setLoading(true);
    setResult(null);
    setError(null);
    setFeedbackSubmitted(false);
    setFeedbackValue(null);

    try {
      const data = await predict(title, text);
      setResult(data);
    } catch (err) {
      setError(err.message || 'An unexpected error occurred.');
    } finally {
      setLoading(false);
    }
  }, [title, text]);

  const handleFeedback = useCallback(async (isCorrect) => {
    if (!result?.article_id || feedbackSubmitting || feedbackSubmitted) return;
    setFeedbackSubmitting(true);
    setFeedbackValue(isCorrect);
    try {
      await submitFeedback(result.article_id, isCorrect);
      setFeedbackSubmitted(true);
    } catch {
      // Silently fail feedback — don't disrupt UX for a non-critical action
    } finally {
      setFeedbackSubmitting(false);
    }
  }, [result, feedbackSubmitting, feedbackSubmitted]);

  const handleReset = () => {
    setTitle('');
    setText('');
    setResult(null);
    setError(null);
    setFeedbackSubmitted(false);
    setFeedbackValue(null);
  };

  return (
    <div className="bg-mesh bg-noise min-h-screen flex flex-col">
      <div className="scan-line" aria-hidden="true" />

      {/* ── Header ─────────────────────────────────────────────────────── */}
      <header className="sticky top-0 z-50 border-b border-white/5 backdrop-blur-xl bg-surface-950/80">
        <div className="max-w-5xl mx-auto px-4 py-4 flex items-center justify-between gap-4 flex-wrap">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-brand-600/30 border border-brand-400/30 flex items-center justify-center">
              <svg className="w-4 h-4 text-brand-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M9 3H5a2 2 0 00-2 2v4m6-6h10a2 2 0 012 2v4M9 3v18m0 0h10a2 2 0 002-2V9M9 21H5a2 2 0 01-2-2V9m0 0h18"
                />
              </svg>
            </div>
            <div>
              <h1 className="text-sm font-bold gradient-text tracking-tight">
                Fake News Detector
              </h1>
              <p className="text-[10px] text-slate-600 font-mono">
                linguistic pattern analysis · not a fact-checker
              </p>
            </div>
          </div>

          {metrics && (
            <div className="hidden sm:block">
              <MetricsBadge metrics={metrics} />
            </div>
          )}
        </div>
      </header>

      {/* ── Hero ───────────────────────────────────────────────────────── */}
      <main className="flex-1 max-w-3xl mx-auto w-full px-4 py-10 space-y-8">
        <div className="text-center space-y-3 animate-fade-in">
          <h2 className="text-4xl sm:text-5xl font-extrabold gradient-text leading-tight tracking-tight">
            Analyze Writing Patterns
          </h2>
          <p className="text-slate-400 text-base max-w-xl mx-auto leading-relaxed">
            Paste a news article below. The AI will analyze its linguistic style and
            flag patterns commonly associated with misleading content.
          </p>
          <div className="flex items-center justify-center gap-2 text-xs text-slate-600">
            <span className="w-1 h-1 rounded-full bg-slate-600" />
            <span>TF-IDF + Logistic Regression</span>
            <span className="w-1 h-1 rounded-full bg-slate-600" />
            <span>~45,000 article training set</span>
            <span className="w-1 h-1 rounded-full bg-slate-600" />
            <span>Pattern analysis only</span>
          </div>
        </div>

        {/* ── Input form ────────────────────────────────────────────────── */}
        <div className="glass-card p-6 animate-fade-in">
          <ArticleInput
            title={title}
            text={text}
            onTitleChange={setTitle}
            onTextChange={setText}
            onSubmit={handleSubmit}
            loading={loading}
          />
        </div>

        {/* ── Error ─────────────────────────────────────────────────────── */}
        {error && (
          <ErrorBanner message={error} onDismiss={() => setError(null)} />
        )}

        {/* ── Loading skeleton ──────────────────────────────────────────── */}
        {loading && <LoadingSkeleton />}

        {/* ── Result ───────────────────────────────────────────────────── */}
        {result && !loading && (
          <>
            <ResultCard
              result={result}
              onFeedback={handleFeedback}
              feedbackSubmitted={feedbackSubmitted}
              feedbackSubmitting={feedbackSubmitting}
              feedbackValue={feedbackValue}
            />
            <div className="text-center">
              <button
                onClick={handleReset}
                id="analyze-another-btn"
                className="
                  text-sm text-slate-500 hover:text-slate-300
                  transition-colors duration-200
                  flex items-center gap-2 mx-auto
                "
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                Analyze another article
              </button>
            </div>
          </>
        )}

        {/* ── Model metrics (mobile) ────────────────────────────────────── */}
        {metrics && (
          <div className="sm:hidden glass-card p-4">
            <p className="text-xs text-slate-500 mb-3 font-semibold uppercase tracking-wider">
              Model Metrics
            </p>
            <MetricsBadge metrics={metrics} />
          </div>
        )}
      </main>

      {/* ── Footer ─────────────────────────────────────────────────────── */}
      <footer className="border-t border-white/5 py-6 px-4 text-center">
        <p className="text-xs text-slate-700 leading-relaxed max-w-2xl mx-auto">
          This tool analyzes writing patterns and language style — it is{' '}
          <strong className="text-slate-600">not a fact-checker</strong>.
          It may be fooled by well-written fabrications and may misclassify legitimate
          satire or opinion journalism. Always verify important claims through primary sources.
        </p>
      </footer>
    </div>
  );
}
