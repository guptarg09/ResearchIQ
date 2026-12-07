import React, { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useUploadDocument } from './hooks';
import { useProjects } from '../projects/hooks';
import { Button } from '../../components/ui/Button';
import { UploadCloud, X, FileText, AlertCircle, CheckCircle2 } from 'lucide-react';

interface UploadDocumentModalProps {
  isOpen: boolean;
  onClose: () => void;
  defaultProjectId?: number;
  onUploaded?: (documentId: number) => void;
}

export const UploadDocumentModal: React.FC<UploadDocumentModalProps> = ({
  isOpen,
  onClose,
  defaultProjectId,
  onUploaded,
}) => {
  const navigate = useNavigate();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [userSelectedProjectId, setUserSelectedProjectId] = useState<number | undefined>(undefined);
  const [isDragging, setIsDragging] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const { data: projects, isLoading: isLoadingProjects } = useProjects();
  const uploadMutation = useUploadDocument();

  // Derived effective project id
  const effectiveProjectId =
    defaultProjectId ?? userSelectedProjectId ?? (projects && projects.length > 0 ? projects[0].id : undefined);

  if (!isOpen) return null;

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      validateAndSetFile(file);
    }
  };

  const validateAndSetFile = (file: File) => {
    setErrorMessage(null);
    const validExtensions = ['.pdf', '.txt', '.md'];
    const hasValidExt = validExtensions.some((ext) =>
      file.name.toLowerCase().endsWith(ext)
    );

    if (!hasValidExt) {
      setErrorMessage('Unsupported file type. Please upload a PDF (.pdf), Plain Text (.txt), or Markdown (.md) file.');
      return;
    }

    if (file.size > 25 * 1024 * 1024) {
      setErrorMessage('File size exceeds the 25MB limit.');
      return;
    }

    setSelectedFile(file);
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) {
      validateAndSetFile(file);
    }
  };

  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) {
      setErrorMessage('Please select a document file to upload.');
      return;
    }

    const targetProjectId = effectiveProjectId;
    if (!targetProjectId) {
      setErrorMessage('Please select or create a project first.');
      return;
    }

    try {
      setErrorMessage(null);
      const document = await uploadMutation.mutateAsync({
        projectId: targetProjectId,
        file: selectedFile,
      });

      setSelectedFile(null);
      onUploaded?.(document.id);
      onClose();

      // Navigate to the document intelligence view
      navigate(`/documents/${document.id}`);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Upload failed. Please check network connection and retry.';
      setErrorMessage(msg);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4 animate-in fade-in duration-150">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200 w-full max-w-lg overflow-hidden">
        {/* Modal Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center">
              <UploadCloud className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-base font-semibold text-slate-900">Upload Research Document</h3>
              <p className="text-xs text-slate-500">Extracts text, generates summary, and builds structured study notes</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-600 p-1.5 rounded-lg hover:bg-slate-100 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {errorMessage && (
            <div className="p-3 text-xs rounded-xl bg-red-50 text-red-700 border border-red-200 flex items-start gap-2">
              <AlertCircle className="w-4 h-4 text-red-500 shrink-0 mt-0.5" />
              <span>{errorMessage}</span>
            </div>
          )}

          {/* Project selector */}
          {!defaultProjectId && (
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-700">Destination Project *</label>
              {isLoadingProjects ? (
                <div className="h-10 rounded-lg bg-slate-100 animate-pulse" />
              ) : projects && projects.length > 0 ? (
                <select
                  value={effectiveProjectId || ''}
                  onChange={(e) => setUserSelectedProjectId(Number(e.target.value))}
                  className="w-full px-3 py-2 text-sm bg-white border border-slate-200 rounded-lg text-slate-900 focus:outline-hidden focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500"
                  disabled={uploadMutation.isPending}
                >
                  {projects.map((proj) => (
                    <option key={proj.id} value={proj.id}>
                      {proj.name}
                    </option>
                  ))}
                </select>
              ) : (
                <div className="p-3 text-xs text-amber-800 bg-amber-50 rounded-lg border border-amber-200">
                  No projects found. Please create a project first before uploading documents.
                </div>
              )}
            </div>
          )}

          {/* Drag & Drop Area */}
          <div
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onClick={() => fileInputRef.current?.click()}
            className={`cursor-pointer border-2 border-dashed rounded-xl p-6 text-center transition-all ${isDragging
                ? 'border-indigo-500 bg-indigo-50/50 scale-[1.01]'
                : selectedFile
                  ? 'border-emerald-300 bg-emerald-50/30'
                  : 'border-slate-200 hover:border-indigo-400 bg-slate-50/50 hover:bg-slate-50'
              }`}
          >
            <input
              type="file"
              ref={fileInputRef}
              onChange={handleFileChange}
              accept=".pdf,.txt,.md,text/plain,text/markdown,application/pdf"
              className="hidden"
              disabled={uploadMutation.isPending}
            />

            {selectedFile ? (
              <div className="flex flex-col items-center gap-2">
                <div className="w-12 h-12 rounded-xl bg-emerald-100 text-emerald-600 flex items-center justify-center">
                  <CheckCircle2 className="w-6 h-6" />
                </div>
                <div className="space-y-0.5">
                  <p className="text-sm font-semibold text-slate-800 break-all">{selectedFile.name}</p>
                  <p className="text-xs text-slate-500">
                    {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB • Ready to analyze
                  </p>
                </div>
                <p className="text-xs text-indigo-600 font-medium hover:underline mt-1">
                  Click or drag another file to replace
                </p>
              </div>
            ) : (
              <div className="flex flex-col items-center gap-2">
                <div className="w-12 h-12 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center">
                  <FileText className="w-6 h-6" />
                </div>
                <div className="space-y-1">
                  <p className="text-sm font-semibold text-slate-700">
                    Click to select or drag and drop document
                  </p>
                  <p className="text-xs text-slate-400">PDF, Markdown (.md), or Plain Text (.txt) up to 25MB</p>
                </div>
              </div>
            )}
          </div>

          {/* Action buttons */}
          <div className="flex items-center justify-end gap-3 pt-2">
            <Button
              type="button"
              variant="outline"
              onClick={onClose}
              disabled={uploadMutation.isPending}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              variant="primary"
              disabled={!selectedFile || uploadMutation.isPending || !effectiveProjectId}
              isLoading={uploadMutation.isPending}
            >
              Upload & Analyze
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};
