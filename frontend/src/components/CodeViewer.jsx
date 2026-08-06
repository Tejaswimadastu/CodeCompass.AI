import React, { useState } from 'react';
import { Copy, Check, FileCode, Terminal } from 'lucide-react';

const CodeViewer = ({ fileName, filePath, content, loading }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    if (content) {
      navigator.clipboard.writeText(content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  if (loading) {
    return (
      <div className="h-full flex items-center justify-center p-12 bg-slate-950/40 rounded-xl border border-white/5">
        <div className="flex flex-col items-center space-y-3">
          <div className="w-8 h-8 border-2 border-indigo-500/30 border-t-indigo-500 rounded-full animate-spin"></div>
          <p className="text-xs text-slate-400">Reading file contents...</p>
        </div>
      </div>
    );
  }

  if (!filePath) {
    return (
      <div className="h-full flex flex-col items-center justify-center p-12 bg-slate-950/40 rounded-xl border border-white/5 text-center">
        <Terminal className="w-12 h-12 text-slate-600 mb-3 stroke-[1.5]" />
        <h4 className="text-sm font-semibold text-slate-300">Select a file from the repository tree</h4>
        <p className="text-xs text-slate-500 mt-1 max-w-xs">
          Click any file in the Explorer panel on the left to inspect source code and structural metadata.
        </p>
      </div>
    );
  }

  const lines = (content || '').split('\n');

  return (
    <div className="h-full flex flex-col bg-slate-950/60 rounded-xl border border-white/10 overflow-hidden">
      {/* Code Header */}
      <div className="flex items-center justify-between px-4 py-2.5 bg-slate-900/80 border-b border-white/10">
        <div className="flex items-center space-x-2 truncate">
          <FileCode className="w-4 h-4 text-indigo-400 flex-shrink-0" />
          <span className="text-xs font-mono text-slate-200 font-semibold truncate">{filePath}</span>
        </div>

        <button
          onClick={handleCopy}
          className="flex items-center space-x-1.5 px-2.5 py-1 rounded bg-white/5 hover:bg-white/10 text-slate-300 text-xs transition-colors border border-white/5"
        >
          {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
          <span>{copied ? 'Copied' : 'Copy'}</span>
        </button>
      </div>

      {/* Code Content with Line Numbers */}
      <div className="flex-1 overflow-auto p-4 font-mono text-xs text-slate-200 leading-relaxed">
        <table className="w-full border-collapse">
          <tbody>
            {lines.map((line, idx) => (
              <tr key={idx} className="hover:bg-indigo-500/5 transition-colors">
                <td className="w-12 select-none text-right pr-4 text-slate-600 align-top border-r border-slate-800">
                  {idx + 1}
                </td>
                <td className="pl-4 whitespace-pre font-mono align-top text-slate-300">
                  {line || ' '}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default CodeViewer;
