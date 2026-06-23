export interface LinkedInJobData {
  jobId: string;
  title: string;
  company: string;
  location: string | null;
  description: string;
  applyUrl: string;
  employmentType: string | null;
  experienceLevel: string | null;
  postedDate: string | null;
}

export interface JobBoardAdapter {
  readonly board: string;
  readonly hostPatterns: string[];
  detect(): boolean;
  extract(): LinkedInJobData | null;
  observe(callback: (job: LinkedInJobData | null) => void): () => void;
}
