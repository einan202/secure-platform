export interface SecurityEvent {
  id: string;
  timestamp: string;
  severity: "HIGH" | "MEDIUM" | "LOW";
  title: string;
  description: string;
  assetHostname: string;
  assetIp: string;
  sourceIp: string;
  tags: string[];
  userId?: string; // owner; not part of the API contract's responses
}

export interface User {
  id: string;
  email: string;
  role: string;
  status: string;
}
