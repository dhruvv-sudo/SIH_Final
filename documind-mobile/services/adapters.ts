import type { ApiDocument } from './api/documents';
import type { InsightApiItem, CrossDocumentEntity } from './api/insights';
import type { ApiNotification } from './api/notifications';
import type { DocumentRecord, DocumentStatus, DocumentType, GraphEntity, InsightItem, NotificationItem } from '@/types';

function mapMimeToType(mime?: string | null, filename?: string): DocumentType {
  const lowerName = filename?.toLowerCase() ?? '';
  if (mime?.includes('pdf') || lowerName.endsWith('.pdf')) return 'PDF';
  if (mime?.includes('wordprocessingml') || lowerName.endsWith('.docx')) return 'DOCX';
  if (mime?.startsWith('image/') || /\.(jpg|jpeg|png|gif|webp|bmp)$/.test(lowerName)) return 'Image';
  return 'Scanned document';
}

function mapStatus(doc: ApiDocument): DocumentStatus {
  switch (doc.status) {
    case 'COMPLETED':
      return doc.risk === 'Medium' || doc.risk === 'High' ? 'Needs Review' : 'Processed';
    case 'FAILED':
      return 'Failed';
    case 'QUEUED':
    case 'PROCESSING':
      return 'Processing';
    default:
      return 'Uploaded';
  }
}

function formatDate(iso?: string | null): string {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return date.toLocaleDateString(undefined, { day: '2-digit', month: 'short', year: 'numeric' });
}

/** Converts a real backend DocumentRecord into the shape the existing UI expects. */
export function adaptDocument(doc: ApiDocument): DocumentRecord {
  return {
    id: doc.id,
    name: doc.title || doc.filename,
    type: mapMimeToType(doc.mime_type, doc.filename),
    status: mapStatus(doc),
    uploaded: formatDate(doc.created_at),
    pages: doc.page_count ?? 0,
    confidence: doc.confidence != null ? Math.round(doc.confidence) : 0,
    category: doc.category || (doc.status === 'FAILED' ? 'Failed' : 'Processing'),
    summary:
      doc.summary ||
      (doc.status === 'FAILED'
        ? `Processing failed: ${doc.error || 'Unknown error'}`
        : doc.status === 'COMPLETED'
          ? 'No summary was extracted from this document.'
          : 'Processing is still in progress.'),
    risk: (doc.risk as 'Low' | 'Medium' | 'High') || 'Low',
    error: doc.error,
  };
}

export function adaptInsight(item: InsightApiItem): InsightItem {
  return {
    id: item.id,
    title: item.title,
    detail: item.detail,
    severity: item.severity,
    source: item.source,
  };
}

export function adaptCrossDocumentEntity(entity: CrossDocumentEntity): GraphEntity {
  return {
    id: entity.id,
    name: entity.name,
    kind: entity.type,
    detail: entity.detail,
    related: entity.related,
  };
}

function relativeTime(iso: string | null): string {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  const diffMs = Date.now() - date.getTime();
  const minutes = Math.round(diffMs / 60000);
  if (minutes < 1) return 'just now';
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} hr ago`;
  const days = Math.round(hours / 24);
  if (days === 1) return 'Yesterday';
  if (days < 7) return `${days} days ago`;
  return formatDate(iso);
}

export function adaptNotification(item: ApiNotification, readIds: Set<string>): NotificationItem {
  const category: NotificationItem['category'] =
    item.category === 'Document processing' || item.category === 'Insights' || item.category === 'Reports'
      ? item.category
      : 'System';
  return {
    id: item.id,
    category,
    title: item.title,
    detail: item.detail,
    time: relativeTime(item.time),
    read: readIds.has(item.id),
    tone: item.tone,
  };
}
