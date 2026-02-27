/**
 * QA Master Entity Types
 * Represents Q&A data stored in separate qa_db database
 */

export type QAMaster = {
    id: string;
    question: string;
    answer: string;
    source: string;
    category: string | null;
    createdBy: string | null;
    createdByName: string | null;
    indexingStatus: "PROCESSING" | "COMPLETED" | "FAILED";
    retryCount: number;
    indexed: boolean;
    createdAt: Date;
    updatedAt: Date;
    deletedAt?: Date | null;
};

export type QAMasterListResponse = {
    data: QAMaster[];
    total: number;
    page: number;
    pageSize: number;
};
