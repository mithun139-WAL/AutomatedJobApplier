"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { useParams, useRouter } from "next/navigation";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";

interface ResumeFile {
  id: string;
  file_type: string;
  s3_key: string;
  s3_bucket: string;
  file_size: number | null;
  is_primary: boolean;
  created_at: string;
}

interface SkillRecord {
  id: string;
  skill_name: string;
  proficiency: string | null;
  is_highlighted: boolean;
  sort_order: number;
}

interface ExperienceRecord {
  id: string;
  company_name: string;
  role_title: string;
  start_date: string;
  end_date: string | null;
  is_current: boolean;
  description: string | null;
  achievements: string[] | null;
  technologies: string[] | null;
  sort_order: number;
}

interface EducationRecord {
  id: string;
  institution_name: string;
  degree: string | null;
  field_of_study: string | null;
  start_date: string | null;
  end_date: string | null;
  achievements: string[] | null;
  sort_order: number;
}

interface ProjectRecord {
  id: string;
  project_name: string;
  description: string;
  technologies: string[] | null;
  project_url: string | null;
  highlights: string[] | null;
  sort_order: number;
}

interface ResumeDetail {
  id: string;
  user_id: string;
  name: string;
  is_default: boolean;
  parsing_status: string;
  parsed_at: string | null;
  created_at: string;
  updated_at: string;
  files: ResumeFile[];
  base_version_id: string | null;
  skills: SkillRecord[];
  experience: ExperienceRecord[];
  education: EducationRecord[];
  projects: ProjectRecord[];
  contact_name: string | null;
  contact_email: string | null;
  contact_phone: string | null;
  contact_linkedin: string | null;
  contact_github: string | null;
}

const STATUS_STYLES: Record<string, string> = {
  completed: "border-[#39FF14] text-[#39FF14]",
  processing: "border-amber-400 text-amber-400",
  pending: "border-[#1b8a0a] text-[#1b8a0a]",
  failed: "border-red-500 text-red-500",
};

function formatBytes(b: number | null): string {
  if (!b) return "—";
  if (b < 1024) return `${b} B`;
  if (b < 1048576) return `${(b / 1024).toFixed(1)} KB`;
  return `${(b / 1048576).toFixed(2)} MB`;
}

function formatDate(s: string | null): string {
  if (!s) return "—";
  try {
    return new Date(s).toLocaleDateString("en-US", { year: "numeric", month: "short" });
  } catch {
    return s;
  }
}

function SectionHeader({ label }: { label: string }) {
  return (
    <div className="text-xs text-[#39FF14] font-bold border-b border-[#1b8a0a] pb-1 uppercase tracking-widest mb-3">
      // {label}
    </div>
  );
}

function EmptyState({ label }: { label: string }) {
  return (
    <div className="text-[#0d4405] text-[10px] italic py-2">
      No {label} records parsed.
    </div>
  );
}

