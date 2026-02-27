import { SERVER_URL } from "@/constants/env";
import { BaseApiCaller } from "./common/baseApi";

export interface QAMaster {
    id: string;
    question: string;
    answer: string;
    source: string;
    category: string;
    indexingStatus: 'PENDING' | 'COMPLETED';
    retryCount: number;
    indexed: boolean;
    createdBy: string | null;
    createdByName: string | null;
    createdAt: string;
    updatedAt: string;
    assumption?: string | null;
    targetMaterial?: string | null;
}

export interface QAMasterListResponse {
    data: QAMaster[];
    total: number;
    page: number;
    pageSize: number;
}

export interface ApiResponse<T> {
    success: boolean;
    statusCode: number;
    message: string;
    data: T;
}

export interface CreateQARequest {
    question: string;
    answer: string;
    source: string;
    category: string;
    assumption?: string;
    targetMaterial?: string;
}

export interface UpdateQARequest {
    question: string;
    answer: string;
    category: string;
    assumption?: string;
    targetMaterial?: string;
}

export class QAApi extends BaseApiCaller {
    private constructor() {
        super();
    }

    /**
     * Create a new Q&A contribution
     */
    static async createQA(data: CreateQARequest): Promise<QAMaster> {
        const response = await fetch(`${SERVER_URL}/qa-masters`, {
            method: 'POST',
            headers: this.buildHeadersSync(),
            body: JSON.stringify(data),
            ...this.getFetchOptions(),
        });

        const res: ApiResponse<QAMaster> = await this.handleApiResponse(response);
        return res.data;
    }

    /**
     * Get list of Q&A contributions with pagination and search
     */
    static async getQAList(params?: {
        page?: number;
        pageSize?: number;
        search?: string;
        userId?: string;
    }): Promise<QAMasterListResponse> {
        const queryParams = new URLSearchParams({
            page: String(params?.page || 1),
            pageSize: String(params?.pageSize || 20),
            ...(params?.search && { search: params.search }),
            ...(params?.userId && { userId: params.userId }),
        });

        const response = await fetch(`${SERVER_URL}/qa-masters?${queryParams}`, {
            method: 'GET',
            headers: this.buildHeadersSync(),
            ...this.getFetchOptions(),
        });

        const res: ApiResponse<QAMasterListResponse> = await this.handleApiResponse(response);
        return res.data;
    }

    /**
     * Update an existing Q&A contribution
     */
    static async updateQA(id: string, data: UpdateQARequest): Promise<QAMaster> {
        const response = await fetch(`${SERVER_URL}/qa-masters/${id}`, {
            method: 'PATCH',
            // ADDED HEADERS HERE
            headers: this.buildHeadersSync(),
            body: JSON.stringify(data),
            ...this.getFetchOptions(),
        });

        const res: ApiResponse<QAMaster> = await this.handleApiResponse(response);
        return res.data;
    }

    /**
     * Delete a Q&A contribution
     */
    static async deleteQA(id: string): Promise<void> {
        const response = await fetch(`${SERVER_URL}/qa-masters/${id}`, {
            method: 'DELETE',
            // ADDED HEADERS HERE
            headers: this.buildHeadersSync(),
            ...this.getFetchOptions(),
        });

        // 204 No Content is a successful deletion
        if (response.status === 204) return;

        await this.handleApiResponse(response);
    }
}
