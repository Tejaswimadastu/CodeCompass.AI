import React, { useEffect, useRef, useState } from 'react';
import { AlertCircle, ArrowUpRight, MessageCircle, RotateCcw, Send, Sparkles } from 'lucide-react';
import { repoApi } from '../api/repoApi';

const suggestions = [
  'What does this project do?',
  'Explain how the application works.',
  'How is authentication implemented?',
  'Where should I look to add a new feature?',
];

const errorMessage = (error) => {
  const detail = error.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map((item) => item.msg).join('. ');
  if (!error.response) return 'Cannot connect to the backend. Check that the API server is running.';
  return 'The repository assistant could not answer this question.';
};

const RepositoryChat = ({ repositoryId, onOpenFile }) => {
  const [query, setQuery] = useState('');
  const [messages, setMessages] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [pendingMessage, setPendingMessage] = useState('');
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [messages, loading]);

  const sendMessage = async (rawText) => {
    const message = rawText.trim();
    if (!message || loading) return;

    setError('');
    setPendingMessage(message);
    setLoading(true);
    try {
      const history = messages.slice(-10).map(({ role, content }) => ({
        role,
        content: content.slice(0, 4000),
      }));
      const response = await repoApi.chatAboutRepository(repositoryId, message, history);
      setMessages((current) => [
        ...current,
        { role: 'user', content: message },
        { role: 'assistant', content: response.answer, sources: response.sources || [] },
      ]);
      setQuery('');
    } catch (requestError) {
      setError(requestError.code === 'ECONNABORTED'
        ? 'The response timed out. Please try again.'
        : errorMessage(requestError));
    } finally {
      setPendingMessage('');
      setLoading(false);
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    await sendMessage(query);
  };

  const handleClearChat = () => {
    if (loading) return;
    setMessages([]);
    setError('');
    setQuery('');
  };

  return (
    <section className="space-y-5">
      <div className="glass-panel rounded-xl border border-white/10 p-5 sm:p-6">
        <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-white">
              <MessageCircle className="h-4 w-4 text-cyan-400" /> Chat about this repository
            </h2>
            <p className="mt-1 text-xs text-slate-400">
              Ask about the project, its code, or how its features work.
            </p>
          </div>
          {messages.length > 0 && (
            <button
              type="button"
              onClick={handleClearChat}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/[0.03] px-2.5 py-1.5 text-[11px] font-medium text-slate-300 transition-colors hover:border-white/20 hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Clear chat
            </button>
          )}
        </div>

        {messages.length === 0 && !loading && (
          <div className="mb-5 space-y-3">
            <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase text-slate-500">
              <Sparkles className="h-3.5 w-3.5 text-amber-400" /> Try asking
            </p>
            <div className="flex flex-wrap gap-2">
              {suggestions.map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  disabled={loading}
                  onClick={() => sendMessage(suggestion)}
                  className="rounded-lg border border-white/10 bg-white/[0.03] px-2.5 py-1.5 text-left text-[11px] text-slate-300 transition-colors hover:border-indigo-400/40 hover:bg-indigo-500/10 hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.length > 0 && (
          <div className="mb-5 max-h-[34rem] space-y-4 overflow-y-auto pr-1" aria-live="polite">
            {messages.map((message, index) => (
              <article
                key={`${message.role}-${index}`}
                className={`rounded-xl p-4 ${
                  message.role === 'user'
                    ? 'ml-6 border border-indigo-400/20 bg-indigo-500/10'
                    : 'mr-6 border border-white/10 bg-slate-900/70'
                }`}
              >
                <p className="mb-1 text-[10px] font-semibold uppercase tracking-wide text-slate-500">
                  {message.role === 'user' ? 'You' : 'Repository assistant'}
                </p>
                <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-200">{message.content}</p>
                {message.role === 'assistant' && message.sources?.length > 0 && (
                  <div className="mt-4 space-y-2 border-t border-white/10 pt-3">
                    <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">Sources</p>
                    {message.sources.map((source, sourceIndex) => (
                      <details
                        key={`${source.relative_path}:${source.start_line}:${sourceIndex}`}
                        className="rounded-lg border border-white/10 bg-black/10"
                      >
                        <summary className="cursor-pointer list-none px-3 py-2 text-xs text-cyan-200">
                          <span className="break-all">{source.relative_path}</span>
                          <span className="ml-2 text-slate-500">
                            Lines {source.start_line}-{source.end_line}
                          </span>
                        </summary>
                        <pre className="max-h-64 overflow-auto whitespace-pre-wrap border-t border-white/10 p-3 font-mono text-[11px] leading-relaxed text-slate-300">
                          {source.snippet}
                        </pre>
                        <div className="border-t border-white/10 px-3 py-2">
                          <button
                            type="button"
                            onClick={() => onOpenFile(source)}
                            className="inline-flex items-center gap-1.5 text-[11px] text-slate-300 hover:text-white"
                          >
                            Open in Explorer <ArrowUpRight className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </details>
                    ))}
                  </div>
                )}
              </article>
            ))}
            <div ref={messagesEndRef} />
          </div>
        )}

        {loading && (
          <div className="mb-4 space-y-3" role="status">
            <div className="ml-6 rounded-xl border border-indigo-400/20 bg-indigo-500/10 p-4 text-sm text-slate-200">
              {pendingMessage}
            </div>
            <div className="mr-6 flex items-center gap-3 rounded-xl border border-white/10 bg-slate-900/70 p-4 text-xs text-slate-400">
              <span className="h-4 w-4 animate-spin rounded-full border-2 border-indigo-400/30 border-t-indigo-400" />
              Analyzing repository files and generating an answer...
            </div>
          </div>
        )}

        {error && (
          <div className="mb-4 flex items-start gap-2 rounded-lg border border-red-500/20 bg-red-500/10 p-3 text-xs text-red-300" role="alert">
            <AlertCircle className="mt-0.5 h-4 w-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="flex flex-col gap-2 sm:flex-row">
          <input
            type="text"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            maxLength={500}
            placeholder="Ask a question about this project..."
            aria-label="Ask about this repository"
            className="glass-input min-w-0 flex-1 rounded-lg px-4 py-3 text-sm"
          />
          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            {loading ? 'Thinking...' : 'Send'}
          </button>
        </form>
      </div>
    </section>
  );
};

export default RepositoryChat;
