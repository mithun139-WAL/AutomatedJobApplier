const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "/api/v1";

class ApiClient {
  private getHeaders(contentType = "application/json"): HeadersInit {
    const headers: HeadersInit = {};
    if (contentType) {
      headers["Content-Type"] = contentType;
    }
    return headers;
  }

  private getAuthHeader(): HeadersInit {
    const headers: HeadersInit = {};
    if (typeof window !== "undefined") {
      const token = localStorage.getItem("access_token");
      if (token) {
        headers["Authorization"] = `Bearer ${token}`;
      }
    }
    return headers;
  }

  async request<T>(
    path: string,
    options: RequestInit = {},
    withCredentials = true,
  ): Promise<T> {
    const url = `${BASE_URL}${path}`;
    const headers = {
      ...this.getHeaders(),
      ...this.getAuthHeader(),
      ...(options.headers || {}),
    };

    const fetchOptions: RequestInit = {
      ...options,
      headers,
    };

    if (withCredentials) {
      fetchOptions.credentials = "include";
    }

    const response = await fetch(url, fetchOptions);

    if (response.status === 204) {
      return {} as T;
    }

    let data: any;
    const contentType = response.headers.get("content-type");
    if (contentType && contentType.includes("application/json")) {
      data = await response.json();
    } else {
      data = await response.text();
    }

    if (!response.ok) {
      if (response.status === 401 && !path.includes("/auth/login") && !path.includes("/auth/sign-up")) {
        if (typeof window !== "undefined") {
          localStorage.removeItem("access_token");
          window.location.href = "/sign-in?expired=true";
        }
      }
      const message = data?.detail || data || "An unexpected error occurred";
      throw new Error(typeof message === "string" ? message : JSON.stringify(message));
    }

    return data as T;
  }

  get<T>(path: string, options?: RequestInit, withCredentials = true): Promise<T> {
    return this.request<T>(path, { ...options, method: "GET" }, withCredentials);
  }

  post<T>(path: string, body?: any, options?: RequestInit, withCredentials = true): Promise<T> {
    return this.request<T>(path, {
      ...options,
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    }, withCredentials);
  }

  put<T>(path: string, body?: any, options?: RequestInit, withCredentials = true): Promise<T> {
    return this.request<T>(path, {
      ...options,
      method: "PUT",
      body: body ? JSON.stringify(body) : undefined,
    }, withCredentials);
  }

  patch<T>(path: string, body?: any, options?: RequestInit, withCredentials = true): Promise<T> {
    return this.request<T>(path, {
      ...options,
      method: "PATCH",
      body: body ? JSON.stringify(body) : undefined,
    }, withCredentials);
  }

  delete<T>(path: string, options?: RequestInit, withCredentials = true): Promise<T> {
    return this.request<T>(path, { ...options, method: "DELETE" }, withCredentials);
  }

  async uploadFile<T>(path: string, formData: FormData, withCredentials = true): Promise<T> {
    const url = `${BASE_URL}${path}`;
    const fetchOptions: RequestInit = {
      method: "POST",
      headers: this.getAuthHeader(),
      body: formData,
    };

    if (withCredentials) {
      fetchOptions.credentials = "include";
    }

    const response = await fetch(url, fetchOptions);

    if (response.status === 204) {
      return {} as T;
    }

    let data: any;
    const ct = response.headers.get("content-type");
    if (ct && ct.includes("application/json")) {
      data = await response.json();
    } else {
      data = await response.text();
    }

    if (!response.ok) {
      if (response.status === 401) {
        if (typeof window !== "undefined") {
          localStorage.removeItem("access_token");
          window.location.href = "/sign-in?expired=true";
        }
      }
      const message = data?.detail || data || "Upload failed";
      throw new Error(typeof message === "string" ? message : JSON.stringify(message));
    }

    return data as T;
  }
}

export const api = new ApiClient();
export default api;
