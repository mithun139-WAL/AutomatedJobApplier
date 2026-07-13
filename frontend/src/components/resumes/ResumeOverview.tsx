import React from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Briefcase, GraduationCap, Code2, Link as LinkIcon, MapPin, Mail, Phone } from "lucide-react";

export interface ResumeSkill {
  id: string;
  skill_name: string;
  proficiency?: string;
  is_highlighted: boolean;
}

export interface ResumeExperience {
  id: string;
  company_name: string;
  role_title: string;
  start_date: string;
  end_date?: string;
  is_current: boolean;
  company_location?: string;
  description?: string;
  achievements?: string[];
  technologies?: string[];
}

export interface ResumeEducation {
  id: string;
  institution_name: string;
  degree?: string;
  field_of_study?: string;
  start_date?: string;
  end_date?: string;
  gpa?: number;
  achievements?: string[];
}

export interface ResumeProject {
  id: string;
  project_name: string;
  description: string;
  project_url?: string;
  technologies?: string[];
}

export interface ResumeDetail {
  id: string;
  name: string;
  contact_name?: string;
  contact_email?: string;
  contact_phone?: string;
  contact_linkedin?: string;
  contact_github?: string;
  skills: ResumeSkill[];
  experience: ResumeExperience[];
  education: ResumeEducation[];
  projects: ResumeProject[];
}

export function ResumeOverview({ data }: { data: ResumeDetail }) {
  if (!data) return null;

  return (
    <div className="space-y-6 pt-4">
      {/* Header Info */}
      <div className="pb-4 border-b border-border">
        <h2 className="text-2xl font-bold text-foreground">{data.contact_name || data.name}</h2>
        <div className="flex flex-wrap items-center gap-4 mt-2 text-sm text-secondary">
          {data.contact_email && (
            <div className="flex items-center gap-1">
              <Mail className="h-4 w-4" />
              <span>{data.contact_email}</span>
            </div>
          )}
          {data.contact_phone && (
            <div className="flex items-center gap-1">
              <Phone className="h-4 w-4" />
              <span>{data.contact_phone}</span>
            </div>
          )}
          {data.contact_linkedin && (
            <div className="flex items-center gap-1">
              <LinkIcon className="h-4 w-4" />
              <a href={data.contact_linkedin} target="_blank" rel="noreferrer" className="hover:underline">
                LinkedIn
              </a>
            </div>
          )}
          {data.contact_github && (
            <div className="flex items-center gap-1">
              <Code2 className="h-4 w-4" />
              <a href={data.contact_github} target="_blank" rel="noreferrer" className="hover:underline">
                GitHub
              </a>
            </div>
          )}
        </div>
      </div>

      {/* Experience */}
      {data.experience && data.experience.length > 0 && (
        <section>
          <div className="flex items-center gap-2 mb-4">
            <Briefcase className="h-5 w-5 text-primary" />
            <h3 className="text-lg font-semibold text-foreground">Experience</h3>
          </div>
          <div className="space-y-4">
            {data.experience.map((exp) => (
              <Card key={exp.id}>
                <CardContent className="pt-4">
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <h4 className="font-semibold text-foreground">{exp.role_title}</h4>
                      <p className="text-sm text-secondary">
                        {exp.company_name} {exp.company_location ? `• ${exp.company_location}` : ""}
                      </p>
                    </div>
                    <div className="text-xs font-medium text-muted-foreground whitespace-nowrap bg-muted px-2 py-1 rounded">
                      {exp.start_date} - {exp.is_current ? "Present" : (exp.end_date || "")}
                    </div>
                  </div>
                  {exp.description && <p className="text-sm text-secondary mt-2 leading-relaxed">{exp.description}</p>}
                  {exp.achievements && exp.achievements.length > 0 && (
                    <ul className="list-disc list-outside ml-4 mt-2 text-sm text-secondary space-y-1">
                      {exp.achievements.map((ach, i) => (
                        <li key={i}>{ach}</li>
                      ))}
                    </ul>
                  )}
                  {exp.technologies && exp.technologies.length > 0 && (
                    <div className="flex flex-wrap gap-2 mt-3">
                      {exp.technologies.map((tech) => (
                        <Badge key={tech} variant="secondary" className="text-xs">
                          {tech}
                        </Badge>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </section>
      )}

      {/* Projects */}
      {data.projects && data.projects.length > 0 && (
        <section>
          <div className="flex items-center gap-2 mb-4">
            <Code2 className="h-5 w-5 text-primary" />
            <h3 className="text-lg font-semibold text-foreground">Projects</h3>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {data.projects.map((proj) => (
              <Card key={proj.id} className="h-full">
                <CardContent className="pt-4 flex flex-col h-full">
                  <div className="flex justify-between items-start mb-2">
                    <h4 className="font-semibold text-foreground">{proj.project_name}</h4>
                    {proj.project_url && (
                      <a href={proj.project_url} target="_blank" rel="noreferrer" className="text-primary hover:text-primary/80 transition-colors">
                        <LinkIcon className="h-4 w-4" />
                      </a>
                    )}
                  </div>
                  <p className="text-sm text-secondary flex-1 mt-1 leading-relaxed">{proj.description}</p>
                  {proj.technologies && proj.technologies.length > 0 && (
                    <div className="flex flex-wrap gap-2 mt-4 pt-4 border-t border-border/50">
                      {proj.technologies.map((tech) => (
                        <Badge key={tech} variant="outline" className="text-xs font-normal">
                          {tech}
                        </Badge>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </section>
      )}

      {/* Education */}
      {data.education && data.education.length > 0 && (
        <section>
          <div className="flex items-center gap-2 mb-4">
            <GraduationCap className="h-5 w-5 text-primary" />
            <h3 className="text-lg font-semibold text-foreground">Education</h3>
          </div>
          <div className="space-y-4">
            {data.education.map((edu) => (
              <Card key={edu.id}>
                <CardContent className="pt-4">
                  <div className="flex justify-between items-start">
                    <div>
                      <h4 className="font-semibold text-foreground">{edu.institution_name}</h4>
                      <p className="text-sm text-secondary">
                        {edu.degree} {edu.field_of_study ? `in ${edu.field_of_study}` : ""}
                      </p>
                      {edu.gpa && <p className="text-sm text-muted-foreground mt-1">GPA: {edu.gpa}</p>}
                    </div>
                    {(edu.start_date || edu.end_date) && (
                      <div className="text-xs font-medium text-muted-foreground bg-muted px-2 py-1 rounded">
                        {edu.start_date || ""} - {edu.end_date || "Present"}
                      </div>
                    )}
                  </div>
                  {edu.achievements && edu.achievements.length > 0 && (
                    <ul className="list-disc list-outside ml-4 mt-2 text-sm text-secondary space-y-1">
                      {edu.achievements.map((ach, i) => (
                        <li key={i}>{ach}</li>
                      ))}
                    </ul>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </section>
      )}

      {/* Skills */}
      {data.skills && data.skills.length > 0 && (
        <section>
          <div className="flex items-center gap-2 mb-4">
            <Code2 className="h-5 w-5 text-primary" />
            <h3 className="text-lg font-semibold text-foreground">Skills</h3>
          </div>
          <div className="flex flex-wrap gap-2">
            {data.skills.map((skill) => (
              <Badge 
                key={skill.id} 
                variant={skill.is_highlighted ? "default" : "secondary"}
                className={skill.is_highlighted ? "bg-primary text-primary-foreground font-medium" : "font-normal"}
              >
                {skill.skill_name}
                {skill.proficiency && <span className="ml-1 opacity-70">({skill.proficiency})</span>}
              </Badge>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
