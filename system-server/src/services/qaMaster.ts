import { qaDb } from "../vendors/prisma/qa-client.js";
import { Prisma } from "@prisma/qa-client";
import type { QAMaster, QAMasterListResponse } from "../types/entity/QA.js";
import type { CreateQAMasterInput, UpdateQAMasterInput, ListQAMasterInput } from "../validations/qa.js";
import { logger } from "../utils/logger.js";
import { AppError } from "../utils/errorMapper.js";
import { writeEmbedding, updateEmbedding, deleteEmbedding } from "./vectorEmbedding.js";


export async function createQAMaster(req: CreateQAMasterInput): Promise<QAMaster> {
    const startTime = Date.now();
    logger.info("Starting QA Master creation", { category: req.category, source: req.source });

    const dupCheckStart = Date.now();
    const existing = await qaDb.qaMaster.findFirst({
        where: {
            question: req.question,
            answer: req.answer,
            deletedAt: null,
        },
    });
    logger.info("Duplicate check completed", { time: `${Date.now() - dupCheckStart}ms` });

    if (existing) {
        logger.warn("Duplicate QA Master record detected", { existingId: existing.id });
        throw new AppError("Duplicate QA record already exists", "DUPLICATE_QA_RECORD", 409);
    }

    const dbInsertStart = Date.now();
    const qa = await qaDb.qaMaster.create({
        data: {
            question: req.question,
            answer: req.answer,
            source: req.source,
            category: req.category,
            assumption: req.assumption,
            targetMaterial: req.targetMaterial,
            createdBy: req.createdBy,
            createdByName: req.createdByName,
            indexingStatus: "PROCESSING",
            indexed: false,
        },
    });
    logger.info("PostgreSQL insert completed", { time: `${Date.now() - dbInsertStart}ms`, id: qa.id });

    const totalSyncTime = Date.now() - startTime;
    logger.info("QA Master created, embedding generation queued", { id: qa.id, totalSyncTime: `${totalSyncTime}ms` });

    processEmbeddingAsync(qa.id, qa.question, qa.answer, qa.createdBy!, qa.createdByName!, qa.source, qa.category || undefined);

    return qa as QAMaster;
}

/**
 * Process embedding generation asynchronously
 */
async function processEmbeddingAsync(
    qaId: string,
    question: string,
    answer: string,
    createdBy: string,
    createdByName: string,
    source: string,
    category: string | undefined
) {
    const asyncStartTime = Date.now();
    try {
        logger.info("Starting async embedding generation", { qaId });

        const embeddingStart = Date.now();
        await writeEmbedding(qaId, question, answer, createdBy, createdByName, source, category);
        const embeddingTime = Date.now() - embeddingStart;

        const dbUpdateStart = Date.now();
        await qaDb.qaMaster.update({
            where: { id: qaId },
            data: {
                indexingStatus: "COMPLETED",
                indexed: true,
                retryCount: 0,
            },
        });
        const dbUpdateTime = Date.now() - dbUpdateStart;

        const totalAsyncTime = Date.now() - asyncStartTime;
        logger.info("Async embedding generation completed", {
            qaId,
            embeddingTime: `${embeddingTime}ms`,
            dbUpdateTime: `${dbUpdateTime}ms`,
            totalAsyncTime: `${totalAsyncTime}ms`
        });
    } catch (error) {
        const totalAsyncTime = Date.now() - asyncStartTime;
        logger.error("Async embedding generation failed", { qaId, error, totalAsyncTime: `${totalAsyncTime}ms` });

        await qaDb.qaMaster.update({
            where: { id: qaId },
            data: {
                indexingStatus: "FAILED",
                retryCount: { increment: 1 },
            },
        }).catch((updateError) => {
            logger.error("Failed to update error status", { qaId, updateError });
        });
    }
}

export async function listQAMasters(filter: ListQAMasterInput): Promise<QAMasterListResponse> {
    logger.info("Listing QA Master records", { page: filter.page, pageSize: filter.pageSize, search: filter.search, userId: filter.userId });

    const page = filter.page || 1;
    const pageSize = filter.pageSize || 10;
    const skip = (page - 1) * pageSize;

    const whereClause: Prisma.QaMasterWhereInput = {
        deletedAt: null,
    };

    if (filter.userId) {
        whereClause.createdBy = filter.userId;
    }

    if (filter.search) {
        whereClause.OR = [
            { question: { contains: filter.search, mode: "insensitive" } },
            { answer: { contains: filter.search, mode: "insensitive" } },
        ];
    }

    const [total, items] = await qaDb.$transaction([
        qaDb.qaMaster.count({ where: whereClause }),
        qaDb.qaMaster.findMany({
            where: whereClause,
            skip,
            take: pageSize,
            orderBy: { createdAt: "desc" },
        }),
    ]);

    logger.info("QA Master records retrieved", { total, returned: items.length });

    return {
        data: items as QAMaster[],
        total,
        page,
        pageSize,
    };
}

