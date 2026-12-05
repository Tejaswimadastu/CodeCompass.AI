import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  AlertCircle, CheckCircle2, Download, FileText, FolderGit2, LoaderCircle,
  RefreshCw, Save, UploadCloud,
} from 'lucide-react';
import Navbar from '../components/Navbar';
import { documentationApi } from '../api/documentationApi';
import { repoApi } from '../api/repoApi';

const EMPTY_DETAILS = {
  project_title: '',
  student_names: '',
  roll_numbers: '',
  college_name: '',
  department: '',
  guide_name: '',
  academic_year: '',
  abstract: '',
};
const MAX_TEMPLATE_SIZE = 10 * 1024 * 1024;
const MAX_ZIP_SIZE = 100 * 1024 * 1024;

const getErrorMessage = (error, fallback) => {
  const detail = error.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map((item) => item.msg).join('. ');
  if (!error.response) return 'Cannot connect to the backend. Check that the API server is running.';
  return fallback;
};

const formatBytes = (bytes) => `${(bytes / (1024 * 1024)).toFixed(1)} MB`;

const DocumentationGenerator = () => {
  const [searchParams] = useSearchParams();
  const templateInput = useRef(null);
  const [repositories, setRepositories] = useState([]);
  const [repositoryId, setRepositoryId] = useState(searchParams.get('repository') || '');
  const [mode, setMode] = useState('built_in');
  const [style, setStyle] = useState('academic');
  const [templateFile, setTemplateFile] = useState(null);
  const [template, setTemplate] = useState(null);
  const [details, setDetails] = useState(EMPTY_DETAILS);
  const [analysis, setAnalysis] = useState(null);
  const [draft, setDraft] = useState(null);
  const [downloadFile, setDownloadFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loadingMessage, setLoadingMessage] = useState('');
  const [error, setError] = useState('');
  const [githubUrl, setGithubUrl] = useState('');

  const repository = useMemo(
    () => repositories.find((item) => String(item.id) === String(repositoryId)),
    [repositories, repositoryId]
  );
  const scannedRepositories = repositories.filter((item) => item.status === 'scanned');
  const hasDraft = Boolean(draft?.draft_id);

  const loadRepositories = async () => {
    const list = await repoApi.listRepositories();
    setRepositories(list);
    if (!repositoryId && list.length) {
      const firstScanned = list.find((item) => item.status === 'scanned');
      if (firstScanned) setRepositoryId(String(firstScanned.id));
    }
  };

  useEffect(() => {
    loadRepositories().catch((loadError) => {
      setError(getErrorMessage(loadError, 'Could not load your repositories.'));
    });
  }, []);

  useEffect(() => {
    if (!downloadFile?.url) return undefined;
    return () => URL.revokeObjectURL(downloadFile.url);
  }, [downloadFile]);

  const handleRepositoryChange = (event) => {
    setRepositoryId(event.target.value);
    setAnalysis(null);
    setDraft(null);
    setDownloadFile(null);
    setTemplate(null);
    setTemplateFile(null);
    setError('');
  };

  const handleTemplateSelect = (event) => {
    const selected = event.target.files?.[0];
    event.target.value = '';
    if (!selected) return;
    if (!/\.(docx|pdf)$/i.test(selected.name)) {
      setError('Choose a Microsoft Word .docx or PDF template.');
      return;
    }
    if (selected.size > MAX_TEMPLATE_SIZE) {
      setError('Templates must be 10 MB or smaller.');
      return;
    }
    setTemplateFile(selected);
    setTemplate(null);
    setError('');
  };

  const uploadTemplate = async () => {
    if (!repositoryId || !templateFile) return;
    setLoading(true);
    setLoadingMessage('Reading template headings and layout...');
    setError('');
    try {
      const uploaded = await documentationApi.uploadTemplate(repositoryId, templateFile);
      setTemplate(uploaded);
      setTemplateFile(null);
    } catch (uploadError) {
      setError(getErrorMessage(uploadError, 'Could not read the template.'));
    } finally {
      setLoading(false);
      setLoadingMessage('');
    }
  };

  const analyzeRepository = async () => {
    if (!repositoryId) return;
    setLoading(true);
    setLoadingMessage('Analyzing source files, dependencies, API routes, and Python AST metadata...');
    setError('');
    try {
      const result = await documentationApi.analyze(repositoryId);
      setAnalysis(result);
    } catch (analysisError) {
      setError(getErrorMessage(analysisError, 'Repository analysis failed.'));
    } finally {
      setLoading(false);
      setLoadingMessage('');
    }
  };

  const generateDraft = async () => {
    if (!repositoryId) return;
    if (mode === 'custom_template' && !template) {
      setError('Upload a PDF or DOCX template before generating a custom-template draft.');
      return;
    }
    setLoading(true);
    setLoadingMessage('Building an evidence-based draft from the scanned repository...');
    setError('');
    try {
      const created = await documentationApi.generateDraft(repositoryId, {
        mode,
        style: mode === 'built_in' ? style : 'academic',
        template_id: mode === 'custom_template' ? template.template_id : null,
        details,
      });
      setDraft(created);
      setDownloadFile(null);
      setAnalysis(created.analysis);
    } catch (generationError) {
      setError(getErrorMessage(generationError, 'Could not generate the documentation draft.'));
    } finally {
      setLoading(false);
      setLoadingMessage('');
    }
  };

  const updateSection = (sectionId, content) => {
    setDraft((current) => ({
      ...current,
      sections: current.sections.map((section) => (
        section.id === sectionId ? { ...section, content } : section
      )),
    }));
  };

  const persistDraft = async () => {
    if (!draft) return null;
    const saved = await documentationApi.updateDraft(draft.draft_id, draft.sections);
    setDraft(saved);
    return saved;
  };

  const saveDraft = async () => {
    setLoading(true);
    setLoadingMessage('Saving your edits...');
    setError('');
    try {
      await persistDraft();
    } catch (saveError) {
      setError(getErrorMessage(saveError, 'Could not save your draft.'));
    } finally {
      setLoading(false);
      setLoadingMessage('');
    }
  };

  const regenerateSection = async (sectionId) => {
    setLoading(true);
    setLoadingMessage('Regenerating this section from repository evidence...');
    setError('');
    try {
      await persistDraft();
      const updated = await documentationApi.regenerateSection(draft.draft_id, sectionId);
      setDraft(updated);
    } catch (regenerateError) {
      setError(getErrorMessage(regenerateError, 'Could not regenerate this section.'));
    } finally {
      setLoading(false);
      setLoadingMessage('');
    }
  };

  const downloadDocument = async () => {
    setLoading(true);
    const format = draft.output_format === 'pdf' ? 'PDF' : 'Word document';
    setLoadingMessage(`Creating your ${format}...`);
    setError('');
    try {
      if (!draft.finalized) await persistDraft();
      const finalized = await documentationApi.finalize(draft.draft_id);
      const blob = await documentationApi.download(finalized.document_id);
      const objectUrl = URL.createObjectURL(blob);
      setDownloadFile({ url: objectUrl, filename: finalized.filename });
      const anchor = document.createElement('a');
      anchor.href = objectUrl;
      anchor.download = finalized.filename;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      setDraft((current) => ({
        ...current,
        finalized: true,
        output_format: finalized.output_format,
      }));
    } catch (downloadError) {
      setError(getErrorMessage(downloadError, 'Could not generate or download the DOCX file.'));
    } finally {
      setLoading(false);
      setLoadingMessage('');
    }
  };

  const uploadRepositoryZip = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    if (!file.name.toLowerCase().endsWith('.zip')) {
      setError('Choose a ZIP archive to upload a repository.');
      return;
    }
    if (file.size > MAX_ZIP_SIZE) {
      setError('Repository ZIP files must be 100 MB or smaller.');
      return;
    }
    setLoading(true);
    setLoadingMessage('Uploading, extracting, and scanning the repository...');
    setError('');
    try {
      const result = await repoApi.uploadZip(file);
      await loadRepositories();
      setRepositoryId(String(result.repository_id));
      setAnalysis(null);
      setDraft(null);
      setTemplate(null);
      setTemplateFile(null);
    } catch (uploadError) {
      setError(getErrorMessage(uploadError, 'Repository ZIP upload failed.'));
    } finally {
      setLoading(false);
      setLoadingMessage('');
    }
  };

  const importGithub = async (event) => {
    event.preventDefault();
    if (!githubUrl.trim()) return;
    setLoading(true);
    setLoadingMessage('Importing and scanning the public GitHub repository...');
    setError('');
    try {
      const result = await repoApi.importGithubRepo(githubUrl.trim());
      await loadRepositories();
      setRepositoryId(String(result.repository_id));
      setGithubUrl('');
      setAnalysis(null);
      setDraft(null);
      setTemplate(null);
    } catch (importError) {
      setError(getErrorMessage(importError, 'GitHub repository import failed.'));
    } finally {
      setLoading(false);
      setLoadingMessage('');
    }
  };

  const setDetail = (field, value) => {
    setDetails((current) => ({ ...current, [field]: value }));
  };

  const stepClass = (complete) => (
    `flex items-center gap-2 text-xs font-semibold ${complete ? 'text-emerald-300' : 'text-slate-400'}`
  );

  return (
    <div className="min-h-screen bg-[#0B0F17]">
      <Navbar />
      <main className="mx-auto max-w-6xl space-y-6 p-4 sm:p-6">
        <header className="glass-panel rounded-2xl border border-white/10 p-5 sm:p-7">
          <div className="flex items-start gap-3">
            <div className="rounded-xl bg-indigo-500/15 p-3 text-indigo-300">
              <FileText className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-2xl font-extrabold text-white">Documentation Generator</h1>
              <p className="mt-1 text-sm text-slate-400">
                Build an editable, source-grounded project report. No chatbot or AI API key required.
              </p>
            </div>
          </div>
          <div className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-5">
            {[
              ['1', 'Select repository', Boolean(repository)],
              ['2', 'Choose template', mode === 'built_in' || Boolean(template)],
              ['3', 'Analyze project', Boolean(analysis)],
              ['4', 'Review draft', hasDraft],
              ['5', 'Download DOCX', Boolean(draft?.finalized)],
            ].map(([number, label, complete]) => (
              <div key={number} className={stepClass(complete)}>
                <span className={`flex h-6 w-6 items-center justify-center rounded-full border ${complete ? 'border-emerald-400/40 bg-emerald-500/10' : 'border-white/10'}`}>
                  {complete ? <CheckCircle2 className="h-4 w-4" /> : number}
                </span>
                <span>{label}</span>
              </div>
            ))}
          </div>
        </header>

        {error && (
          <div className="flex items-start gap-2 rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-300" role="alert">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
        {loading && (
          <div className="flex items-center gap-3 rounded-xl border border-indigo-400/20 bg-indigo-500/10 p-4 text-sm text-indigo-100" role="status">
            <LoaderCircle className="h-5 w-5 animate-spin" />
            {loadingMessage}
          </div>
        )}

        <section className="glass-panel space-y-4 rounded-2xl border border-white/10 p-5">
          <div className="flex items-center gap-2">
            <FolderGit2 className="h-4 w-4 text-cyan-300" />
            <h2 className="text-base font-bold text-white">1. Select Repository</h2>
          </div>
          <select
            value={repositoryId}
            onChange={handleRepositoryChange}
            className="glass-input w-full rounded-lg px-3 py-3 text-sm sm:max-w-2xl"
            aria-label="Select scanned repository"
          >
            <option value="">Select a scanned repository</option>
            {repositories.map((item) => (
              <option key={item.id} value={item.id}>
                {item.repository_name} · {item.status} · {item.total_files} files
              </option>
            ))}
          </select>
          {repository && (
            <div className="grid gap-3 rounded-xl border border-white/10 bg-slate-950/50 p-4 text-xs sm:grid-cols-2 lg:grid-cols-4">
              <p><span className="text-slate-500">Repository</span><br /><span className="font-semibold text-white">{repository.repository_name}</span></p>
              <p><span className="text-slate-500">Files / folders</span><br /><span className="text-slate-200">{repository.total_files} / {repository.total_folders}</span></p>
              <p><span className="text-slate-500">Languages</span><br /><span className="text-slate-200">Python {repository.python_files} · JS/TS {repository.javascript_files} · Java {repository.java_files}</span></p>
              <p><span className="text-slate-500">Scan status</span><br /><span className={repository.status === 'scanned' ? 'text-emerald-300' : 'text-amber-300'}>{repository.status}</span></p>
            </div>
          )}
          {scannedRepositories.length === 0 && (
            <p className="text-xs text-amber-200">No scanned repositories are available. Upload a ZIP or import a public GitHub repository below.</p>
          )}
          <div className="flex flex-col gap-3 border-t border-white/10 pt-4 sm:flex-row sm:items-center">
            <label className="inline-flex cursor-pointer items-center justify-center gap-2 rounded-lg border border-white/10 px-4 py-2.5 text-xs font-semibold text-slate-200 hover:bg-white/5">
              <UploadCloud className="h-4 w-4" /> Upload repository ZIP
              <input type="file" accept=".zip,application/zip" className="hidden" onChange={uploadRepositoryZip} />
            </label>
            <form onSubmit={importGithub} className="flex min-w-0 flex-1 gap-2">
              <input
                type="url"
                value={githubUrl}
                onChange={(event) => setGithubUrl(event.target.value)}
                placeholder="https://github.com/owner/repository"
                className="glass-input min-w-0 flex-1 rounded-lg px-3 py-2.5 text-xs"
                aria-label="GitHub repository URL"
              />
              <button type="submit" disabled={!githubUrl.trim() || loading} className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white disabled:opacity-50">
                Import GitHub
              </button>
            </form>
          </div>
        </section>

        <section className="glass-panel space-y-4 rounded-2xl border border-white/10 p-5">
          <h2 className="text-base font-bold text-white">2. Do you have a project documentation template?</h2>
          <div className="grid gap-3 md:grid-cols-2">
            <button
              type="button"
              onClick={() => { setMode('custom_template'); setDraft(null); setDownloadFile(null); setTemplate(null); setError(''); }}
              className={`rounded-xl border p-4 text-left transition-colors ${mode === 'custom_template' ? 'border-indigo-400/50 bg-indigo-500/10' : 'border-white/10 bg-white/[0.02] hover:bg-white/[0.05]'}`}
            >
              <span className="font-semibold text-white">I have a template</span>
              <span className="mt-1 block text-xs text-slate-400">Upload a PDF or DOCX template; PDF pages are retained in the final PDF.</span>
            </button>
            <button
              type="button"
              onClick={() => { setMode('built_in'); setTemplate(null); setTemplateFile(null); setDraft(null); setDownloadFile(null); setError(''); }}
              className={`rounded-xl border p-4 text-left transition-colors ${mode === 'built_in' ? 'border-indigo-400/50 bg-indigo-500/10' : 'border-white/10 bg-white/[0.02] hover:bg-white/[0.05]'}`}
            >
              <span className="font-semibold text-white">I don’t have a template</span>
              <span className="mt-1 block text-xs text-slate-400">Use a professional built-in software project report structure.</span>
            </button>
          </div>

          {mode === 'custom_template' ? (
            <div className="rounded-xl border border-white/10 bg-slate-950/40 p-4">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <p className="text-sm font-semibold text-white">Custom PDF or DOCX template</p>
                  <p className="mt-1 text-xs text-slate-400">Maximum 10 MB. PDF pages are kept and the generated report is appended; DOCX formatting is retained.</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <input ref={templateInput} type="file" accept=".docx,.pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,application/pdf" className="hidden" onChange={handleTemplateSelect} />
                  <button type="button" onClick={() => templateInput.current?.click()} disabled={!repository || loading} className="rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-200 disabled:opacity-50">
                    {template ? 'Replace template' : 'Choose PDF or DOCX'}
                  </button>
                  {templateFile && (
                    <button type="button" onClick={uploadTemplate} disabled={!repository || loading} className="rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white disabled:opacity-50">
                      Analyze template
                    </button>
                  )}
                </div>
              </div>
              {templateFile && <p className="mt-3 text-xs text-cyan-200">{templateFile.name} · {formatBytes(templateFile.size)}</p>}
              {template && (
                <div className="mt-3 rounded-lg border border-emerald-400/20 bg-emerald-500/5 p-3 text-xs text-emerald-200">
                  Template ready: {template.filename} · {template.outline.length} headings · {template.tables?.length || 0} tables · {template.header_footer?.headers?.length || 0} headers / {template.header_footer?.footers?.length || 0} footers
                </div>
              )}
            </div>
          ) : (
            <div className="space-y-3 rounded-xl border border-cyan-400/20 bg-cyan-500/5 p-4">
              <p className="text-sm text-cyan-100">No problem! CodeCompass AI will create a professional software project documentation structure automatically.</p>
              <label className="block text-xs font-semibold text-slate-300">
                Document style
                <select value={style} onChange={(event) => setStyle(event.target.value)} className="glass-input mt-2 w-full rounded-lg px-3 py-2.5 text-sm sm:max-w-md">
                  <option value="academic">Standard Academic Project Report</option>
                  <option value="technical">Technical Software Documentation</option>
                  <option value="final_year">Final-Year Engineering Project Report</option>
                </select>
              </label>
            </div>
          )}
        </section>

        <section className="glass-panel space-y-4 rounded-2xl border border-white/10 p-5">
          <h2 className="text-base font-bold text-white">3. Optional Project Details</h2>
          <p className="text-xs text-slate-400">Unknown personal and institutional details remain placeholders; they are never invented.</p>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {[
              ['project_title', 'Project title'],
              ['student_names', 'Student name(s)'],
              ['roll_numbers', 'Roll number(s)'],
              ['college_name', 'College / organization'],
              ['department', 'Department'],
              ['guide_name', 'Guide / supervisor'],
              ['academic_year', 'Academic year'],
            ].map(([field, label]) => (
              <label key={field} className="text-xs font-medium text-slate-300">
                {label}
                {field === 'student_names' || field === 'roll_numbers' ? (
                  <textarea
                    value={details[field]}
                    onChange={(event) => setDetail(field, event.target.value)}
                    maxLength={500}
                    rows={3}
                    placeholder={field === 'student_names' ? 'Enter one team member per line' : 'Enter one roll number per line, in the same order'}
                    className="glass-input mt-1.5 w-full rounded-lg px-3 py-2.5 text-sm"
                  />
                ) : (
                  <input value={details[field]} onChange={(event) => setDetail(field, event.target.value)} maxLength={500} className="glass-input mt-1.5 w-full rounded-lg px-3 py-2.5 text-sm" />
                )}
              </label>
            ))}
          </div>
          <label className="block text-xs font-medium text-slate-300">
            Abstract or project summary (optional)
            <textarea value={details.abstract} onChange={(event) => setDetail('abstract', event.target.value)} maxLength={5000} rows={3} className="glass-input mt-1.5 w-full rounded-lg px-3 py-2.5 text-sm" />
          </label>
        </section>

        <section className="glass-panel space-y-4 rounded-2xl border border-white/10 p-5">
          <h2 className="text-base font-bold text-white">4. Analyze and Generate Draft</h2>
          <div className="flex flex-col gap-2 sm:flex-row">
            <button type="button" onClick={analyzeRepository} disabled={!repository || loading} className="rounded-lg border border-cyan-400/20 bg-cyan-500/10 px-4 py-2.5 text-xs font-semibold text-cyan-100 disabled:opacity-50">
              Analyze Repository
            </button>
            <button type="button" onClick={generateDraft} disabled={!repository || loading || (mode === 'custom_template' && !template)} className="rounded-lg bg-indigo-600 px-4 py-2.5 text-xs font-semibold text-white disabled:opacity-50">
              Generate Documentation Draft
            </button>
          </div>
          {analysis && (
            <div className="grid gap-3 rounded-xl border border-white/10 bg-slate-950/40 p-4 text-xs sm:grid-cols-2">
              <p><span className="text-slate-500">Analyzed files</span><br />{analysis.analyzed_files} / scanner count {analysis.total_files}</p>
              <p><span className="text-slate-500">Technologies</span><br />{analysis.frameworks_and_libraries.join(', ') || 'Not confidently identified'}</p>
              <p><span className="text-slate-500">Detected API routes</span><br />{analysis.api_endpoints.length}</p>
              <p><span className="text-slate-500">Python AST symbols</span><br />{analysis.python_symbols.length}</p>
            </div>
          )}
        </section>

        {draft && (
          <>
            <section className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_20rem]">
              <div className="glass-panel space-y-4 rounded-2xl border border-white/10 p-5">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h2 className="text-base font-bold text-white">5. Review and Edit Raw Draft</h2>
                    <p className="mt-1 text-xs text-slate-400">{draft.title} · {draft.mode === 'custom_template' ? `Custom template: ${draft.template_filename}` : style} · {draft.sections.length} sections</p>
                  </div>
                  <button type="button" onClick={saveDraft} disabled={loading || draft.finalized} className="inline-flex items-center justify-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-200 disabled:opacity-50">
                    <Save className="h-3.5 w-3.5" /> Save edits
                  </button>
                </div>
                <div className="space-y-3">
                  {draft.sections.map((section) => (
                    <article key={section.id} className="rounded-xl border border-white/10 bg-slate-950/40 p-4">
                      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                        <h3 className="text-sm font-semibold text-cyan-100">{section.title}</h3>
                        <div className="flex items-center gap-2">
                          <span className={`rounded-full px-2 py-1 text-[10px] ${section.status === 'completed' ? 'bg-emerald-500/10 text-emerald-300' : section.status === 'missing' ? 'bg-amber-500/10 text-amber-200' : 'bg-slate-700/50 text-slate-300'}`}>
                            {section.status}
                          </span>
                          <button type="button" onClick={() => regenerateSection(section.id)} disabled={loading || draft.finalized} title="Regenerate this section from repository evidence" className="rounded-md p-1.5 text-slate-400 hover:bg-white/5 hover:text-white disabled:opacity-50">
                            <RefreshCw className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>
                      {section.sources?.length > 0 && <p className="mb-2 text-[10px] text-slate-500">Evidence: {section.sources.join(' · ')}</p>}
                      <textarea
                        value={section.content}
                        onChange={(event) => updateSection(section.id, event.target.value)}
                        disabled={draft.finalized}
                        rows={Math.min(12, Math.max(3, section.content.split('\n').length))}
                        className="glass-input w-full rounded-lg px-3 py-2.5 text-xs leading-relaxed disabled:opacity-70"
                        aria-label={`Edit ${section.title}`}
                      />
                    </article>
                  ))}
                </div>
              </div>

              <aside className="space-y-4">
                <div className="glass-panel rounded-2xl border border-amber-400/20 p-5">
                  <h3 className="text-sm font-bold text-amber-100">Missing information</h3>
                  <ul className="mt-3 list-disc space-y-2 pl-4 text-xs text-amber-100/80">
                    {draft.missing_information.map((item) => <li key={item}>{item}</li>)}
                  </ul>
                </div>
                <div className="glass-panel rounded-2xl border border-white/10 p-5">
                  <h3 className="text-sm font-bold text-slate-200">Warnings and assumptions</h3>
                  <ul className="mt-3 list-disc space-y-2 pl-4 text-xs text-slate-400">
                    {draft.warnings.length
                      ? draft.warnings.map((item) => <li key={item}>{item}</li>)
                      : <li>Static analysis only; runtime behavior and test results are not assumed.</li>}
                  </ul>
                </div>
                {draft.analysis.directory_tree && (
                  <details className="glass-panel rounded-2xl border border-white/10 p-5">
                    <summary className="cursor-pointer text-sm font-bold text-slate-200">Repository evidence and structure</summary>
                    <pre className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap font-mono text-[10px] leading-relaxed text-slate-400">{draft.analysis.directory_tree}</pre>
                  </details>
                )}
              </aside>
            </section>

            <section className="glass-panel flex flex-col gap-3 rounded-2xl border border-indigo-400/20 p-5 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h2 className="text-base font-bold text-white">6. Generate Final Documentation</h2>
                <p className="mt-1 text-xs text-slate-400">
                  {draft.output_format === 'pdf'
                    ? 'Keeps your uploaded PDF pages and appends the generated report.'
                    : 'Creates an editable Microsoft Word .docx file using your saved edits.'}
                </p>
              </div>
              <div className="flex flex-col items-stretch gap-2">
                <button type="button" onClick={downloadDocument} disabled={loading} className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-5 py-3 text-xs font-bold text-white hover:bg-indigo-500 disabled:opacity-50">
                  <Download className="h-4 w-4" />
                  {draft.finalized
                    ? `Download Documentation (.${draft.output_format})`
                    : `Generate & Download ${draft.output_format.toUpperCase()}`}
                </button>
                {downloadFile && (
                  <a
                    href={downloadFile.url}
                    download={downloadFile.filename}
                    className="text-center text-xs font-semibold text-cyan-200 underline underline-offset-2"
                  >
                    If the download didn’t start, click here
                  </a>
                )}
              </div>
            </section>
          </>
        )}
      </main>
    </div>
  );
};

export default DocumentationGenerator;
