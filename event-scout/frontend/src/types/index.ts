// Search request payload
export interface SearchRequest {
  query: string;
  filters?: {
    location?: string;
    date_range?: {
      start?: string;
      end?: string;
    };
    industry?: string[];
  };
}

// Search status types
export type SearchStatusType = 'pending' | 'processing' | 'completed' | 'failed';

export interface SearchStatus {
  search_id: string;
  status: SearchStatusType;
  created_at: string;
  updated_at: string;
  total_results?: number;
  error_message?: string;
}

// Event interface
export interface Event {
  id: string;
  name: string;
  description: string;
  start_date: string;
  end_date: string;
  location: {
    city?: string;
    country?: string;
    venue?: string;
  };
  url?: string;
  industry?: string[];
  attendee_count?: number;
  relevance_score?: number;
  created_at: string;
  updated_at: string;
}

// Search results
export interface SearchResults {
  search_id: string;
  events: Event[];
  total_count: number;
  status: SearchStatusType;
}

// API Response wrapper
export interface ApiResponse<T> {
  data: T;
  message?: string;
  error?: string;
}
