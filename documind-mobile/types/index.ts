export type DocumentStatus =
  | 'Processed'
  | 'Processing'
  | 'Needs Review'
  | 'Failed'
  | 'Uploaded';

export type DocumentType = 'PDF' | 'DOCX' | 'Scanned document' | 'Image';

export interface DocumentRecord {
  id: string;
  name: string;
  type: DocumentType;
  status: DocumentStatus;
  uploaded: string;
  pages: number;
  confidence: number;
  category: string;
  summary: string;
  risk: 'Low' | 'Medium' | 'High';
  error?: string | null;
}

export interface ActivityItem {
  id: string;
  title: string;
  detail: string;
  time: string;
  icon: string;
  tone: 'blue' | 'green' | 'amber';
}

export interface InsightItem {
  id: string;
  title: string;
  detail: string;
  severity: 'Medium' | 'High' | 'Low';
  source: string;
}

export interface AppUser {
  name: string;
  initials: string;
  organization: string;
  role: string;
  lastLogin: string;
}

export interface NotificationItem {
  id: string;
  category: 'Document processing' | 'Insights' | 'Reports' | 'System';
  title: string;
  detail: string;
  time: string;
  read: boolean;
  tone: 'green' | 'amber' | 'blue';
}

export type EntityType = 'PERSON' | 'ORGANIZATION' | 'LOCATION' | 'PRODUCT' | 'CONCEPT';

export interface GraphEntity {
  id: string;
  name: string;
  kind: EntityType;
  detail: string;
  related: string[];
}
