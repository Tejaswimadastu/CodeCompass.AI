import React, { useState } from 'react';
import { Box, Code2, Cpu, Import as ImportIcon, ListFilter, FileText } from 'lucide-react';

const MetadataView = ({ astMetadata }) => {
  const [selectedFileFilter, setSelectedFileFilter] = useState('ALL');

  if (!astMetadata || astMetadata.length === 0) {
    return (
      <div className="p-8 text-center glass-card rounded-xl">
        <Cpu className="w-10 h-10 text-indigo-400/50 mx-auto mb-2" />
        <h4 className="text-sm font-semibold text-slate-300">No Python AST Metadata Found</h4>
        <p className="text-xs text-slate-500 mt-1">
          Upload a Python repository or ensure `.py` files contain valid syntax for AST parsing.
        </p>
      </div>
    );
  }

  const files = astMetadata.map(item => item.file_name);

  const filteredMetadata = selectedFileFilter === 'ALL'
    ? astMetadata
    : astMetadata.filter(item => item.file_name === selectedFileFilter);

  // Calculate summary counts
  const totalFunctions = astMetadata.reduce((acc, file) => {
    let fnCount = file.functions.length;
    file.classes.forEach(c => { fnCount += c.methods.length; });
    return acc + fnCount;
  }, 0);

  const totalClasses = astMetadata.reduce((acc, file) => acc + file.classes.length, 0);

  return (
    <div className="space-y-6">
      
      {/* Controls & Summary */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 glass-card p-4 rounded-xl">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-lg bg-indigo-500/10 text-indigo-400">
            <Cpu className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white">Python AST Structural Metadata</h3>
            <p className="text-xs text-slate-400">
              Parsed {astMetadata.length} Python files • {totalClasses} Classes • {totalFunctions} Functions/Methods
            </p>
          </div>
        </div>

        {/* File Filter Dropdown */}
        <div className="flex items-center space-x-2 w-full sm:w-auto">
          <ListFilter className="w-4 h-4 text-slate-400" />
          <select
            value={selectedFileFilter}
            onChange={(e) => setSelectedFileFilter(e.target.value)}
            className="glass-input text-xs rounded-lg px-3 py-1.5 w-full sm:w-64"
          >
            <option value="ALL">All Files ({astMetadata.length})</option>
            {files.map((f) => (
              <option key={f} value={f}>{f}</option>
            ))}
          </select>
        </div>
      </div>

      {/* AST Metadata Cards per File */}
      <div className="space-y-4">
        {filteredMetadata.map((fileMeta, idx) => (
          <div key={idx} className="glass-card p-5 rounded-xl border border-white/10 space-y-4">
            
            {/* File Title */}
            <div className="flex items-center justify-between border-b border-white/10 pb-3">
              <div className="flex items-center space-x-2">
                <FileText className="w-4 h-4 text-emerald-400" />
                <span className="text-sm font-semibold font-mono text-emerald-300">{fileMeta.file_name}</span>
              </div>

              <div className="flex items-center space-x-2 text-xs">
                <span className="px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">
                  {fileMeta.classes.length} Classes
                </span>
                <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">
                  {fileMeta.functions.length} Standalone Functions
                </span>
              </div>
            </div>

            {/* Imports Badge List */}
            {fileMeta.imports && fileMeta.imports.length > 0 && (
              <div className="space-y-1.5">
                <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                  <ImportIcon className="w-3.5 h-3.5 text-sky-400" /> Imports ({fileMeta.imports.length})
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {fileMeta.imports.map((imp, i) => (
                    <span key={i} className="text-xs font-mono px-2 py-0.5 rounded bg-slate-900/80 text-sky-300 border border-sky-500/20">
                      {imp}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Classes Section */}
            {fileMeta.classes && fileMeta.classes.length > 0 && (
              <div className="space-y-2">
                <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                  <Box className="w-3.5 h-3.5 text-purple-400" /> Classes
                </span>
                
                <div className="grid grid-cols-1 gap-2.5">
                  {fileMeta.classes.map((cls, cIdx) => (
                    <div key={cIdx} className="bg-slate-950/50 p-3 rounded-lg border border-purple-500/20 space-y-2">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-2">
                          <span className="text-xs font-bold text-purple-300 font-mono">class {cls.name}</span>
                          <span className="text-[10px] font-mono text-slate-500">
                            (Lines {cls.start_line} - {cls.end_line})
                          </span>
                        </div>
                      </div>

                      {cls.docstring && (
                        <p className="text-xs italic text-slate-400 bg-slate-900/40 p-2 rounded border border-white/5">
                          "{cls.docstring}"
                        </p>
                      )}

                      {/* Class Methods */}
                      {cls.methods && cls.methods.length > 0 && (
                        <div className="pl-3 border-l-2 border-purple-500/30 space-y-1 mt-2">
                          <span className="text-[10px] text-slate-400 font-semibold uppercase">Methods:</span>
                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
                            {cls.methods.map((m, mIdx) => (
                              <div key={mIdx} className="flex items-center justify-between text-xs font-mono bg-slate-900/60 px-2.5 py-1 rounded border border-white/5">
                                <span className="text-indigo-300">def {m.name}()</span>
                                <span className="text-[10px] text-slate-500">L{m.start_line}-L{m.end_line}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Standalone Functions Section */}
            {fileMeta.functions && fileMeta.functions.length > 0 && (
              <div className="space-y-2">
                <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                  <Code2 className="w-3.5 h-3.5 text-indigo-400" /> Functions
                </span>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {fileMeta.functions.map((fn, fIdx) => (
                    <div key={fIdx} className="bg-slate-950/50 p-3 rounded-lg border border-indigo-500/20 space-y-1">
                      <div className="flex items-center justify-between font-mono text-xs">
                        <span className="text-indigo-300 font-semibold">def {fn.name}()</span>
                        <span className="text-[10px] text-slate-500">L{fn.start_line}-L{fn.end_line}</span>
                      </div>
                      {fn.docstring && (
                        <p className="text-[11px] italic text-slate-400 truncate">"{fn.docstring}"</p>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

          </div>
        ))}
      </div>

    </div>
  );
};

export default MetadataView;
