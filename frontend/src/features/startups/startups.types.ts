export interface Startup {
  id: number;
  company_name: string;
  short_description: string;
  thumbnail_url: string | null;
  location: string;
  tags: string[];
  logo_url?: string | null;
}

export interface StartupListResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: Startup[];
}
