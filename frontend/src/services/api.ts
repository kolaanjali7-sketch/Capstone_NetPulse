export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  token?: string,
  onUnauthorized?: () => void,
): Promise<T> {
  if (!path.startsWith("/") || path.startsWith("//")) {
    throw new Error("Invalid API path");
  }
  const headers = new Headers(options.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let response: Response;
  try {
    response = await fetch(path, { ...options, headers });
  } catch {
    throw new Error("Unable to reach the server. Please try again.");
  }
  if (!response.ok) {
    if (response.status === 401 && token) onUnauthorized?.();
    const message = response.status === 401 ? "Invalid credentials or session expired."
      : response.status === 403 ? "You do not have permission for this action."
      : response.status === 422 ? "Please check the submitted information."
      : `Request failed (HTTP ${response.status}).`;
    throw new ApiError(response.status, message);
  }
  return response.json() as Promise<T>;
}
