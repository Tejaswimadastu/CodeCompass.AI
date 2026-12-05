import React, { Suspense, useState } from 'react';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { AlertCircle, ArrowUpRight, Search, Sparkles } from 'lucide-react';
import { repoApi } from '../api/repoApi';

const SyntaxHighlighter = React.lazy(() =>
  import('react-syntax-highlighter/dist/esm/prism').then((module) => ({
    default: module.default,
  }))
);

const suggestions = [
  'Where is JWT authentication implemented?',
  'Which file connects to the database?',
  'Where is user registration handled?',
  'Find functions related to file uploads.',
  'Which part of the project handles API requests?',
];

const languageForPath = (path) => {
  const extension = path.split('.').pop()?.toLowerCase();
  const languages = {
    c: 'c', cc: 'cpp', cpp: 'cpp', cs: 'csharp', css: 'css', go: 'go',
    h: 'c', hpp: 'cpp', html: 'markup', java: 'java', js: 'javascript',
    jsx: 'jsx', json: 'json', kt: 'kotlin', md: 'markdown', php: 'php',
    py: 'python', rb: 'ruby', rs: 'rust', scala: 'scala', sh: 'bash',
    sql: 'sql', swift: 'swift', toml: 'toml', ts: 'typescript',
    tsx: 'tsx', xml: 'markup', yaml: 'yaml', yml: 'yaml',
  };
  return languages[extension] || 'markup';
};

const errorMessage = (error) => {
  const detail = error.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map((item) => item.msg).join('. ');
  if (!error.response) return 'Cannot connect to the backend. Check that the API server is running.';
  return 'Semantic search could not be completed.';
};

const SemanticSearch = ({ repositoryId, onOpenFile }) => {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [answer, setAnswer] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);

  const handleSearch = async (event) => {
    event.preventDefault();
    const searchQuery = query.trim();
    if (!searchQuery) {
      setError('Enter a question about this repository.');
      return;
    }

    setError('');
    setMessage('');
    setAnswer('');
    setHasSearched(true);
    setLoading(true);
    try {
      const response = await repoApi.searchSemanticCode(repositoryId, searchQuery);
      setResults(response.results || []);
      setAnswer(response.answer || '');
      setMessage(response.message || '');
    } catch (requestError) {
      setResults([]);
      setAnswer('');
      setError(requestError.code === 'ECONNABORTED'
        ? 'Search timed out while loading or indexing the model. Try again; the model may still be downloading.'
        : errorMessage(requestError));
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="space-y-5">
      <div className="glass-panel rounded-xl border border-white/10 p-5 sm:p-6 space-y-4">
        <div>
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <Search className="w-4 h-4 text-cyan-400" /> Semantic Code Search
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Ask a question in plain language to find related code in this repository.
          </p>
        </div>

        <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-2">
          <input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            maxLength={500}
            placeholder="e.g. Where is JWT authentication implemented?"
            aria-label="Search repository code"
            className="glass-input min-w-0 flex-1 rounded-lg px-4 py-3 text-sm"
          />
          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Search className="w-4 h-4" />
            {loading ? 'Searching...' : 'Search'}
          </button>
        </form>

        {error && (
          <div className="flex items-start gap-2 rounded-lg border border-red-500/20 bg-red-500/10 p-3 text-xs text-red-300" role="alert">
            <AlertCircle className="mt-0.5 h-4 w-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading && (
          <div className="flex items-center gap-3 text-xs text-slate-400" role="status">
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-indigo-400/30 border-t-indigo-400" />
            <span>Loading the local model if needed, indexing code, and searching. The first search may take a little longer.</span>
          </div>
        )}

        <div className="space-y-2">
          <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase text-slate-500">
            <Sparkles className="h-3.5 w-3.5 text-amber-400" /> Try a question
          </p>
          <div className="flex flex-wrap gap-2">
            {suggestions.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => { setQuery(suggestion); setError(''); }}
                className="rounded-lg border border-white/10 bg-white/[0.03] px-2.5 py-1.5 text-left text-[11px] text-slate-300 transition-colors hover:border-indigo-400/40 hover:bg-indigo-500/10 hover:text-white"
              >
                {suggestion}
              </button>
            ))}
          </div>
        </div>
      </div>

      {message && !loading && (
        <div className="rounded-lg border border-amber-500/20 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
          {message}
        </div>
      )}

      {answer && !loading && (
        <div className="glass-panel rounded-lg border border-cyan-500/20 bg-cyan-500/[0.04] p-4 sm:p-5" aria-live="polite">
          <h3 className="mb-2 text-[11px] font-semibold uppercase text-cyan-300">Answer</h3>
          <p className="text-sm leading-relaxed text-slate-200">{answer}</p>
        </div>
      )}

      {hasSearched && !loading && results.length === 0 && !message && !error && (
        <div className="py-10 text-center text-sm text-slate-400">No relevant code chunks matched this question.</div>
      )}

      {results.length > 0 && (
        <div className="space-y-3" aria-live="polite">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-200">Relevant code</h3>
            <span className="text-xs text-slate-500">{results.length} results</span>
          </div>
          {results.map((result, index) => (
            <article
              key={`${result.relative_path}:${result.start_line}:${index}`}
              className="glass-card overflow-hidden rounded-lg border border-white/10"
            >
              <div className="flex flex-col gap-3 border-b border-white/10 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
                <div className="min-w-0">
                  <p className="truncate text-xs font-semibold text-cyan-200" title={result.file_name}>
                    {result.file_name}
                  </p>
                  <p className="mt-0.5 truncate font-mono text-[11px] text-slate-500" title={result.relative_path}>
                    {result.relative_path}
                  </p>
                  <p className="mt-1 text-[11px] text-slate-400">
                    {result.symbol ? `${result.kind}: ${result.symbol} · ` : ''}
                    Lines {result.start_line}-{result.end_line}
                  </p>
                </div>
                <div className="flex flex-shrink-0 items-center gap-3">
                  <span className="font-mono text-[11px] text-emerald-300" title="Cosine similarity from normalized embeddings">
                    Relevance {result.score.toFixed(3)}
                  </span>
                  <button
                    type="button"
                    onClick={() => onOpenFile(result)}
                    className="inline-flex items-center gap-1.5 rounded-md border border-white/10 px-2.5 py-1.5 text-[11px] font-medium text-slate-200 transition-colors hover:border-indigo-400/40 hover:bg-indigo-500/10"
                  >
                    Open in Explorer <ArrowUpRight className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
              <div className="max-h-[28rem] overflow-auto text-xs">
                <Suspense fallback={<pre className="p-4 text-xs text-slate-400">Loading syntax highlighter...</pre>}>
                  <SyntaxHighlighter
                    language={languageForPath(result.relative_path)}
                    style={oneDark}
                    showLineNumbers
                    startingLineNumber={result.start_line}
                    wrapLongLines
                    customStyle={{
                      margin: 0,
                      padding: '1rem',
                      background: '#0B0F17',
                      fontSize: '0.75rem',
                      lineHeight: '1.55',
                    }}
                  >
                    {result.snippet}
                  </SyntaxHighlighter>
                </Suspense>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
};

export default SemanticSearch;