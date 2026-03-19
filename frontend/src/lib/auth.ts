export function getToken(): string | null {
  return localStorage.getItem("token");
}

export function setToken(token: string) {
  localStorage.setItem("token", token);
}

export function clearTokens() {
  localStorage.removeItem("token");
  localStorage.removeItem("refresh_token");
}

export function getRefreshToken(): string | null {
  return localStorage.getItem("refresh_token");
}

export function setRefreshToken(token: string) {
  localStorage.setItem("refresh_token", token);
}

// Decode custom backend token format: {base64_payload}.{base64_signature}
// This is NOT a standard JWT (which is header.payload.sig).
// Our backend puts the payload FIRST at index [0].
export function parseJwt(token: string) {
  try {
    const base64 = token.split('.')[0]; // payload is the FIRST segment
    const padded = base64.replace(/-/g, '+').replace(/_/g, '/');
    const padding = '='.repeat((4 - (padded.length % 4)) % 4);
    const jsonPayload = decodeURIComponent(
      window.atob(padded + padding).split('').map(function(c) {
        return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
      }).join('')
    );
    return JSON.parse(jsonPayload);
  } catch (e) {
    console.error('parseJwt error:', e);
    return null;
  }
}
