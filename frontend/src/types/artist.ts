import type { ArtField } from '../services/auth'

export type OpportunityType = 'exhibition' | 'competition' | 'workshop' | 'other'
export type OpportunityStatus = 'preparation' | 'open' | 'closed' | 'selection' | 'finished'

export const OPPORTUNITY_STATUS_LABEL: Record<OpportunityStatus, string> = {
  preparation: 'Priprema',
  open: 'Otvoreno za prijave',
  closed: 'Prijave zatvorene',
  selection: 'U procesu odabira',
  finished: 'Završeno',
};


export type ApplicationStatus = 'submitted' | 'in_review' | 'needs_info' | 'accepted' | 'rejected';
export const APPLICATION_STATUS_LABEL: Record<ApplicationStatus, string> = {
  submitted: 'Predana',
  in_review: 'U pregledu',
  needs_info: 'Potrebna dopuna',
  accepted: 'Prihvaćena',
  rejected: 'Odbijena',
};

export interface ApplicationMaterial { name: string; url: string }

export interface ApplicationInput {
  message: string;
  artwork_ids: number[];
  materials: ApplicationMaterial[];
}

export interface ApplicationCreated {
  id: number;
  message: string;
  materials: ApplicationMaterial[];
  status: ApplicationStatus;
  submitted_at: string;
}

export interface Application {
  id: number;
  opportunity_id: number;
  opportunity_title: string;
  opportunity_status: OpportunityStatus;
  status: ApplicationStatus;
  message: string;
  rejection_reason: string;
  submitted_at: string;
  artworks: { id: number; title: string }[];
  materials: ApplicationMaterial[];
}

export interface ArtworkFile { id: number; url: string; file_type: string }

export interface Artwork {
  id: number;
  title: string;
  year_created: number | null;
  technique: string;
  dimensions: string;
  description: string;
  is_public: boolean;
  files: ArtworkFile[];
}
export type ArtworkInput = Omit<Artwork, 'id' | 'files'>;

export interface Exhibition { id: number; title: string; year: number | null; description: string }

export interface Participation {
  opportunity_id: number;
  title: string;
  type: OpportunityType;
  starts_at: string | null;
}

export interface ArtistProfile {
  first_name: string;
  last_name: string;
  biography: string;
  work_description: string;
  website_url: string;
  social_url: string;
  portfolio_public: boolean;
  art_fields: ArtField[];
  participations: Participation[];
}

export interface ProfileUpdate {
  first_name: string;
  last_name: string;
  biography: string;
  work_description: string;
  website_url: string;
  social_url: string;
  art_fields: number[]; // PATCH prima id-eve područja
  portfolio_public: boolean;
}

export interface Opportunity {
  id: number;
  type: OpportunityType;
  title: string;
  description: string;
  field: number;
  field_name: string;
  organizer_name: string;
  deadline: string | null;
  address: string;
  latitude: string | null;
  longitude: string | null;
  starts_at: string | null;
  ends_at: string | null;
  age_criteria: string;
  reward: string;
  status: OpportunityStatus;
  created_at: string;
}
