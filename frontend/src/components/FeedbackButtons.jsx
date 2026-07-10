/**
 * FeedbackButtons — Thumbs up / thumbs down with submitted state.
 *
 * Props:
 *   articleId   {number|null}  DB ID of the predicted article
 *   onFeedback  {fn}           (isCorrect: boolean) => Promise<void>
 *   submitted   {boolean}      Whether feedback has been sent
 *   submitting  {boolean}      Whether the request is in flight
 *   feedbackValue {boolean|null} Which button was pressed
 */

import React from 'react';

export default function FeedbackButtons({
  articleId,
  onFeedback,
  submitted,
  submitting,
  feedbackValue,
}) {
  if (!articleId) return null;

  if (submitted) {
    return (
      <div className="flex items-center gap-2 text-sm text-slate-400 animate-fade-in">
        <div className="w-5 h-5 rounded-full bg-real/20 flex items-center justify-center">
          <svg className="w-3 h-3 text-real" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
          </svg>
        </div>
        <span>Thanks for your feedback — it helps improve the model.</span>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-2 animate-fade-in">
      <p className="text-xs text-slate-500 font-medium uppercase tracking-wider">
        Was this prediction correct?
      </p>
      <div className="flex items-center gap-3">
        {/* Thumbs up */}
        <button
          id="feedback-correct-btn"
          onClick={() => onFeedback(true)}
          disabled={submitting}
          className="
            flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium
            border border-white/10 bg-white/5
            text-slate-300 hover:text-real hover:border-real/30 hover:bg-real/10
            transition-all duration-200 hover:scale-105 active:scale-95
            disabled:opacity-50 disabled:cursor-not-allowed
          "
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
              d="M14 10h4.764a2 2 0 011.789 2.894l-3.5 7A2 2 0 0115.263 21h-4.017c-.163 0-.326-.02-.485-.06L7 20m7-10V5a2 2 0 00-2-2h-.095c-.5 0-.905.405-.905.905 0 .714-.211 1.412-.608 2.006L7 11v9m7-10h-2M7 20H5a2 2 0 01-2-2v-6a2 2 0 012-2h2.5"
            />
          </svg>
          Correct
        </button>

        {/* Thumbs down */}
        <button
          id="feedback-incorrect-btn"
          onClick={() => onFeedback(false)}
          disabled={submitting}
          className="
            flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium
            border border-white/10 bg-white/5
            text-slate-300 hover:text-fake hover:border-fake/30 hover:bg-fake/10
            transition-all duration-200 hover:scale-105 active:scale-95
            disabled:opacity-50 disabled:cursor-not-allowed
          "
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
              d="M10 14H5.236a2 2 0 01-1.789-2.894l3.5-7A2 2 0 018.736 3h4.018c.163 0 .326.02.485.06L17 4m-7 10v2a2 2 0 002 2h.095c.5 0 .905-.405.905-.905 0-.714.211-1.412.608-2.006L17 13V4m-7 10h2m5-10h2a2 2 0 012 2v6a2 2 0 01-2 2h-2.5"
            />
          </svg>
          Incorrect
        </button>

        {submitting && (
          <svg className="animate-spin h-4 w-4 text-slate-500" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
        )}
      </div>
    </div>
  );
}
