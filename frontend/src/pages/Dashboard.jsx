import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import StatCard from '../components/StatCard';
import { dashboardApi } from '../api/dashboardApi';
import { repoApi } from '../api/repoApi';
import { FolderGit2, FileCode2, Folders, Code, Box, UploadCloud, Trash2, ArrowUpRight, Cpu, FileText } from 'lucide-react';

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [repositories, setRepositories] = useState([]);
  const [loading, setLoading] = useState(true);

  const navigate = useNavigate();

  const fetchDashboardData = async () => {
    try {
      setLoading(true);
      const [statsData, repoList] = await Promise.all([
        dashboardApi.getStats(),
        repoApi.listRepositories()
      ]);
      setStats(statsData);
      setRepositories(repoList);
    } catch (err) {
      console.error("Error fetching dashboard data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const handleDeleteRepo = async (id, name, e) => {
    e.stopPropagation();
    if (window.confirm(`Are you sure you want to delete repository "${name}"?`)) {
      try {
        await repoApi.deleteRepository(id);
        fetchDashboardData();
      } catch (err) {
        alert("Failed to delete repository.");
      }
    }
  };

  return (
    <div className="min-h-screen bg-[#0B0F17] flex flex-col">
      <Navbar />

      <main className="flex-1 max-w-7xl w-full mx-auto p-6 space-y-8">
        
        {/* Header Banner */}
        <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 glass-panel p-6 rounded-3xl border border-white/10">
          <div>
            <h1 className="text-2xl font-extrabold text-white tracking-tight">Software Engineering Intelligence Dashboard</h1>
            <p className="text-xs text-slate-400 mt-1">
              Real-time repository analysis, file structure mapping, and AST metadata summary
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => navigate('/documentation')}
              className="flex items-center space-x-2 py-2.5 px-4 rounded-xl border border-cyan-400/20 bg-cyan-500/10 text-cyan-200 hover:bg-cyan-500/20 font-semibold text-xs transition-all"
            >
              <FileText className="w-4 h-4" />
              <span>Documentation Generator</span>
            </button>
            <button
              onClick={() => navigate('/upload')}
              className="flex items-center space-x-2 py-2.5 px-4 rounded-xl bg-gradient-to-r from-indigo-600 to-indigo-500 hover:from-indigo-500 hover:to-indigo-400 text-white font-semibold text-xs shadow-lg shadow-indigo-500/20 transition-all"
            >
              <UploadCloud className="w-4 h-4" />
              <span>Upload New ZIP</span>
            </button>
          </div>
        </div>

        {/* Loading Spinner */}
        {loading ? (
          <div className="py-20 flex flex-col items-center justify-center space-y-4">
            <div className="w-10 h-10 border-4 border-indigo-500/30 border-t-indigo-500 rounded-full animate-spin"></div>
            <p className="text-xs font-medium text-slate-400">Loading workspace intelligence metrics...</p>
          </div>
        ) : (
          <>
            {/* Stat Cards Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
              <StatCard
                title="Repositories"
                value={stats?.total_repositories || 0}
                icon={FolderGit2}
                description="Uploaded ZIP projects"
                gradient="from-indigo-500 to-blue-600"
              />
              <StatCard
                title="Total Files"
                value={stats?.total_files || 0}
                icon={FileCode2}
                description="Source code files"
                gradient="from-cyan-500 to-teal-600"
              />
              <StatCard
                title="Total Folders"
                value={stats?.total_folders || 0}
                icon={Folders}
                description="Directories mapped"
                gradient="from-emerald-500 to-green-600"
              />
              <StatCard
                title="Python Functions"
                value={stats?.total_functions || 0}
                icon={Code}
                description="Extracted via AST"
                gradient="from-amber-500 to-orange-600"
              />
              <StatCard
                title="Python Classes"
                value={stats?.total_classes || 0}
                icon={Box}
                description="Extracted via AST"
                gradient="from-purple-500 to-indigo-600"
              />
            </div>

            {/* Repositories List Table / Grid */}
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-bold text-white tracking-tight flex items-center space-x-2">
                  <FolderGit2 className="w-4 h-4 text-indigo-400" />
                  <span>Analyzed Repositories</span>
                </h3>
                <span className="text-xs text-slate-400">{repositories.length} Total</span>
              </div>

              {repositories.length === 0 ? (
                <div className="glass-card p-12 text-center rounded-2xl border border-white/10 space-y-4">
                  <Cpu className="w-12 h-12 text-slate-600 mx-auto" />
                  <h4 className="text-sm font-semibold text-slate-300">No Repositories Uploaded Yet</h4>
                  <p className="text-xs text-slate-500 max-w-sm mx-auto">
                    Upload your first project ZIP file to start extracting repository file trees and AST structural metadata.
                  </p>
                  <button
                    onClick={() => navigate('/upload')}
                    className="py-2.5 px-5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-xs shadow-lg shadow-indigo-500/20"
                  >
                    Upload Repository ZIP
                  </button>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {repositories.map((repo) => (
                    <div
                      key={repo.id}
                      onClick={() => navigate(`/repository/${repo.id}`)}
                      className="glass-card p-5 rounded-2xl border border-white/10 hover:border-indigo-500/40 cursor-pointer space-y-4 group transition-all"
                    >
                      <div className="flex items-start justify-between">
                        <div>
                          <h4 className="text-base font-bold text-white group-hover:text-indigo-300 transition-colors flex items-center space-x-2">
                            <span>{repo.repository_name}</span>
                            <ArrowUpRight className="w-4 h-4 text-slate-500 group-hover:text-indigo-400 transition-colors" />
                          </h4>
                          <p className="text-xs text-slate-400 mt-0.5">
                            Uploaded on {new Date(repo.created_at).toLocaleDateString()}
                          </p>
                        </div>

                        <button
                          onClick={(e) => handleDeleteRepo(repo.id, repo.repository_name, e)}
                          className="p-1.5 rounded-lg text-slate-500 hover:text-red-400 hover:bg-red-500/10 transition-colors"
                          title="Delete Repository"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>

                      {/* File Counts Breakdown Badges */}
                      <div className="grid grid-cols-4 gap-2 pt-1 font-mono text-[11px]">
                        <div className="bg-slate-950/60 p-2 rounded-lg text-center border border-white/5">
                          <span className="text-slate-500 text-[9px] uppercase block">Python</span>
                          <span className="text-emerald-400 font-bold">{repo.python_files}</span>
                        </div>
                        <div className="bg-slate-950/60 p-2 rounded-lg text-center border border-white/5">
                          <span className="text-slate-500 text-[9px] uppercase block">JavaScript</span>
                          <span className="text-amber-400 font-bold">{repo.javascript_files}</span>
                        </div>
                        <div className="bg-slate-950/60 p-2 rounded-lg text-center border border-white/5">
                          <span className="text-slate-500 text-[9px] uppercase block">React</span>
                          <span className="text-cyan-400 font-bold">{repo.react_files}</span>
                        </div>
                        <div className="bg-slate-950/60 p-2 rounded-lg text-center border border-white/5">
                          <span className="text-slate-500 text-[9px] uppercase block">Java</span>
                          <span className="text-orange-400 font-bold">{repo.java_files}</span>
                        </div>
                      </div>

                    </div>
                  ))}
                </div>
              )}
            </div>

          </>
        )}

      </main>
    </div>
  );
};

export default Dashboard;
