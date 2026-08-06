import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import { repoApi } from '../api/repoApi';
import { 
  UploadCloud, 
  FileArchive, 
  CheckCircle2, 
  AlertCircle, 
  ArrowRight, 
  Compass, 
  Github, 
  Laptop, 
  Link as LinkIcon, 
  Sparkles 
} from 'lucide-react';

const UploadPage = () => {
  const [activeTab, setActiveTab] = useState('github'); // 'github' or 'computer'
  const [githubUrl, setGithubUrl] = useState('');
  const [file, setFile] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const navigate = useNavigate();

  const handleFileChange = (e) => {
    const selected = e.target.files[0];
    if (selected) {
      if (!selected.name.endsWith('.zip')) {
        setError('Please select a valid .ZIP archive file.');
        setFile(null);
        return;
      }
      setFile(selected);
      setError('');
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const selected = e.dataTransfer.files[0];
    if (selected) {
      if (!selected.name.endsWith('.zip')) {
        setError('Please drop a valid .ZIP archive file.');
        return;
      }
      setFile(selected);
      setError('');
    }
  };

  const handleParseError = (err, fallbackMessage) => {
    if (!err.response) {
      return 'Cannot connect to backend server. Please make sure FastAPI is running on http://localhost:8000';
    }
    const detail = err.response?.data?.detail;
    if (typeof detail === 'string') {
      return detail;
    }
    if (Array.isArray(detail)) {
      return detail.map((d) => d.msg || JSON.stringify(d)).join('. ');
    }
    return fallbackMessage;
  };

  const handleGithubSubmit = async (e) => {
    e.preventDefault();
    if (!githubUrl.trim()) {
      setError('Please enter a GitHub repository URL.');
      return;
    }

    try {
      setLoading(true);
      setError('');
      const data = await repoApi.importGithubRepo(githubUrl.trim());
      setResult(data);
    } catch (err) {
      setError(handleParseError(err, 'Failed to import GitHub repository. Check repository URL and accessibility.'));
    } finally {
      setLoading(false);
    }
  };

  const handleZipSubmit = async (e) => {
    e.preventDefault();
    if (!file) {
      setError('Please select a ZIP repository file to upload.');
      return;
    }

    try {
      setLoading(true);
      setError('');
      const data = await repoApi.uploadZip(file);
      setResult(data);
    } catch (err) {
      setError(handleParseError(err, 'Failed to upload repository ZIP file.'));
    } finally {
      setLoading(false);
    }
  };

  const sampleGithubRepos = [
    { label: 'fastapi/fastapi', url: 'https://github.com/fastapi/fastapi' },
    { label: 'pallets/flask', url: 'https://github.com/pallets/flask' },
    { label: 'expressjs/express', url: 'https://github.com/expressjs/express' },
  ];

  return (
    <div className="min-h-screen bg-[#0B0F17] flex flex-col">
      <Navbar />

      <main className="flex-1 max-w-4xl w-full mx-auto p-6 space-y-8">
        
        {/* Header */}
        <div className="space-y-2 text-center sm:text-left">
          <h1 className="text-3xl font-extrabold text-white tracking-tight flex items-center gap-3">
            <span>Import Repository</span>
            <span className="text-xs px-2.5 py-1 rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 font-normal">
              Review-1 Ready
            </span>
          </h1>
          <p className="text-sm text-slate-400">
            Import a public GitHub repository link or upload a local project ZIP archive to analyze file structures and AST metadata.
          </p>
        </div>

        {/* Upload Form or Success Card */}
        {!result ? (
          <div className="space-y-6">

            {/* Selection Tabs */}
            <div className="flex p-1.5 rounded-2xl bg-slate-900/80 border border-white/10 max-w-md mx-auto sm:mx-0">
              <button
                type="button"
                onClick={() => { setActiveTab('github'); setError(''); }}
                className={`flex-1 py-2.5 px-4 rounded-xl text-xs font-semibold flex items-center justify-center space-x-2 transition-all ${
                  activeTab === 'github'
                    ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-500/25'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-white/5'
                }`}
              >
                <Github className="w-4 h-4" />
                <span>GitHub Repo Link</span>
              </button>

              <button
                type="button"
                onClick={() => { setActiveTab('computer'); setError(''); }}
                className={`flex-1 py-2.5 px-4 rounded-xl text-xs font-semibold flex items-center justify-center space-x-2 transition-all ${
                  activeTab === 'computer'
                    ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-500/25'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-white/5'
                }`}
              >
                <Laptop className="w-4 h-4" />
                <span>Computer Upload (.ZIP)</span>
              </button>
            </div>

            {/* Error Message */}
            {error && (
              <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/20 flex items-center space-x-3 text-red-400 text-xs animate-fade-in">
                <AlertCircle className="w-4 h-4 flex-shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {/* Tab 1: GitHub URL Import */}
            {activeTab === 'github' && (
              <form onSubmit={handleGithubSubmit} className="glass-panel p-8 rounded-3xl border border-white/10 space-y-6">
                <div className="space-y-3">
                  <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider">
                    GitHub Public Repository URL
                  </label>
                  <div className="relative">
                    <Github className="w-5 h-5 text-slate-400 absolute left-4 top-3.5" />
                    <input
                      type="url"
                      value={githubUrl}
                      onChange={(e) => setGithubUrl(e.target.value)}
                      placeholder="https://github.com/owner/repository"
                      className="w-full glass-input rounded-2xl pl-12 pr-4 py-3 text-sm text-white focus:ring-2 focus:ring-indigo-500/50"
                      required
                    />
                  </div>
                  
                  {/* Sample suggestions */}
                  <div className="flex flex-wrap items-center gap-2 pt-1">
                    <span className="text-[11px] text-slate-500 flex items-center gap-1">
                      <Sparkles className="w-3 h-3 text-indigo-400" />
                      Try sample repository:
                    </span>
                    {sampleGithubRepos.map((repo) => (
                      <button
                        key={repo.label}
                        type="button"
                        onClick={() => { setGithubUrl(repo.url); setError(''); }}
                        className="text-[11px] px-2.5 py-1 rounded-lg bg-white/5 hover:bg-indigo-500/20 text-indigo-300 border border-white/10 hover:border-indigo-500/30 transition-all font-mono"
                      >
                        {repo.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="p-4 rounded-2xl bg-slate-950/60 border border-white/5 space-y-1">
                  <h4 className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                    <LinkIcon className="w-3.5 h-3.5 text-indigo-400" />
                    Automatic GitHub Extraction
                  </h4>
                  <p className="text-[11px] text-slate-400">
                    CodeCompass AI will connect to GitHub, download the repository source tree, extract file metrics, and index AST metadata automatically.
                  </p>
                </div>

                <button
                  type="submit"
                  disabled={!githubUrl.trim() || loading}
                  className="w-full py-4 rounded-2xl bg-gradient-to-r from-indigo-600 to-indigo-500 hover:from-indigo-500 hover:to-indigo-400 text-white font-bold text-sm shadow-xl shadow-indigo-500/25 flex items-center justify-center space-x-2 transition-all duration-200 disabled:opacity-40"
                >
                  {loading ? (
                    <div className="flex items-center space-x-3">
                      <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                      <span>Fetching & Analyzing GitHub Repository...</span>
                    </div>
                  ) : (
                    <>
                      <span>Import from GitHub & Analyze</span>
                      <ArrowRight className="w-4 h-4" />
                    </>
                  )}
                </button>
              </form>
            )}

            {/* Tab 2: Computer Manual ZIP Upload */}
            {activeTab === 'computer' && (
              <form onSubmit={handleZipSubmit} className="space-y-6">
                
                {/* Drag & Drop Zone */}
                <div
                  onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
                  onDragLeave={() => setIsDragging(false)}
                  onDrop={handleDrop}
                  className={`glass-panel border-2 border-dashed rounded-3xl p-10 text-center transition-all duration-200 cursor-pointer ${
                    isDragging
                      ? 'border-indigo-500 bg-indigo-500/10 scale-[1.01]'
                      : 'border-white/15 hover:border-indigo-500/40 hover:bg-white/5'
                  }`}
                  onClick={() => document.getElementById('zip-input').click()}
                >
                  <input
                    id="zip-input"
                    type="file"
                    accept=".zip"
                    onChange={handleFileChange}
                    className="hidden"
                  />

                  <div className="w-16 h-16 rounded-2xl bg-indigo-600/20 text-indigo-400 mx-auto flex items-center justify-center mb-4">
                    <UploadCloud className="w-8 h-8" />
                  </div>

                  {file ? (
                    <div className="space-y-2">
                      <div className="flex items-center justify-center space-x-2 text-emerald-400 font-semibold text-base">
                        <FileArchive className="w-5 h-5" />
                        <span>{file.name}</span>
                      </div>
                      <p className="text-xs text-slate-400 font-mono">
                        Size: {(file.size / (1024 * 1024)).toFixed(2)} MB
                      </p>
                      <p className="text-xs text-indigo-400 hover:underline">Click to change file</p>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      <h3 className="text-base font-semibold text-slate-200">
                        Drag and drop your project <span className="text-indigo-400">.ZIP</span> file here
                      </h3>
                      <p className="text-xs text-slate-400">
                        Or click to browse your computer filesystem
                      </p>
                      <div className="pt-2 flex items-center justify-center gap-2 text-[11px] text-slate-500">
                        <span className="px-2 py-0.5 rounded bg-white/5 border border-white/5">Python</span>
                        <span className="px-2 py-0.5 rounded bg-white/5 border border-white/5">JavaScript</span>
                        <span className="px-2 py-0.5 rounded bg-white/5 border border-white/5">React</span>
                        <span className="px-2 py-0.5 rounded bg-white/5 border border-white/5">Java</span>
                      </div>
                    </div>
                  )}
                </div>

                {/* Submit Button */}
                <button
                  type="submit"
                  disabled={!file || loading}
                  className="w-full py-4 rounded-2xl bg-gradient-to-r from-indigo-600 to-indigo-500 hover:from-indigo-500 hover:to-indigo-400 text-white font-bold text-sm shadow-xl shadow-indigo-500/25 flex items-center justify-center space-x-2 transition-all duration-200 disabled:opacity-40"
                >
                  {loading ? (
                    <div className="flex items-center space-x-3">
                      <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                      <span>Uploading, Extracting & Scanning Repository...</span>
                    </div>
                  ) : (
                    <>
                      <span>Upload & Analyze Repository</span>
                      <ArrowRight className="w-4 h-4" />
                    </>
                  )}
                </button>

              </form>
            )}

          </div>
        ) : (
          /* Upload Success Result Card */
          <div className="glass-card p-8 rounded-3xl border border-emerald-500/30 space-y-6 animate-fade-in">
            <div className="flex items-center space-x-4">
              <div className="w-12 h-12 rounded-2xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center">
                <CheckCircle2 className="w-7 h-7" />
              </div>
              <div>
                <h3 className="text-xl font-bold text-white">Repository Imported & Analyzed!</h3>
                <p className="text-xs text-slate-400">Source code extracted and language/AST metrics processed.</p>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 bg-slate-950/60 p-4 rounded-2xl border border-white/5 font-mono text-xs">
              <div>
                <span className="text-slate-500 uppercase text-[10px]">Repository ID:</span>
                <p className="text-indigo-300 font-bold text-sm">#{result.repository_id}</p>
              </div>
              <div>
                <span className="text-slate-500 uppercase text-[10px]">Repository Name:</span>
                <p className="text-white font-bold text-sm truncate">{result.repository_name}</p>
              </div>
              <div>
                <span className="text-slate-500 uppercase text-[10px]">Total Scanned Files:</span>
                <p className="text-emerald-400 font-bold text-sm">{result.total_files} files ({result.total_folders} folders)</p>
              </div>
            </div>

            <div className="flex flex-col sm:flex-row items-center gap-3 pt-2">
              <button
                onClick={() => navigate(`/repository/${result.repository_id}`)}
                className="w-full sm:w-auto flex-1 py-3 px-6 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-sm flex items-center justify-center space-x-2 transition-colors"
              >
                <Compass className="w-4 h-4" />
                <span>Explore Repository Intelligence</span>
              </button>

              <button
                onClick={() => navigate('/dashboard')}
                className="w-full sm:w-auto py-3 px-6 rounded-xl bg-white/5 hover:bg-white/10 text-slate-300 font-medium text-sm transition-colors border border-white/10"
              >
                Go to Dashboard
              </button>
            </div>
          </div>
        )}

      </main>
    </div>
  );
};

export default UploadPage;
