import type { LinkedInJobData, JobBoardAdapter } from "../../adapters/base.js";

export class LinkedInAdapter implements JobBoardAdapter {
  readonly board = "linkedin";
  readonly hostPatterns = ["*.linkedin.com"];

  detect(): boolean {
    return /^https:\/\/www\.linkedin\.com\/jobs\/view\/\d+/.test(window.location.href);
  }

  extract(): LinkedInJobData | null {
    if (!this.detect()) return null;

    const jobId = this.extractJobId();
    const title = this.extractTitle();
    const company = this.extractCompany();
    const location = this.extractLocation();
    const description = this.extractDescription();
    const employmentType = this.extractEmploymentType();
    const experienceLevel = this.extractExperienceLevel();
    const postedDate = this.extractPostedDate();

    if (!jobId || !title || !company) return null;

    return {
      jobId,
      title,
      company,
      location,
      description,
      applyUrl: window.location.href,
      employmentType,
      experienceLevel,
      postedDate,
    };
  }

  observe(callback: (job: LinkedInJobData | null) => void): () => void {
    const observer = new MutationObserver(() => {
      const job = this.extract();
      if (job) callback(job);
    });

    observer.observe(document.body, {
      childList: true,
      subtree: true,
      attributes: false,
    });

    let lastUrl = window.location.href;
    const handleUrlChange = () => {
      const currentUrl = window.location.href;
      if (currentUrl !== lastUrl) {
        lastUrl = currentUrl;
        setTimeout(() => {
          const job = this.extract();
          callback(job);
        }, 1500);
      }
    };

    window.addEventListener("popstate", handleUrlChange);
    window.addEventListener("pushstate", handleUrlChange);
    window.addEventListener("replacestate", handleUrlChange);

    const pushStatePatch = () => {
      const originalPush = history.pushState.bind(history);
      const originalReplace = history.replaceState.bind(history);
      history.pushState = (...args) => {
        originalPush(...args);
        window.dispatchEvent(new Event("pushstate"));
      };
      history.replaceState = (...args) => {
        originalReplace(...args);
        window.dispatchEvent(new Event("replacestate"));
      };
    };
    pushStatePatch();

    return () => {
      observer.disconnect();
      window.removeEventListener("popstate", handleUrlChange);
      window.removeEventListener("pushstate", handleUrlChange);
      window.removeEventListener("replacestate", handleUrlChange);
    };
  }

  private extractJobId(): string | null {
    const match = window.location.pathname.match(/\/jobs\/view\/(\d+)/);
    return match ? match[1] : null;
  }

  private extractTitle(): string {
    const selectors = [
      ".job-details-jobs-unified-top-card__job-title h1",
      ".jobs-unified-top-card__job-title h1",
      ".jobs-details__main-content h1",
      'h1[class*="job-title"]',
      ".job-view-layout h1",
      '[data-jobTitle] h1',
      "h1",
    ];
    for (const sel of selectors) {
      const el = document.querySelector(sel);
      if (el && el.textContent) {
        return el.textContent.trim();
      }
    }
    return "";
  }

  private extractCompany(): string {
    const selectors = [
      ".job-details-jobs-unified-top-card__company-name a",
      ".jobs-unified-top-card__company-name a",
      ".jobs-unified-top-card__company-name",
      'a[class*="company"]',
      ".job-view-layout a[data-tracking-control-name]",
      '[data-company-name]',
      ".artdeco-entity-lockup__subtitle a",
    ];
    for (const sel of selectors) {
      const el = document.querySelector(sel);
      if (el && el.textContent) {
        return el.textContent.trim();
      }
    }
    const meta = document.querySelector('meta[property="og:title"]');
    if (meta) {
      const content = meta.getAttribute("content") || "";
      const parts = content.split(" - ");
      return parts.length > 1 ? parts[1].replace(" LinkedIn", "").trim() : "";
    }
    return "";
  }

  private extractLocation(): string | null {
    const selectors = [
      ".job-details-jobs-unified-top-card__bullet",
      ".jobs-unified-top-card__bullet",
      ".job-view-layout span[class*='bullet']",
      ".jobs-unified-top-card__job-insight",
      ".job-details-jobs-unified-top-card__job-insight",
    ];
    for (const sel of selectors) {
      const els = document.querySelectorAll(sel);
      for (const el of els) {
        const text = el.textContent?.trim();
        if (text && !text.includes("ago") && !text.includes("·") && text.length < 100) {
          return text;
        }
      }
    }
    return null;
  }

  private extractDescription(): string {
    const selectors = [
      ".job-details-jobs-unified-top-card__job-description",
      ".jobs-unified-top-card__job-description",
      ".jobs-description-content__text",
      ".jobs-box__html-content",
      ".display-flex article",
      ".job-view-layout .jobs-description",
      "#job-details",
      '[data-test-id="job-details"]',
      ".jobs-description__container",
    ];
    for (const sel of selectors) {
      const el = document.querySelector(sel);
      if (el) {
        const clone = el.cloneNode(true) as HTMLElement;
        clone.querySelectorAll("button, script, style, nav").forEach((n) => n.remove());
        return clone.textContent?.replace(/\s+/g, " ").trim() || "";
      }
    }
    return "";
  }

  private extractEmploymentType(): string | null {
    const text = document.body.innerText;
    const types = ["Full-time", "Part-time", "Contract", "Temporary", "Internship", "Volunteer", "Freelance"];
    for (const t of types) {
      if (text.includes(t)) return t;
    }
    return null;
  }

  private extractExperienceLevel(): string | null {
    const text = document.body.innerText;
    const levels = ["Entry level", "Associate", "Mid-Senior level", "Director", "Executive", "Internship"];
    for (const l of levels) {
      if (text.includes(l)) return l;
    }
    return null;
  }

  private extractPostedDate(): string | null {
    const selectors = [
      ".job-details-jobs-unified-top-card__posted-date",
      ".jobs-unified-top-card__posted-date",
      '[data-test-id="job-posted-date"]',
      ".jobs-unified-top-card__job-insight .t-black--light",
    ];
    for (const sel of selectors) {
      const el = document.querySelector(sel);
      if (el && el.textContent) {
        return el.textContent.trim();
      }
    }
    const text = document.body.innerText;
    const match = text.match(/(\d+ (?:minute|hour|day|week|month)s? ago)/);
    return match ? match[1] : null;
  }
}