export default function ResumeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();

  const { data: resume, isLoading, error } = useQuery<ResumeDetail>({
    queryKey: ["resume-detail", id],
    queryFn: () => api.get<ResumeDetail>(`/resumes/${id}`),
    enabled: !!id,
  });

  if (isLoading) {
    return (
      <div className="font-mono text-xs text-[#39FF14] p-8 text-center animate-pulse">
        LOADING RESUME PROFILE...
      </div>
    );
  }

  if (error || !resume) {
    return (
      <div className="font-mono text-xs text-red-500 p-8 text-center border border-red-500">
        ERROR: RESUME NOT FOUND OR ACCESS DENIED.
        <br />
        <button onClick={() => router.back()} className="mt-4 underline text-[#39FF14]">
          ← BACK
        </button>
      </div>
    );
  }

  const primaryFile = resume.files?.find((f) => f.is_primary) ?? resume.files?.[0];

  return (
    <div className="flex flex-col gap-6 font-mono text-xs text-[#39FF14]">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-[#1b8a0a] pb-4">
        <div>
          <button
            onClick={() => router.back()}
            className="text-[#1b8a0a] hover:text-[#39FF14] text-[10px] mb-1 transition"
          >
            ← BACK_TO_RESUME_DB
          </button>
          <h1 className="text-xl font-extrabold tracking-widest text-[#39FF14] uppercase">
            {resume.name}
          </h1>
          <div className="flex items-center gap-3 mt-1">
            <span
              className={`text-[10px] px-1 border ${
                STATUS_STYLES[resume.parsing_status] ?? "border-[#1b8a0a] text-[#1b8a0a]"
              }`}
            >
              {resume.parsing_status.toUpperCase()}
            </span>
            {primaryFile && (
              <span className="text-[10px] text-[#1b8a0a]">
                {primaryFile.file_type.toUpperCase()} · {formatBytes(primaryFile.file_size)}
              </span>
            )}
            <span className="text-[10px] text-[#0d4405]">
              UPLOADED: {new Date(resume.created_at).toLocaleDateString()}
            </span>
          </div>
        </div>
        {resume.is_default && (
          <span className="border border-[#39FF14] text-[#39FF14] px-2 py-1 text-[10px] font-bold">
            ★ DEFAULT
          </span>
        )}
      </div>

      {/* Two-column layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

        {/* Left column — Contact + Skills */}
        <div className="flex flex-col gap-4">

          {/* Personal Information */}
          <div className="border border-[#1b8a0a] bg-black p-4">
            <SectionHeader label="PERSONAL_INFORMATION" />
            <div className="flex flex-col gap-2">
              {[
                { label: "NAME", value: resume.contact_name },
                { label: "EMAIL", value: resume.contact_email },
                { label: "PHONE", value: resume.contact_phone },
                {
                  label: "LINKEDIN",
                  value: resume.contact_linkedin,
                  link: resume.contact_linkedin,
                },
                {
                  label: "GITHUB",
                  value: resume.contact_github,
                  link: resume.contact_github,
                },
              ].map(({ label, value, link }) =>
                value ? (
                  <div key={label}>
                    <div className="text-[9px] text-[#0d4405] uppercase">{label}</div>
                    {link ? (
                      <a
                        href={link}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-[#39FF14] text-[10px] hover:underline break-all"
                      >
                        {value}
                      </a>
                    ) : (
                      <div className="text-white text-[10px] break-all">{value}</div>
                    )}
                  </div>
                ) : null
              )}
              {!resume.contact_name &&
                !resume.contact_email &&
                !resume.contact_phone && (
                  <EmptyState label="contact" />
                )}
            </div>
          </div>

          {/* Skills */}
          <div className="border border-[#1b8a0a] bg-black p-4">
            <SectionHeader label={`SKILLS (${resume.skills.length})`} />
            {resume.skills.length === 0 ? (
              <EmptyState label="skill" />
            ) : (
              <div className="flex flex-wrap gap-1">
                {resume.skills.map((skill) => (
                  <span
                    key={skill.id}
                    className={`px-1.5 py-0.5 border text-[10px] ${
                      skill.is_highlighted
                        ? "border-[#39FF14] text-[#39FF14] bg-[#020d01]"
                        : "border-[#1b8a0a] text-[#1b8a0a]"
                    }`}
                  >
                    {skill.skill_name}
                    {skill.proficiency && (
                      <span className="ml-1 text-[#0d4405]">
                        ({skill.proficiency[0].toUpperCase()})
                      </span>
                    )}
                  </span>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right column — Experience, Education, Projects */}
        <div className="lg:col-span-2 flex flex-col gap-6">

          {/* Experience */}
          <div className="border border-[#1b8a0a] bg-black p-4">
            <SectionHeader label={`WORK_EXPERIENCE (${resume.experience.length})`} />
            {resume.experience.length === 0 ? (
              <EmptyState label="experience" />
            ) : (
              <div className="flex flex-col gap-4">
                {resume.experience.map((exp) => (
                  <div
                    key={exp.id}
                    className="border border-[#0d4405] p-3 hover:border-[#1b8a0a] transition"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="text-white font-bold text-xs">{exp.role_title}</div>
                        <div className="text-[#39FF14] text-[10px]">{exp.company_name}</div>
                      </div>
                      <div className="text-[#1b8a0a] text-[10px] whitespace-nowrap">
                        {formatDate(exp.start_date)} →{" "}
                        {exp.is_current ? "PRESENT" : formatDate(exp.end_date)}
                      </div>
                    </div>

                    {exp.achievements && exp.achievements.length > 0 && (
                      <ul className="mt-2 flex flex-col gap-1">
                        {exp.achievements.slice(0, 6).map((a, i) => (
                          <li key={i} className="text-[10px] text-neutral-300 flex gap-1">
                            <span className="text-[#1b8a0a] shrink-0">▸</span>
                            <span>{a}</span>
                          </li>
                        ))}
                      </ul>
                    )}

                    {exp.technologies && exp.technologies.length > 0 && (
                      <div className="flex flex-wrap gap-1 mt-2">
                        {exp.technologies.map((t, i) => (
                          <span key={i} className="text-[9px] border border-[#0d4405] text-[#1b8a0a] px-1">
                            {t}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Education */}
          <div className="border border-[#1b8a0a] bg-black p-4">
            <SectionHeader label={`EDUCATION (${resume.education.length})`} />
            {resume.education.length === 0 ? (
              <EmptyState label="education" />
            ) : (
              <div className="flex flex-col gap-3">
                {resume.education.map((edu) => (
                  <div key={edu.id} className="border border-[#0d4405] p-3">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="text-white font-bold text-xs">{edu.institution_name}</div>
                        {edu.degree && (
                          <div className="text-[#39FF14] text-[10px]">
                            {edu.degree}
                            {edu.field_of_study && ` — ${edu.field_of_study}`}
                          </div>
                        )}
                      </div>
                      <div className="text-[#1b8a0a] text-[10px] whitespace-nowrap">
                        {edu.start_date && `${formatDate(edu.start_date)} → `}
                        {edu.end_date ? formatDate(edu.end_date) : "—"}
                      </div>
                    </div>
                    {edu.achievements && edu.achievements.length > 0 && (
                      <ul className="mt-2 flex flex-col gap-0.5">
                        {edu.achievements.map((a, i) => (
                          <li key={i} className="text-[10px] text-neutral-400 flex gap-1">
                            <span className="text-[#0d4405]">▸</span>
                            <span>{a}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Projects */}
          {resume.projects.length > 0 && (
            <div className="border border-[#1b8a0a] bg-black p-4">
              <SectionHeader label={`PROJECTS (${resume.projects.length})`} />
              <div className="flex flex-col gap-3">
                {resume.projects.map((proj) => (
                  <div key={proj.id} className="border border-[#0d4405] p-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="text-white font-bold text-xs">{proj.project_name}</div>
                      {proj.project_url && (
                        <a
                          href={proj.project_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-[#1b8a0a] text-[10px] hover:text-[#39FF14] transition"
                        >
                          [LINK ↗]
                        </a>
                      )}
                    </div>
                    {proj.description && (
                      <p className="text-[10px] text-neutral-400 mt-1">{proj.description.slice(0, 200)}</p>
                    )}
                    {proj.highlights && proj.highlights.length > 0 && (
                      <ul className="mt-1">
                        {proj.highlights.slice(0, 4).map((h, i) => (
                          <li key={i} className="text-[10px] text-neutral-300 flex gap-1">
                            <span className="text-[#1b8a0a]">▸</span>
                            <span>{h}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                    {proj.technologies && proj.technologies.length > 0 && (
                      <div className="flex flex-wrap gap-1 mt-2">
                        {proj.technologies.map((t, i) => (
                          <span key={i} className="text-[9px] border border-[#0d4405] text-[#1b8a0a] px-1">
                            {t}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Raw metadata footer */}
      <div className="border border-[#0d4405] bg-black p-3 text-[10px] text-[#0d4405]">
        <span>RESUME_ID: {resume.id}</span>
        {resume.base_version_id && (
          <span className="ml-4">BASE_VERSION_ID: {resume.base_version_id}</span>
        )}
        {resume.parsed_at && (
          <span className="ml-4">
            PARSED_AT: {new Date(resume.parsed_at).toLocaleString()}
          </span>
        )}
      </div>
    </div>
  );
}
