import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import FileTree from '../components/FileTree';
import CodeViewer from '../components/CodeViewer';
import MetadataView from '../components/MetadataView';
import RepositoryChat from '../components/RepositoryChat';
import { repoApi } from '../api/repoApi';
import { FolderTree, Cpu, BarChart3, ArrowLeft, FileCode, MessageCircle } from 'lucide-react';

const RepositoryDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState('explorer');
  const [repoDetails, setRepoDetails] = useState(null);
  const [treeData, setTreeData] = useState([]);
  const [astMetadata, setAstMetadata] = useState([]);
  const [scanResult, setScanResult] = useState(null);
  
  const [selectedFilePath, setSelectedFilePath] = useState('');
  const [fileContent, setFileContent] = useState('');
  const [loadingFileContent, setLoadingFileContent] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadRepoData = async () => {
      try {
        setLoading(true);
        const [repo, tree, metadata, scan] = await Promise.all([
          repoApi.getRepositoryDetails(id),
          repoApi.getFileTree(id),
          repoApi.getASTMetadata(id),
          repoApi.getScannerResult(id)
        ]);

        setRepoDetails(repo);
        setTreeData(tree?.tree || []);
        setAstMetadata(metadata?.ast_metadata || []);
        setScanResult(scan);
      } catch (err) {
        console.error("Error loading repository details:", err);
      } finally {
        setLoading(false);
      }
    };
    loadRepoData();
  }, [id]);

  const handleSelectFile = async (filePath) => {
    setSelectedFilePath(filePath);
    try {
      setLoadingFileContent(true);
      const res = await repoApi.getFileContent(id, filePath);
      setFileContent(res.content);
    } catch (err) {
      setFileContent(`// Error reading file content for ${filePath}`);
    } finally {
      setLoadingFileContent(false);
    }
  };

  const handleOpenSearchResult = async (result) => {
    setActiveTab('explorer');
    await handleSelectFile(result.relative_path);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0B0F17] flex flex-col">
        <Navbar />
        <div className="flex-1 flex flex-col items-center justify-center space-y-4">
          <div className="w-10 h-10 border-4 border-indigo-500/30 border-t-indigo-500 rounded-full animate-spin"></div>
          <p className="text-xs text-slate-400 font-medium">Loading repository intelligence workspace...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#0B0F17] flex flex-col">
      <Navbar />

      <main className="flex-1 max-w-7xl w-full mx-auto p-6 space-y-6 flex flex-col">
        
        {/* Header Navigation */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center space-x-3">
            <button
              onClick={() => navigate('/dashboard')}
              className="p-2 rounded-xl bg-white/5 hover:bg-white/10 text-slate-400 hover:text-white transition-colors border border-white/10"
              title="Back to Dashboard"
            >
              <ArrowLeft className="w-5 h-5" />
            </button>

            <div>
              <div className="flex items-center space-x-2">
                <h1 className="text-2xl font-extrabold text-white tracking-tight">{repoDetails?.repository_name}</h1>
                <span className="text-xs font-mono px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  Status: {repoDetails?.status}
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5 font-mono">
                {repoDetails?.total_files} Files • {repoDetails?.total_folders} Folders • Created {new Date(repoDetails?.created_at).toLocaleDateString()}
              </p>
            </div>
          </div>

          {/* Navigation Tabs */}
          <div className="flex flex-wrap items-center gap-1 p-1 bg-slate-900/80 rounded-xl border border-white/10 text-xs font-medium">
            <button
              onClick={() => setActiveTab('explorer')}
              className={`flex items-center space-x-2 px-3.5 py-2 rounded-lg transition-all ${
                activeTab === 'explorer'
                  ? 'bg-indigo-600 text-white font-semibold shadow-md'
                  : 'text-slate-400 hover:text-white hover:bg-white/5'
              }`}
            >
              <FolderTree className="w-4 h-4" />
              <span>Repository Explorer</span>
            </button>

            <button
              onClick={() => setActiveTab('metadata')}
              className={`flex items-center space-x-2 px-3.5 py-2 rounded-lg transition-all ${
                activeTab === 'metadata'
                  ? 'bg-indigo-600 text-white font-semibold shadow-md'
                  : 'text-slate-400 hover:text-white hover:bg-white/5'
              }`}
            >
              <Cpu className="w-4 h-4" />
              <span>Python AST Metadata</span>
            </button>

            <button
              onClick={() => setActiveTab('scanner')}
              className={`flex items-center space-x-2 px-3.5 py-2 rounded-lg transition-all ${
                activeTab === 'scanner'
                  ? 'bg-indigo-600 text-white font-semibold shadow-md'
                  : 'text-slate-400 hover:text-white hover:bg-white/5'
              }`}
            >
              <BarChart3 className="w-4 h-4" />
              <span>Scanner Metrics</span>
            </button>

            <button
              onClick={() => setActiveTab('semantic')}
              className={`flex items-center space-x-2 px-3.5 py-2 rounded-lg transition-all ${
                activeTab === 'semantic'
                  ? 'bg-indigo-600 text-white font-semibold shadow-md'
                  : 'text-slate-400 hover:text-white hover:bg-white/5'
              }`}
            >
              <MessageCircle className="w-4 h-4" />
              <span>Repository Chat</span>
            </button>
          </div>

        </div>

        {/* Tab 1: Repository Explorer */}
        {activeTab === 'explorer' && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1 min-h-[600px]">
            {/* File Tree Panel */}
            <div className="lg:col-span-4 glass-panel rounded-2xl border border-white/10 flex flex-col overflow-hidden">
              <div className="px-4 py-3 bg-slate-900/90 border-b border-white/10 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-2">
                  <FolderTree className="w-4 h-4 text-indigo-400" /> Directory Explorer
                </span>
                <span className="text-[11px] font-mono text-slate-500">{repoDetails?.total_files} files</span>
              </div>
              <div className="flex-1 overflow-auto p-2">
                <FileTree tree={treeData} onSelectFile={handleSelectFile} selectedFilePath={selectedFilePath} />
              </div>
            </div>

            {/* Code Viewer Panel */}
            <div className="lg:col-span-8 h-full">
              <CodeViewer
                filePath={selectedFilePath}
                content={fileContent}
                loading={loadingFileContent}
              />
            </div>
          </div>
        )}

        {/* Tab 2: Python AST Structural Metadata */}
        {activeTab === 'metadata' && (
          <MetadataView astMetadata={astMetadata} />
        )}

        {/* Tab 3: Repository Scanner Metrics */}
        {activeTab === 'scanner' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="glass-card p-5 rounded-2xl">
                <span className="text-xs font-semibold text-slate-400 uppercase">Python Files</span>
                <h3 className="text-3xl font-bold text-emerald-400 font-mono mt-1">{scanResult?.python || 0}</h3>
              </div>

              <div className="glass-card p-5 rounded-2xl">
                <span className="text-xs font-semibold text-slate-400 uppercase">JavaScript / TS</span>
                <h3 className="text-3xl font-bold text-amber-400 font-mono mt-1">{scanResult?.javascript || 0}</h3>
              </div>

              <div className="glass-card p-5 rounded-2xl">
                <span className="text-xs font-semibold text-slate-400 uppercase">React Files</span>
                <h3 className="text-3xl font-bold text-cyan-400 font-mono mt-1">{scanResult?.react || 0}</h3>
              </div>

              <div className="glass-card p-5 rounded-2xl">
                <span className="text-xs font-semibold text-slate-400 uppercase">Java Files</span>
                <h3 className="text-3xl font-bold text-orange-400 font-mono mt-1">{scanResult?.java || 0}</h3>
              </div>
            </div>

            {/* JSON Output Viewer for Scanner API */}
            <div className="glass-panel p-6 rounded-2xl border border-white/10 space-y-3">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center space-x-2">
                <FileCode className="w-4 h-4 text-indigo-400" />
                <span>Scanner Module API JSON Response</span>
              </h3>
              <pre className="bg-slate-950 p-4 rounded-xl font-mono text-xs text-indigo-300 border border-white/5 overflow-auto">
                {JSON.stringify(scanResult, null, 2)}
              </pre>
            </div>
          </div>
        )}

        <div className={activeTab === 'semantic' ? '' : 'hidden'}>
          <RepositoryChat key={id} repositoryId={id} onOpenFile={handleOpenSearchResult} />
        </div>

      </main>
    </div>
  );
};

export default RepositoryDetail;
