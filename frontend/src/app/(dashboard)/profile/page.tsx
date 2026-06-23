"use client";

import React, { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/useAuth";
import api from "@/lib/api";

interface UserProfile {
  headline: string | null;
  bio: string | null;
  location: string | null;
  target_role: string | null;
  target_industries: string[] | null;
  target_locations: string[] | null;
  years_of_experience: number | null;
  current_company: string | null;
  current_role: string | null;
  linkedin_url: string | null;
  github_url: string | null;
  portfolio_url: string | null;
  skills: string[] | null;
}

interface UserPreferences {
  job_alert_frequency: string;
  min_ats_score: number;
  auto_apply_enabled: boolean;
  max_daily_applications: number;
  preferred_job_types: string[] | null;
  salary_min: number | null;
  salary_max: number | null;
}

export default function ProfilePage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [isEditing, setIsEditing] = useState(false);

  // Profile Form States
  const [fullName, setFullName] = useState("");
  const [headline, setHeadline] = useState("");
  const [bio, setBio] = useState("");
  const [location, setLocation] = useState("");
  const [targetRole, setTargetRole] = useState("");
  const [yearsOfExp, setYearsOfExp] = useState(0);
  const [currentCompany, setCurrentCompany] = useState("");
  const [currentRole, setCurrentRole] = useState("");
  const [linkedinUrl, setLinkedinUrl] = useState("");
  const [githubUrl, setGithubUrl] = useState("");
  const [portfolioUrl, setPortfolioUrl] = useState("");
  const [skillsCsv, setSkillsCsv] = useState("");

  // Preferences Form States
  const [minAtsScore, setMinAtsScore] = useState(70);
  const [autoApply, setAutoApply] = useState(false);
  const [maxDailyApps, setMaxDailyApps] = useState(5);
  const [salaryMin, setSalaryMin] = useState(0);
  const [salaryMax, setSalaryMax] = useState(0);

  // Queries
  const { data: profile = null, isLoading: loadingProfile } = useQuery<UserProfile | null>({
    queryKey: ["profile", user?.id],
    queryFn: async () => {
      if (!user?.id) return null;
      try {
        return await api.get<UserProfile>(`/auth/users/${user.id}/profile`);
      } catch (err: any) {
        if (err.message?.includes("not found") || err.message?.includes("404")) {
          return null; // Handle 404 cleanly by returning null
        }
        throw err;
      }
    },
    enabled: !!user?.id,
  });

  const { data: preferences = null, isLoading: loadingPreferences } = useQuery<UserPreferences | null>({
    queryKey: ["preferences", user?.id],
    queryFn: async () => {
      if (!user?.id) return null;
      try {
        return await api.get<UserPreferences>(`/auth/users/${user.id}/preferences`);
      } catch (err: any) {
        if (err.message?.includes("not found") || err.message?.includes("404")) {
          return null;
        }
        throw err;
      }
    },
    enabled: !!user?.id,
  });

  // Populate States on data load
  useEffect(() => {
    if (user) {
      setFullName(user.full_name || "");
    }
  }, [user]);

  useEffect(() => {
    if (profile) {
      setHeadline(profile.headline || "");
      setBio(profile.bio || "");
      setLocation(profile.location || "");
      setTargetRole(profile.target_role || "");
      setYearsOfExp(profile.years_of_experience || 0);
      setCurrentCompany(profile.current_company || "");
      setCurrentRole(profile.current_role || "");
      setLinkedinUrl(profile.linkedin_url || "");
      setGithubUrl(profile.github_url || "");
      setPortfolioUrl(profile.portfolio_url || "");
      setSkillsCsv(profile.skills?.join(", ") || "");
    }
  }, [profile]);

  useEffect(() => {
    if (preferences) {
      setMinAtsScore(preferences.min_ats_score);
      setAutoApply(preferences.auto_apply_enabled);
      setMaxDailyApps(preferences.max_daily_applications);
      setSalaryMin(preferences.salary_min || 0);
      setSalaryMax(preferences.salary_max || 0);
    }
  }, [preferences]);

  // Mutations
  const updateProfileMutation = useMutation({
    mutationFn: async (payload: { profileUpdates: any; userUpdates: any; prefUpdates: any }) => {
      if (!user?.id) return;

      // 1. Update general user (full_name)
      await api.put(`/auth/users/${user.id}`, payload.userUpdates);

      // 2. Update professional profile (headline, bio, etc.)
      await api.put(`/auth/users/${user.id}/profile`, payload.profileUpdates);

      // 3. Update automation preferences
      await api.put(`/auth/users/${user.id}/preferences`, payload.prefUpdates);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["profile", user?.id] });
      queryClient.invalidateQueries({ queryKey: ["preferences", user?.id] });
      queryClient.invalidateQueries({ queryKey: ["auth"] }); // invalidate me query if any
      setIsEditing(false);
    },
  });

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    if (!user?.id) return;

    const parsedSkills = skillsCsv
      .split(",")
      .map((s) => s.trim())
      .filter((s) => s.length > 0);

    const profileUpdates = {
      headline: headline || null,
      bio: bio || null,
      location: location || null,
      target_role: targetRole || null,
      years_of_experience: yearsOfExp || 0,
      current_company: currentCompany || null,
      current_role: currentRole || null,
      linkedin_url: linkedinUrl || null,
      github_url: githubUrl || null,
      portfolio_url: portfolioUrl || null,
      skills: parsedSkills,
    };

    const userUpdates = {
      full_name: fullName || null,
    };

    const prefUpdates = {
      min_ats_score: minAtsScore,
      auto_apply_enabled: autoApply,
      max_daily_applications: maxDailyApps,
      salary_min: salaryMin || null,
      salary_max: salaryMax || null,
    };

    updateProfileMutation.mutate({
      profileUpdates,
      userUpdates,
      prefUpdates,
    });
  };

  const isLoading = loadingProfile || loadingPreferences;

  if (!user) {
    return (
      <div className="p-8 text-center text-xs text-[#39FF14] font-mono animate-pulse">
        STANDBY: ACCESS_DENIED. SYSTEM AUTH REQ.
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6 font-mono text-xs text-[#39FF14]">
      {/* Title Header */}
      <div className="flex items-center justify-between border-b border-[#1b8a0a] pb-4">
        <h1 className="text-2xl font-extrabold tracking-widest text-[#39FF14] uppercase">
          [USER_PROFILE_SYSTEM]
        </h1>
        {!isEditing && (
          <Button
            onClick={() => setIsEditing(true)}
            className="border border-[#1b8a0a] text-[#39FF14] hover:bg-[#051a02] hover:border-[#39FF14] bg-black font-mono text-xs px-3 py-1 cursor-pointer"
          >
            EDIT_PROFILE_DATA (SYS-MOD)
          </Button>
        )}
      </div>

      {isLoading ? (
        <div className="p-8 text-center text-xs text-[#39FF14] font-mono">
          SCANNING USER CONFIG SECTOR...
        </div>
      ) : (
        <form onSubmit={handleSave} className="flex flex-col gap-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Left Panel: Profile settings */}
            <div className="border border-[#1b8a0a] bg-black p-4 flex flex-col gap-4 shadow-[0_0_8px_rgba(57,255,20,0.1)]">
              <div className="text-xs text-[#39FF14] font-bold border-b border-[#1b8a0a] pb-1 uppercase tracking-wider">
                // PROFESSIONAL_DATA_SECTOR
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="flex flex-col gap-1">
                  <label className="text-[10px] text-[#1b8a0a]">FULL_NAME</label>
                  {isEditing ? (
                    <input
                      type="text"
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                    />
                  ) : (
                    <div className="p-2 border border-[#0d4405] text-white font-bold">{fullName || "N/A"}</div>
                  )}
                </div>

                <div className="flex flex-col gap-1">
                  <label className="text-[10px] text-[#1b8a0a]">USER_EMAIL_ADDRESS</label>
                  <div className="p-2 border border-[#0d4405] text-[#1b8a0a] select-all truncate">{user.email}</div>
                </div>

                <div className="flex flex-col gap-1 md:col-span-2">
                  <label className="text-[10px] text-[#1b8a0a]">HEADLINE</label>
                  {isEditing ? (
                    <input
                      type="text"
                      value={headline}
                      onChange={(e) => setHeadline(e.target.value)}
                      placeholder="e.g. Senior Frontend Engineer | React Specialist"
                      className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                    />
                  ) : (
                    <div className="p-2 border border-[#0d4405] text-white">{headline || "N/A"}</div>
                  )}
                </div>

                <div className="flex flex-col gap-1 md:col-span-2">
                  <label className="text-[10px] text-[#1b8a0a]">SHORT_BIO</label>
                  {isEditing ? (
                    <textarea
                      value={bio}
                      onChange={(e) => setBio(e.target.value)}
                      placeholder="Brief overview of professional background..."
                      className="bg-black border border-[#1b8a0a] text-white p-2 font-mono text-xs focus:border-[#39FF14] outline-none h-20 resize-none"
                    />
                  ) : (
                    <div className="p-2 border border-[#0d4405] text-white whitespace-pre-wrap">{bio || "N/A"}</div>
                  )}
                </div>

                <div className="flex flex-col gap-1">
                  <label className="text-[10px] text-[#1b8a0a]">LOCATION_CITY_COUNTRY</label>
                  {isEditing ? (
                    <input
                      type="text"
                      value={location}
                      onChange={(e) => setLocation(e.target.value)}
                      className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                    />
                  ) : (
                    <div className="p-2 border border-[#0d4405] text-white">{location || "N/A"}</div>
                  )}
                </div>

                <div className="flex flex-col gap-1">
                  <label className="text-[10px] text-[#1b8a0a]">YEARS_OF_EXPERIENCE</label>
                  {isEditing ? (
                    <input
                      type="number"
                      value={yearsOfExp}
                      onChange={(e) => setYearsOfExp(Number(e.target.value))}
                      className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                    />
                  ) : (
                    <div className="p-2 border border-[#0d4405] text-white font-bold">{yearsOfExp}</div>
                  )}
                </div>

                <div className="flex flex-col gap-1">
                  <label className="text-[10px] text-[#1b8a0a]">CURRENT_COMPANY</label>
                  {isEditing ? (
                    <input
                      type="text"
                      value={currentCompany}
                      onChange={(e) => setCurrentCompany(e.target.value)}
                      className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                    />
                  ) : (
                    <div className="p-2 border border-[#0d4405] text-white">{currentCompany || "N/A"}</div>
                  )}
                </div>

                <div className="flex flex-col gap-1">
                  <label className="text-[10px] text-[#1b8a0a]">CURRENT_ROLE</label>
                  {isEditing ? (
                    <input
                      type="text"
                      value={currentRole}
                      onChange={(e) => setCurrentRole(e.target.value)}
                      className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                    />
                  ) : (
                    <div className="p-2 border border-[#0d4405] text-white">{currentRole || "N/A"}</div>
                  )}
                </div>

                <div className="flex flex-col gap-1 md:col-span-2">
                  <label className="text-[10px] text-[#1b8a0a]">SKILLS_COMMA_SEPARATED</label>
                  {isEditing ? (
                    <input
                      type="text"
                      value={skillsCsv}
                      onChange={(e) => setSkillsCsv(e.target.value)}
                      placeholder="e.g. React, Next.js, FastAPI, PostgreSQL"
                      className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                    />
                  ) : (
                    <div className="p-2 border border-[#0d4405] flex flex-wrap gap-1">
                      {skillsCsv ? (
                        skillsCsv.split(",").map((s, idx) => (
                          <span key={idx} className="border border-[#39FF14] px-1 py-[2px] bg-[#051a02] font-mono text-[10px]">
                            {s.trim()}
                          </span>
                        ))
                      ) : (
                        <span className="text-neutral-500 italic">No skills registered.</span>
                      )}
                    </div>
                  )}
                </div>

                <div className="flex flex-col gap-1 md:col-span-2">
                  <label className="text-[10px] text-[#1b8a0a]">TARGET_ROLE</label>
                  {isEditing ? (
                    <input
                      type="text"
                      value={targetRole}
                      onChange={(e) => setTargetRole(e.target.value)}
                      className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                    />
                  ) : (
                    <div className="p-2 border border-[#0d4405] text-white">{targetRole || "N/A"}</div>
                  )}
                </div>
              </div>

              {/* Social URLs */}
              <div className="flex flex-col gap-2 mt-2 pt-2 border-t border-[#0d4405]">
                <div className="flex flex-col gap-1">
                  <label className="text-[10px] text-[#1b8a0a]">LINKEDIN_URL</label>
                  {isEditing ? (
                    <input
                      type="url"
                      value={linkedinUrl}
                      onChange={(e) => setLinkedinUrl(e.target.value)}
                      className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                    />
                  ) : (
                    <div className="p-1 border border-[#0d4405] text-[#39FF14] truncate select-all">{linkedinUrl || "N/A"}</div>
                  )}
                </div>
                <div className="flex flex-col gap-1">
                  <label className="text-[10px] text-[#1b8a0a]">GITHUB_URL</label>
                  {isEditing ? (
                    <input
                      type="url"
                      value={githubUrl}
                      onChange={(e) => setGithubUrl(e.target.value)}
                      className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                    />
                  ) : (
                    <div className="p-1 border border-[#0d4405] text-[#39FF14] truncate select-all">{githubUrl || "N/A"}</div>
                  )}
                </div>
                <div className="flex flex-col gap-1">
                  <label className="text-[10px] text-[#1b8a0a]">PORTFOLIO_URL</label>
                  {isEditing ? (
                    <input
                      type="url"
                      value={portfolioUrl}
                      onChange={(e) => setPortfolioUrl(e.target.value)}
                      className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                    />
                  ) : (
                    <div className="p-1 border border-[#0d4405] text-[#39FF14] truncate select-all">{portfolioUrl || "N/A"}</div>
                  )}
                </div>
              </div>
            </div>

            {/* Right Panel: Auto-Apply / System Preferences */}
            <div className="border border-[#1b8a0a] bg-black p-4 flex flex-col gap-4 shadow-[0_0_8px_rgba(57,255,20,0.1)]">
              <div className="text-xs text-[#39FF14] font-bold border-b border-[#1b8a0a] pb-1 uppercase tracking-wider">
                // AUTOMATION_SETTINGS_SECTOR
              </div>

              <div className="flex flex-col gap-4">
                <div className="flex items-center justify-between border border-[#0d4405] p-3">
                  <div className="flex flex-col gap-1">
                    <label className="text-xs font-bold text-white uppercase">AUTO_APPLY_ENGINE</label>
                    <span className="text-[10px] text-[#1b8a0a]">Enable automatic AI resume tailoring & application filing.</span>
                  </div>
                  {isEditing ? (
                    <input
                      type="checkbox"
                      checked={autoApply}
                      onChange={(e) => setAutoApply(e.target.checked)}
                      className="w-5 h-5 accent-[#39FF14]"
                    />
                  ) : (
                    <span className={`px-2 py-[2px] border font-bold ${autoApply ? "bg-[#39FF14] text-black border-[#39FF14]" : "border-[#1b8a0a] text-[#1b8a0a]"}`}>
                      {autoApply ? "ENABLED" : "STANDBY"}
                    </span>
                  )}
                </div>

                <div className="flex flex-col gap-1">
                  <label className="text-[10px] text-[#1b8a0a]">MINIMUM_ATS_SCORE_THRESHOLD ({minAtsScore}%)</label>
                  {isEditing ? (
                    <div className="flex gap-2 items-center">
                      <input
                        type="range"
                        min="50"
                        max="100"
                        value={minAtsScore}
                        onChange={(e) => setMinAtsScore(Number(e.target.value))}
                        className="flex-1 accent-[#39FF14]"
                      />
                      <span className="w-10 text-right text-white font-bold">{minAtsScore}%</span>
                    </div>
                  ) : (
                    <div className="p-2 border border-[#0d4405] text-white font-bold">{minAtsScore}% MATCH</div>
                  )}
                </div>

                <div className="flex flex-col gap-1">
                  <label className="text-[10px] text-[#1b8a0a]">MAX_DAILY_APPLICATIONS</label>
                  {isEditing ? (
                    <input
                      type="number"
                      min="1"
                      max="100"
                      value={maxDailyApps}
                      onChange={(e) => setMaxDailyApps(Number(e.target.value))}
                      className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                    />
                  ) : (
                    <div className="p-2 border border-[#0d4405] text-white font-bold">{maxDailyApps} FILES/DAY</div>
                  )}
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="flex flex-col gap-1">
                    <label className="text-[10px] text-[#1b8a0a]">SALARY_MIN_EXPECTATION</label>
                    {isEditing ? (
                      <input
                        type="number"
                        value={salaryMin}
                        onChange={(e) => setSalaryMin(Number(e.target.value))}
                        placeholder="e.g. 120000"
                        className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                      />
                    ) : (
                      <div className="p-2 border border-[#0d4405] text-white font-bold">
                        ${salaryMin.toLocaleString()}/YR
                      </div>
                    )}
                  </div>

                  <div className="flex flex-col gap-1">
                    <label className="text-[10px] text-[#1b8a0a]">SALARY_MAX_EXPECTATION</label>
                    {isEditing ? (
                      <input
                        type="number"
                        value={salaryMax}
                        onChange={(e) => setSalaryMax(Number(e.target.value))}
                        placeholder="e.g. 180000"
                        className="bg-black border border-[#1b8a0a] text-white p-1 font-mono text-xs focus:border-[#39FF14] outline-none"
                      />
                    ) : (
                      <div className="p-2 border border-[#0d4405] text-white font-bold">
                        ${salaryMax.toLocaleString()}/YR
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Form Actions (Only displayed in Editing Mode) */}
          {isEditing && (
            <div className="flex gap-4 border border-[#39FF14] p-4 bg-black shadow-[0_0_8px_rgba(57,255,20,0.3)]">
              <Button
                type="submit"
                disabled={updateProfileMutation.isPending}
                className="flex-1 border border-[#39FF14] bg-[#39FF14] text-black hover:bg-black hover:text-[#39FF14] font-mono text-xs py-2 cursor-pointer transition uppercase"
              >
                {updateProfileMutation.isPending ? "WRITING SECTORS..." : "COMMIT_PROFILE_DATA (SYS-WRITE)"}
              </Button>
              <Button
                type="button"
                onClick={() => setIsEditing(false)}
                className="border border-red-500 text-red-500 hover:bg-red-950/20 bg-black font-mono text-xs py-2 px-6 cursor-pointer transition"
              >
                CANCEL_MODIFICATION
              </Button>
            </div>
          )}
        </form>
      )}
    </div>
  );
}
