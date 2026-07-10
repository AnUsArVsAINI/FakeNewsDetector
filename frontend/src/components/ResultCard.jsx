/**
 * ResultCard — Displays the prediction with confidence, top features, and warnings.
 *
 * IMPORTANT: Never displays bare "FAKE" or "REAL" — always uses the cautious
 * display_text from the backend (e.g. "Likely misleading (78% confidence)…").
 *
 * Props:
 *   result      {Object}    The prediction response from /predict
 *   onFeedback  {fn}        (isCorrect: boolean) => void
 *   feedbackSubmitted {boolean}
 *   feedbackSubmitting {boolean}
 *   feedbackValue {boolean|null}
 */

import React, { useEffect, useRef } from 'react';
import FeedbackButtons from './FeedbackButtons';

function ConfidenceBar({ confidence, label }) {
  const pct = Math.round(confidence * 100);
  const isFake = label === 'FAKE';

  return (
    <div className="space-y-1.5">
      <div className="flex justify-between items-center">
        <span className="text-xs text-slate-400 font-medium uppercase tracking-wider">
          Confidence
        </span>
        <span className={`text-lg font-bold font-mono ${isFake ? 'text-fake' : 'text-real'}`}>
          {pct}%
        </span>
      </div>
      <div className="confidence-bar-track">
        <div
          className="confidence-bar-fill"
          style={{
            width: `${pct}%`,
            background: isFake
              ? 'linear-gradient(90deg, #ef4444, #f87171)'
              : 'linear-gradient(90deg, #22c55e, #4ade80)',
          }}
        />
      </div>
    </div>
  );
}

function FeatureChip({ word, weight, label }) {
  const isFake = label === 'FAKE';
  return (
    <span
      className={`feature-chip ${
        isFake
          ? 'bg-fake/10 border-fake/25 text-red-300 hover:bg-fake/20'
          : 'bg-real/10 border-real/25 text-green-300 hover:bg-real/20'
      }`}
    >
      <span className="opacity-50 text-[10px]">#{''}</span>
      <span>{word}</span>
      <span className={`text-[10px] opacity-60 ${isFake ? 'text-red-400' : 'text-green-400'}`}>
        {weight.toFixed(3)}
      </span>
    </span>
  );
}

function LabelBadge({ label }) {
  const isFake = label === 'FAKE';
  return (
    <div className={`
      inline-flex items-center gap-2 px-4 py-2 rounded-full text-xs font-bold uppercase tracking-widest
      ${isFake
        ? 'bg-fake/20 text-red-300 border border-fake/30'
        : 'bg-real/20 text-green-300 border border-real/30'
      }
    `}>
      <div className={`w-2 h-2 rounded-full animate-pulse ${isFake ? 'bg-fake' : 'bg-real'}`} />
      {isFake ? 'Potentially Misleading' : 'Appears Credible'}
    </div>
  );
}

export default function ResultCard({
  result,
  onFeedback,
  feedbackSubmitted,
  feedbackSubmitting,
  feedbackValue,
}) {
  const cardRef = useRef(null);
  const isFake = result.label === 'FAKE';

  useEffect(() => {
    // Smooth scroll to result on mobile
    cardRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, []);

  return (
    <div
      ref={cardRef}
      id="result-card"
      className={`
        glass-card-lg p-6 space-y-6 animate-slide-up border
        ${isFake ? 'border-glow-fake' : 'border-glow-real'}
      `}
    >
      {/* ── Header ─────────────────────────────────────────────────────── */}
      <div className="space-y-3">
        <div className="flex items-start justify-between flex-wrap gap-3">
          <LabelBadge label={result.label} />
          <div className="flex items-center gap-1.5 text-xs text-slate-500 font-mono">
            <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
              <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            {result.word_count} words analyzed
          </div>
        </div>

        {/* Verdict — the cautious display_text, never a bare FAKE/REAL */}
        <div className={`text-xl font-semibold leading-snug ${
          isFake ? 'gradient-text-fake' : 'gradient-text-real'
        }`}>
          {result.display_text}
        </div>

        <p className="text-xs text-slate-500 italic leading-relaxed">
          Based on linguistic and stylistic patterns only — not factual content.
          This analysis should not be used as a definitive truth verdict.
        </p>
      </div>

      {/* ── Confidence bar ──────────────────────────────────────────────── */}
      <ConfidenceBar confidence={result.confidence} label={result.label} />

      {/* ── Warning box ─────────────────────────────────────────────────── */}
      {result.warning && (
        <div className="flex gap-3 p-3.5 rounded-xl bg-warning/10 border border-warning/25 animate-fade-in">
          <svg className="w-4 h-4 text-warning-DEFAULT flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
          </svg>
          <p className="text-xs text-amber-300 leading-relaxed">{result.warning}</p>
        </div>
      )}

      {/* ── Top features ────────────────────────────────────────────────── */}
      {result.top_features && result.top_features.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <svg className="w-4 h-4 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"
              />
            </svg>
            <h3 className="text-xs font-semibold uppercase tracking-widest text-slate-400">
              Key signals detected
            </h3>
          </div>
          <p className="text-xs text-slate-500 leading-relaxed">
            These words/phrases had the strongest influence on the {isFake ? 'misleading' : 'credible'} classification:
          </p>
          <div className="flex flex-wrap gap-2">
            {result.top_features.map((feat, i) => (
              <FeatureChip
                key={i}
                word={feat.word}
                weight={feat.weight}
                label={result.label}
              />
            ))}
          </div>
        </div>
      )}

      {/* ── Language info ────────────────────────────────────────────────── */}
      {result.language && result.language !== 'en' && (
        <div className="flex gap-2 p-3 rounded-lg bg-white/5 border border-white/10">
          <span className="text-xs text-slate-400">
            🌐 Detected language: <strong className="text-slate-300">{result.language}</strong>
            {' '}— model trained on English only.
          </span>
        </div>
      )}

      {/* ── Divider ─────────────────────────────────────────────────────── */}
      <div className="border-t border-white/5" />

      {/* ── Feedback ─────────────────────────────────────────────────────── */}
      <FeedbackButtons
        articleId={result.article_id}
        onFeedback={onFeedback}
        submitted={feedbackSubmitted}
        submitting={feedbackSubmitting}
        feedbackValue={feedbackValue}
      />

      {/* ── Disclaimer ──────────────────────────────────────────────────── */}
      <p className="text-[11px] text-slate-600 leading-relaxed border-t border-white/5 pt-4">
        ⚠ This tool is a <strong>linguistic pattern classifier</strong>, not a fact-checker.
        It can be fooled by well-written fabrications and may misclassify legitimate satire
        or opinion journalism. Always verify important claims through primary sources.
      </p>
    </div>
  );
}
