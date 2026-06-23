"use client";

import React, { useState, useRef, useCallback } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import api from "@/lib/api";
import Link from "next/link";

interface ResumeFile {
  id: string;
  file_type: string;
  s3_key: string;
  file_size: number | null;
  mime_type: string | null;
  is_primary: boolean;
  created_at: string;
}

interface MasterResume {
  id: string;
  name: string;
  is_default: boolean;
  content_markdown: string | null;
  parsing_status: string;
  created_at: string;
  updated_at: string;
  files: ResumeFile[];
}

interface UploadResponse {
  resume_id: string;
  file_id: string;
  version_id: string;
  status: string;
  message: string;
}

const STATUS_STYLES: Record<string, string> = {
  completed: "border-[#39FF14] text-[#39FF14]",
  processing: "border-amber-400 text-amber-400",
  pending: "border-[#1b8a0a] text-[#1b8a0a]",
  failed: "border-red-500 text-red-500",
};

function formatBytes(bytes: number | null): string {
  if (!bytes) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function ResumesPage() {
  const queryClient = useQueryClient();

  // UI state
  const [showUploadZone, setShowUploadZone] = useState(false);
  const [showAddForm, setShowAddForm] = useState(false);
  const [selectedResume, setSelectedResume] = useState<MasterResume | null>(null);
  const [isEditing, setIsEditing] = useState(false);
  const [editName, setEditName] = useState("");
  const [editMarkdown, setEditMarkdown] = useState("");

  // Upload state
  const [dragOver, setDragOver] = useState(false);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadName, setUploadName] = useState("");
  const [uploadProgress, setUploadProgress] = useState<"idle" | "uploading" | "done" | "error">("idle");
  const [uploadMessage, setUploadMessage] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Manual create state
  const [resumeName, setResumeName] = useState("");
  const [isDefault, setIsDefault] = useState(false);

  // -----------------------------------------------------------------------
  // Data fetching
  // -----------------------------------------------------------------------

  const { data: resumes = [], isLoading } = useQuery<MasterResume[]>({
    queryKey: ["resumes"],
    queryFn: () => api.get<MasterResume[]>("/resumes"),
  });

  // -----------------------------------------------------------------------
  // Mutations
  // -----------------------------------------------------------------------

  const uploadMutation = useMutation({
    mutationFn: async ({ file, name }: { file: File; name: string }) => {
      const formData = new FormData();
      formData.append("file", file);
      if (name.trim()) formData.append("name", name.trim());
      return api.uploadFile<UploadResponse>("/resumes/upload", formData);
    },
    onMutate: () => {
      setUploadProgress("uploading");
      setUploadMessage("");
    },
    onSuccess: (data) => {
      setUploadProgress("done");
      setUploadMessage(data.message);
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
      // Reset upload zone after 2s
      setTimeout(() => {
        setShowUploadZone(false);
        setUploadFile(null);
        setUploadName("");
        setUploadProgress("idle");
        setUploadMessage("");
      }, 2500);
    },
    onError: (err: Error) => {
      setUploadProgress("error");
      setUploadMessage(err.message);
    },
  });

  const createResumeMutation = useMutation({
    mutationFn: async (payload: { name: string; is_default: boolean }) =>
      api.post<MasterResume>("/resumes", payload),
    onSuccess: (newResume) => {
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
      setShowAddForm(false);
      setResumeName("");
      setIsDefault(false);
      setSelectedResume(newResume);
      setIsEditing(true);
      setEditName(newResume.name);
      setEditMarkdown(newResume.content_markdown || "");
    },
  });

  const updateResumeMutation = useMutation({
    mutationFn: async ({ id, payload }: { id: string; payload: any }) =>
      api.put<MasterResume>(`/resumes/${id}`, payload),
    onSuccess: (updated) => {
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
      setSelectedResume(updated);
      setIsEditing(false);
    },
  });

  const deleteResumeMutation = useMutation({
    mutationFn: async (id: string) => api.delete(`/resumes/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
      setSelectedResume(null);
      setIsEditing(false);
    },
  });

  // -----------------------------------------------------------------------
  // Drag & Drop handlers
  // -----------------------------------------------------------------------

  const handleDrop = useCallback((e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragOver(false);
    const dropped = e.dataTransfer.files[0];
    if (!dropped) return;
    const ext = dropped.name.split(".").pop()?.toLowerCase();
    if (!["pdf", "docx"].includes(ext || "")) {
      setUploadMessage("Only PDF and DOCX files are supported.");
      setUploadProgress("error");
      return;
    }
    setUploadFile(dropped);
    setUploadName(dropped.name.replace(/\.[^.]+$/, ""));
    setUploadProgress("idle");
    setUploadMessage("");
  }, []);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setUploadFile(f);
    setUploadName(f.name.replace(/\.[^.]+$/, ""));
    setUploadProgress("idle");
    setUploadMessage("");
    e.target.value = "";
  };

  const handleUploadSubmit = () => {
    if (!uploadFile) return;
    uploadMutation.mutate({ file: uploadFile, name: uploadName });
  };

  // -----------------------------------------------------------------------
  // Other handlers
  // -----------------------------------------------------------------------

  const handleCreateSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!resumeName.trim()) return;
    createResumeMutation.mutate({ name: resumeName, is_default: isDefault });
  };

  const handleSaveEdit = () => {
    if (!selectedResume) return;
    updateResumeMutation.mutate({
      id: selectedResume.id,
      payload: { name: editName, content_markdown: editMarkdown },
    });
  };

  const handleToggleDefault = (resume: MasterResume) => {
    updateResumeMutation.mutate({
      id: resume.id,
      payload: { is_default: !resume.is_default },
    });
  };

  // -----------------------------------------------------------------------
  // Render
  // -----------------------------------------------------------------------

  return (
    <div className="flex flex-col gap-6 font-mono text-xs text-[#39FF14]">
      {/* Title Bar */}
      <div className="flex items-center justify-between border-b border-[#1b8a0a] pb-4">
        <h1 className="text-2xl font-extrabold tracking-widest text-[#39FF14] uppercase">
          [RESUME_DOCUMENTS_DB]
        </h1>
        <div className="flex gap-2">
          <Button
            onClick={() => {
              setShowUploadZone(!showUploadZone);
              setShowAddForm(false);
              setSelectedResume(null);
              setIsEditing(false);
              setUploadProgress("idle");
              setUploadMessage("");
              setUploadFile(null);
            }}
            className="border border-[#39FF14] text-[#39FF14] hover:bg-[#051a02] bg-black font-mono text-xs px-3 py-1 cursor-pointer"
          >
            {showUploadZone ? "CLOSE_UPLOAD (-C)" : "UPLOAD_PDF/DOCX (+U)"}
          </Button>
          <Button
            onClick={() => {
              setShowAddForm(!showAddForm);
              setShowUploadZone(false);
              setSelectedResume(null);
              setIsEditing(false);
            }}
            className="border border-[#1b8a0a] text-[#1b8a0a] hover:bg-[#051a02] hover:border-[#39FF14] hover:text-[#39FF14] bg-black font-mono text-xs px-3 py-1 cursor-pointer"
          >
            {showAddForm ? "CLOSE_FORM (-F)" : "MANUAL_ENTRY (+M)"}
          </Button>
        </div>
      </div>

      {/* Upload Zone */}
      {showUploadZone && (
        <div className="border border-[#39FF14] p-4 bg-black shadow-[0_0_12px_rgba(57,255,20,0.2)] flex flex-col gap-3">
          <div className="text-xs text-[#39FF14] font-bold border-b border-[#1b8a0a] pb-1 uppercase">
            // RESUME_FILE_UPLOAD_MODULE
          </div>

          {/* Drag and Drop Zone */}
          <div
            onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
            onDragLeave={() => setDragOver(false)}
            onDrop={handleDrop}
            onClick={() => !uploadFile && fileInputRef.current?.click()}
            className={`
              border-2 border-dashed p-8 text-center cursor-pointer transition-all
              flex flex-col items-center justify-center gap-2 min-h-[120px]
              ${dragOver
                ? "border-[#39FF14] bg-[#051a02] shadow-[0_0_16px_rgba(57,255,20,0.4)]"
                : uploadFile
                ? "border-[#39FF14] bg-[#020d01]"
                : "border-[#1b8a0a] hover:border-[#39FF14] hover:bg-[#051a02]"
              }
            `}
          >
            {uploadFile ? (
              <div className="flex flex-col items-center gap-1">
                <div className="text-[#39FF14] font-bold text-sm">
                  {uploadFile.name.toUpperCase().endsWith("PDF") ? "[ PDF ]" : "[ DOCX ]"}
                </div>
                <div className="text-white text-xs">{uploadFile.name}</div>
                <div className="text-[#1b8a0a] text-[10px]">{formatBytes(uploadFile.size)}</div>
                <button
                  onClick={(e) => { e.stopPropagation(); setUploadFile(null); setUploadProgress("idle"); setUploadMessage(""); }}
                  className="text-red-500 text-[10px] hover:text-red-300 mt-1"
                >
                  [REMOVE]
                </button>
              </div>
            ) : (
              <>
                <div className="text-[#39FF14] text-lg font-bold">▲</div>
                <div className="text-[#39FF14] text-xs font-bold uppercase">
                  DRAG &amp; DROP FILE HERE
                </div>
                <div className="text-[#1b8a0a] text-[10px]">or click to browse</div>
                <div className="text-[#0d4405] text-[10px] mt-1">
                  SUPPORTED: PDF · DOCX &nbsp;|&nbsp; MAX SIZE: 10 MB
                </div>
              </>
            )}
          </div>

          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx"
            className="hidden"
            onChange={handleFileSelect}
          />

          {uploadFile && (
            <div className="flex flex-col gap-2">
              <div className="flex flex-col gap-1">
                <label className="text-[10px] text-[#1b8a0a]">RESUME_NAME (optional)</label>
                <input
                  type="text"
                  value={uploadName}
                  onChange={(e) => setUploadName(e.target.value)}
                  placeholder="e.g. John Doe - Software Engineer"
                  className="bg-black border border-[#1b8a0a] text-[#39FF14] p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                />
              </div>

              <Button
                onClick={handleUploadSubmit}
                disabled={uploadProgress === "uploading"}
                className="border border-[#39FF14] bg-[#39FF14] text-black hover:bg-black hover:text-[#39FF14] font-mono text-xs py-1 cursor-pointer transition"
              >
                {uploadProgress === "uploading"
                  ? "PARSING_RESUME..."
                  : "EXECUTE_UPLOAD_PIPELINE"}
              </Button>
            </div>
          )}

          {/* Status messages */}
          {uploadProgress === "uploading" && (
            <div className="text-[#39FF14] text-[10px] animate-pulse border border-[#1b8a0a] p-2">
              EXTRACTING TEXT → PARSING STRUCTURE → WRITING DB RECORDS...
            </div>
          )}
          {uploadProgress === "done" && (
            <div className="text-[#39FF14] text-[10px] border border-[#39FF14] p-2">
              ✓ UPLOAD COMPLETE — {uploadMessage}
            </div>
          )}
          {uploadProgress === "error" && (
            <div className="text-red-500 text-[10px] border border-red-500 p-2">
              ✗ ERROR — {uploadMessage}
            </div>
          )}
        </div>
      )}

      {/* Manual Create Form */}
      {showAddForm && (
        <form
          onSubmit={handleCreateSubmit}
          className="border border-[#39FF14] p-4 bg-black flex flex-col gap-3 shadow-[0_0_8px_rgba(57,255,20,0.3)]"
        >
          <div className="text-xs text-[#39FF14] font-bold border-b border-[#1b8a0a] pb-1 uppercase">
            // INITIALIZE MANUAL RESUME RECORD
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-[10px] text-[#1b8a0a]">PROFILE_NAME*</label>
            <input
              type="text"
              value={resumeName}
              onChange={(e) => setResumeName(e.target.value)}
              placeholder="e.g. Master Resume - Software Engineer"
              className="bg-black border border-[#1b8a0a] text-[#39FF14] p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
              required
            />
          </div>
          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="isDefaultCheckbox"
              checked={isDefault}
              onChange={(e) => setIsDefault(e.target.checked)}
              className="accent-[#39FF14]"
            />
            <label htmlFor="isDefaultCheckbox" className="text-[10px] text-[#39FF14] cursor-pointer">
              SET_AS_DEFAULT_PROFILE
            </label>
          </div>
          <Button
            type="submit"
            disabled={createResumeMutation.isPending}
            className="border border-[#39FF14] text-black bg-[#39FF14] hover:bg-black hover:text-[#39FF14] font-mono text-xs py-1 cursor-pointer"
          >
            {createResumeMutation.isPending ? "COMPILING..." : "WRITE_RESUME_RECORD"}
          </Button>
        </form>
      )}

      {/* Main Split Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left/Middle: Resume List */}
        <div className="lg:col-span-2 flex flex-col gap-6">
          {isLoading ? (
            <div className="p-8 text-center text-xs text-[#39FF14] animate-pulse">
              FETCHING RESUME METADATA SECTOR...
            </div>
          ) : resumes.length === 0 ? (
            <div className="p-8 text-center bg-black border border-[#1b8a0a]">
              <h2 className="text-xl font-bold text-[#39FF14] uppercase tracking-wider">
                DATABASE: NO_ENTRIES
              </h2>
              <p className="mt-2 text-xs text-[#1b8a0a]">
                Upload a PDF or DOCX resume to begin. Drag &amp; drop or click UPLOAD_PDF/DOCX.
              </p>
            </div>
          ) : (
            <div className="border border-[#1b8a0a] bg-black overflow-x-auto">
              <table className="w-full text-left text-xs font-mono border-collapse">
                <thead>
                  <tr className="bg-[#051a02] border-b-2 border-[#39FF14]">
                    <th className="p-2 border-b border-[#39FF14]">NAME</th>
                    <th className="p-2 border-b border-[#39FF14]">TYPE</th>
                    <th className="p-2 border-b border-[#39FF14]">STATUS</th>
                    <th className="p-2 border-b border-[#39FF14] text-center">DEFAULT</th>
                    <th className="p-2 border-b border-[#39FF14] text-right">UPLOADED</th>
                  </tr>
                </thead>
                <tbody>
                  {resumes.map((resume) => {
                    const primaryFile = resume.files?.find((f) => f.is_primary) ?? resume.files?.[0];
                    return (
                      <tr
                        key={resume.id}
                        onClick={() => {
                          setSelectedResume(resume);
                          setEditName(resume.name);
                          setEditMarkdown(resume.content_markdown || "");
                          setIsEditing(false);
                        }}
                        className={`border-b border-[#0d4405] hover:bg-[#051a02] cursor-pointer transition ${
                          selectedResume?.id === resume.id ? "bg-[#0c3106]" : ""
                        }`}
                      >
                        <td className="p-2 font-bold text-white">
                          <Link
                            href={`/resumes/${resume.id}`}
                            onClick={(e) => e.stopPropagation()}
                            className="hover:text-[#39FF14] transition underline-offset-2 hover:underline"
                          >
                            {resume.name}
                          </Link>
                        </td>
                        <td className="p-2 text-[#1b8a0a]">
                          {primaryFile
                            ? primaryFile.file_type.toUpperCase()
                            : <span className="text-[#0d4405]">—</span>}
                        </td>
                        <td className="p-2">
                          <span
                            className={`px-1 py-[2px] border text-[10px] ${
                              STATUS_STYLES[resume.parsing_status] ?? "border-[#1b8a0a] text-[#1b8a0a]"
                            }`}
                          >
                            {resume.parsing_status.toUpperCase()}
                          </span>
                        </td>
                        <td className="p-2 text-center">
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              handleToggleDefault(resume);
                            }}
                            className={`px-2 py-[2px] border font-bold cursor-pointer transition ${
                              resume.is_default
                                ? "bg-[#39FF14] text-black border-[#39FF14]"
                                : "border-[#1b8a0a] text-[#1b8a0a] hover:border-[#39FF14] hover:text-[#39FF14]"
                            }`}
                          >
                            {resume.is_default ? "TRUE" : "FALSE"}
                          </button>
                        </td>
                        <td className="p-2 text-right text-[#1b8a0a]">
                          {new Date(resume.created_at).toLocaleDateString()}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Right: Inspection Panel */}
        <div className="flex flex-col gap-4">
          <div className="border border-[#1b8a0a] bg-black p-4 flex flex-col gap-4 shadow-[0_0_8px_rgba(57,255,20,0.1)] min-h-[400px]">
            <div className="text-xs text-[#39FF14] font-bold border-b border-[#1b8a0a] pb-1 uppercase tracking-wider">
              // PROFILE_INSPECTION_PANEL
            </div>

            {selectedResume ? (
              <div className="flex flex-col gap-4 flex-1">
                <div>
                  <div className="text-[10px] text-[#1b8a0a] uppercase">SYSTEM_UUID</div>
                  <div className="text-white text-[10px] select-all break-all">{selectedResume.id}</div>
                </div>

                {/* File metadata */}
                {selectedResume.files?.length > 0 && (
                  <div>
                    <div className="text-[10px] text-[#1b8a0a] uppercase mb-1">FILE_RECORDS</div>
                    {selectedResume.files.map((f) => (
                      <div key={f.id} className="border border-[#0d4405] p-1 text-[10px] mb-1">
                        <span className="text-[#39FF14] font-bold">{f.file_type.toUpperCase()}</span>
                        {" · "}
                        <span className="text-white">{formatBytes(f.file_size)}</span>
                        {f.is_primary && (
                          <span className="ml-2 text-[#39FF14]">[PRIMARY]</span>
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {isEditing ? (
                  <div className="flex flex-col gap-3 flex-1">
                    <div className="flex flex-col gap-1">
                      <label className="text-[10px] text-[#1b8a0a]">EDIT_NAME</label>
                      <input
                        type="text"
                        value={editName}
                        onChange={(e) => setEditName(e.target.value)}
                        className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                      />
                    </div>
                    <div className="flex flex-col gap-1 flex-1">
                      <label className="text-[10px] text-[#1b8a0a]">CONTENT_MARKDOWN</label>
                      <textarea
                        value={editMarkdown}
                        onChange={(e) => setEditMarkdown(e.target.value)}
                        placeholder="# Name&#10;&#10;## Experience&#10;..."
                        className="bg-black border border-[#1b8a0a] text-white p-2 font-mono text-xs focus:border-[#39FF14] outline-none flex-1 min-h-[160px] resize-none"
                      />
                    </div>
                    <div className="flex gap-2">
                      <Button
                        onClick={handleSaveEdit}
                        disabled={updateResumeMutation.isPending}
                        className="flex-1 border border-[#39FF14] bg-[#39FF14] text-black hover:bg-black hover:text-[#39FF14] font-mono text-xs py-1 cursor-pointer"
                      >
                        {updateResumeMutation.isPending ? "SAVING..." : "COMMIT_CHANGES"}
                      </Button>
                      <Button
                        onClick={() => setIsEditing(false)}
                        className="border border-red-500 text-red-500 hover:bg-red-950/20 font-mono text-xs py-1 px-3 bg-black cursor-pointer"
                      >
                        CANCEL
                      </Button>
                    </div>
                  </div>
                ) : (
                  <div className="flex flex-col gap-4 flex-1">
                    <div>
                      <div className="text-[10px] text-[#1b8a0a] uppercase">PROFILE_LABEL</div>
                      <div className="text-white font-bold">{selectedResume.name}</div>
                    </div>
                    <div>
                      <div className="text-[10px] text-[#1b8a0a] uppercase">PARSE_STATUS</div>
                      <span
                        className={`text-xs px-1 border ${
                          STATUS_STYLES[selectedResume.parsing_status] ?? "border-[#1b8a0a] text-[#1b8a0a]"
                        }`}
                      >
                        {selectedResume.parsing_status.toUpperCase()}
                      </span>
                    </div>

                    <div className="flex gap-2 pt-2 border-t border-[#0d4405]">
                      <Link href={`/resumes/${selectedResume.id}`} className="flex-1">
                        <Button className="w-full border border-[#39FF14] text-[#39FF14] hover:bg-[#051a02] bg-black font-mono text-xs py-1 cursor-pointer">
                          VIEW_PARSED_DATA
                        </Button>
                      </Link>
                      <Button
                        onClick={() => {
                          setEditName(selectedResume.name);
                          setEditMarkdown(selectedResume.content_markdown || "");
                          setIsEditing(true);
                        }}
                        className="border border-[#1b8a0a] text-[#1b8a0a] hover:border-[#39FF14] hover:text-[#39FF14] bg-black font-mono text-xs py-1 px-2 cursor-pointer"
                      >
                        EDIT
                      </Button>
                      <Button
                        onClick={() => {
                          if (confirm("Confirm destruction of resume profile?")) {
                            deleteResumeMutation.mutate(selectedResume.id);
                          }
                        }}
                        disabled={deleteResumeMutation.isPending}
                        className="border border-red-500 text-red-500 hover:bg-red-950/20 bg-black font-mono text-xs py-1 px-2 cursor-pointer"
                      >
                        {deleteResumeMutation.isPending ? "..." : "PURGE"}
                      </Button>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="flex-1 flex flex-col items-center justify-center text-center p-4">
                <span className="text-[#1b8a0a] text-xs uppercase animate-pulse">
                  // STANDBY_INPUT_REQUIRED
                </span>
                <span className="text-[10px] text-neutral-500 mt-2">
                  Select a resume record to inspect. Click a name to view full parsed data.
                </span>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
