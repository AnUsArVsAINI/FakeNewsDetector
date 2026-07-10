/**
 * ArticleInput — Headline + body textarea with character/word count.
 *
 * Props:
 *   title       {string}   Current title value
 *   text        {string}   Current text value
 *   onTitleChange {fn}     Handler for title changes
 *   onTextChange  {fn}     Handler for text changes
 *   onSubmit      {fn}     Handler for form submission
 *   loading     {boolean}  Whether a request is in flight
 */

import React, { useMemo } from 'react';

const MIN_WORDS = 20;

function countWords(str) {
  return str.trim().split(/\s+/).filter(Boolean).length;
}

export default function ArticleInput({
  title,
  text,
  onTitleChange,
  onTextChange,
  onSubmit,
  loading,
}) {
  const wordCount = useMemo(
    () => countWords(`${title} ${text}`),
    [title, text]
  );

  const isTooShort = wordCount > 0 && wordCount < MIN_WORDS;
  const isEmpty = wordCount === 0;

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!isEmpty && !loading) onSubmit();
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {/* Headline input */}
      <div className="space-y-1.5">
        <label
          htmlFor="article-title"
          className="text-xs font-semibold uppercase tracking-widest text-slate-400"
        >
          Headline <span className="text-slate-600 normal-case font-normal">(optional)</span>
        </label>
        <input
          id="article-title"
          type="text"
          value={title}
          onChange={(e) => onTitleChange(e.target.value)}
          placeholder="Paste the article headline here…"
          disabled={loading}
          maxLength={500}
          className="
            w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3
            text-slate-200 placeholder-slate-500
            transition-all duration-200
            focus:outline-none focus:border-brand-400/50
            focus:shadow-[0_0_0_3px_rgba(116,136,251,0.1),0_0_20px_rgba(116,136,251,0.08)]
            disabled:opacity-50 text-sm font-medium
          "
        />
      </div>

      {/* Body textarea */}
      <div className="space-y-1.5">
        <label
          htmlFor="article-body"
          className="text-xs font-semibold uppercase tracking-widest text-slate-400"
        >
          Article Body
        </label>
        <textarea
          id="article-body"
          value={text}
          onChange={(e) => onTextChange(e.target.value)}
          placeholder="Paste the full article text here. The more context you provide, the more reliable the analysis…"
          rows={10}
          disabled={loading}
          className="article-textarea disabled:opacity-50"
        />
      </div>

      {/* Word count + warnings */}
      <div className="flex items-center justify-between min-h-[20px]">
        <div className="text-xs text-slate-500 font-mono">
          {wordCount > 0 ? (
            <span className={isTooShort ? 'text-warning-DEFAULT' : 'text-slate-400'}>
              {wordCount.toLocaleString()} word{wordCount !== 1 ? 's' : ''}
              {isTooShort && (
                <span className="ml-2 text-warning-DEFAULT">
                  ⚠ {MIN_WORDS - wordCount} more needed for reliable analysis
                </span>
              )}
            </span>
          ) : (
            <span className="text-slate-600">Start typing or paste an article…</span>
          )}
        </div>
        <div className="text-xs text-slate-600 font-mono">
          {text.length > 0 && `${text.length.toLocaleString()} chars`}
        </div>
      </div>

      {/* Submit button */}
      <button
        type="submit"
        disabled={isEmpty || loading}
        id="analyze-button"
        className="btn-primary w-full text-sm tracking-wide"
      >
        {loading ? (
          <span className="flex items-center justify-center gap-2.5">
            <svg className="animate-spin h-4 w-4" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
            Analyzing writing patterns…
          </span>
        ) : (
          <span className="flex items-center justify-center gap-2">
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
              />
            </svg>
            Analyze Article
          </span>
        )}
      </button>
    </form>
  );
}
