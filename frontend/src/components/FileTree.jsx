import React, { useState } from 'react';
import { Folder, FolderOpen, FileText, ChevronRight, ChevronDown, Code, FileCode, FileSpreadsheet } from 'lucide-react';

const TreeNode = ({ node, onSelectFile, selectedFilePath }) => {
  const [isOpen, setIsOpen] = useState(false);

  const isFolder = node.type === 'folder';
  const isSelected = selectedFilePath === node.path;

  const toggleOpen = (e) => {
    e.stopPropagation();
    setIsOpen(!isOpen);
  };

  const getFileIcon = (fileName, language) => {
    if (language === 'python') return <FileCode className="w-4 h-4 text-emerald-400" />;
    if (language === 'javascript' || language === 'react') return <Code className="w-4 h-4 text-amber-400" />;
    if (language === 'java') return <FileCode className="w-4 h-4 text-orange-400" />;
    if (language === 'json' || language === 'markdown') return <FileSpreadsheet className="w-4 h-4 text-sky-400" />;
    return <FileText className="w-4 h-4 text-slate-400" />;
  };

  return (
    <div className="select-none text-sm">
      <div
        onClick={() => {
          if (isFolder) {
            setIsOpen(!isOpen);
          } else {
            onSelectFile(node.path);
          }
        }}
        className={`flex items-center space-x-2 py-1.5 px-2.5 rounded-lg cursor-pointer transition-colors duration-150 ${
          isSelected
            ? 'bg-indigo-600/30 text-indigo-200 font-medium border border-indigo-500/40'
            : 'hover:bg-white/5 text-slate-300 hover:text-white'
        }`}
      >
        {isFolder ? (
          <>
            <span onClick={toggleOpen} className="text-slate-500 hover:text-slate-300">
              {isOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
            </span>
            {isOpen ? (
              <FolderOpen className="w-4 h-4 text-indigo-400 flex-shrink-0" />
            ) : (
              <Folder className="w-4 h-4 text-indigo-400/70 flex-shrink-0" />
            )}
          </>
        ) : (
          <>
            <span className="w-4"></span>
            {getFileIcon(node.name, node.language)}
          </>
        )}

        <span className="truncate">{node.name}</span>
        
        {!isFolder && node.size !== undefined && (
          <span className="ml-auto text-[11px] font-mono text-slate-500">
            {node.size > 1024 ? `${(node.size / 1024).toFixed(1)} KB` : `${node.size} B`}
          </span>
        )}
      </div>

      {isFolder && isOpen && node.children && (
        <div className="ml-4 pl-2 border-l border-white/10 space-y-0.5 mt-0.5">
          {node.children.map((childNode, index) => (
            <TreeNode
              key={childNode.path || index}
              node={childNode}
              onSelectFile={onSelectFile}
              selectedFilePath={selectedFilePath}
            />
          ))}
        </div>
      )}
    </div>
  );
};

const FileTree = ({ tree, onSelectFile, selectedFilePath }) => {
  if (!tree || tree.length === 0) {
    return (
      <div className="p-4 text-center text-slate-500 text-xs font-medium">
        No files or directories found in repository.
      </div>
    );
  }

  return (
    <div className="space-y-0.5 p-2">
      {tree.map((node, index) => (
        <TreeNode
          key={node.path || index}
          node={node}
          onSelectFile={onSelectFile}
          selectedFilePath={selectedFilePath}
        />
      ))}
    </div>
  );
};

export default FileTree;