export async function getQAMaster({ qaId }: { qaId: string }): Promise<QAMaster> {
    logger.info("Fetching QA Master record", { id: qaId });

    const qa = await qaDb.qaMaster.findUnique({
        where: { id: qaId },
    });

    if (!qa || qa.deletedAt) {
        logger.warn("QA Master record not found", { id: qaId });
        throw new AppError("QA Master record not found", "QA_NOT_FOUND", 404);
    }

    logger.info("QA Master record retrieved", { id: qa.id });
    return qa as QAMaster;
}

export async function updateQAMaster({ qaId, req, userId, userName }: { qaId: string; req: UpdateQAMasterInput; userId: string; userName: string }): Promise<QAMaster> {
    logger.info("Starting QA Master update", { id: qaId, userId, userName });

    const existing = await qaDb.qaMaster.findUnique({ where: { id: qaId } });

    if (!existing || existing.deletedAt) {
        throw new AppError("QA Master record not found", "QA_NOT_FOUND", 404);
    }

    if (existing.createdBy !== userId) {
        throw new AppError("Not authorized to update this QA Master", "FORBIDDEN", 403);
    }

    const contentChanged =
        (req.question && req.question !== existing.question) ||
        (req.answer && req.answer !== existing.answer);

    const updatedQa = await qaDb.qaMaster.update({
        where: { id: qaId, deletedAt: null },
        data: {
            ...req,
            indexingStatus: contentChanged ? "PROCESSING" : existing.indexingStatus,
        },
    });

    if (contentChanged) {
        updateEmbedding(
            existing.id,
            req.question || existing.question,
            req.answer || existing.answer,
            req.source || existing.source,
            req.category !== undefined ? (req.category || undefined) : (existing.category || undefined)
        )
            .then(() => qaDb.qaMaster.update({
                where: { id: qaId },
                data: { indexingStatus: "COMPLETED", indexed: true },
            }))
            .catch((error) => {
                logger.error("Embedding update failed", { id: qaId, error });
                qaDb.qaMaster.update({
                    where: { id: qaId },
                    data: { indexingStatus: "FAILED", retryCount: { increment: 1 } },
                }).catch((updateError) => {
                    logger.error("Failed to update error status", { id: qaId, updateError });
                });
            });
    }

    logger.info("QA Master updated successfully", { id: qaId });
    return updatedQa as QAMaster;
}

export async function deleteQAMaster({ qaId, userId }: { qaId: string; userId: string }): Promise<void> {
    logger.info("Starting QA Master deletion", { id: qaId, userId });

    const existing = await qaDb.qaMaster.findUnique({ where: { id: qaId } });
    logger.info("Delete authorization check", { qaId, found: !!existing, createdBy: existing?.createdBy, requestUserId: userId, deletedAt: existing?.deletedAt });

    if (!existing) {
        throw new AppError("QA Master record not found", "QA_NOT_FOUND", 404);
    }
    if (existing.createdBy !== userId) {
        throw new AppError("Not authorized to delete this QA Master", "FORBIDDEN", 403);
    }
    if (existing.deletedAt) {
        throw new AppError("QA Master record already deleted", "QA_ALREADY_DELETED", 410);
    }

    const result = await qaDb.qaMaster.updateMany({
        where: { id: qaId, deletedAt: null },
        data: { deletedAt: new Date() },
    });
    logger.info("Soft delete executed", { qaId, updateCount: result.count });

    if (result.count === 0) {
        const record = await qaDb.qaMaster.findUnique({ where: { id: qaId } });
        if (!record) {
            logger.warn("QA Master record not found for deletion", { id: qaId });
            throw new AppError("QA Master record not found", "QA_NOT_FOUND", 404);
        }
        logger.warn("QA Master record already deleted", { id: qaId });
        throw new AppError("QA Master record already deleted", "QA_ALREADY_DELETED", 410);
    }

    await deleteEmbedding(qaId).catch((error) => {
        logger.error("Embedding deletion failed but PostgreSQL record is soft-deleted", { id: qaId, error });
    });

    logger.info("QA Master deleted successfully", { id: qaId });
}
