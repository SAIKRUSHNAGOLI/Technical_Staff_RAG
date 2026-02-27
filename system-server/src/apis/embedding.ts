import { Hono } from "hono";
import { zValidator } from "@hono/zod-validator";
import { authMiddleware } from "../middlewares/auth.js";
import * as VectorService from "../services/vectorEmbedding.js";
import {
  writeEmbeddingSchema,
  chunkIdSchema,
} from "../validations/embedding.js";
import { catchAsync } from "../utils/catchAsync.js";
import { sendSuccess } from "../utils/apiResponse.js";
import { logger } from "../utils/logger.js";
import type { WriteEmbeddingReq } from "../types/req/embedding.js";
import type { WriteEmbeddingRes, ReadEmbeddingRes } from "../types/res/embedding.js";

const embeddingRouter = new Hono<{
  Variables: {
    userId: string;
    userName: string;
  };
}>();

embeddingRouter.post(
  "/write",
  authMiddleware,
  zValidator("json", writeEmbeddingSchema),
  catchAsync(async (c, context) => {
    const { qaId, question, answer, source, category } = await c.req.json<WriteEmbeddingReq>();
    const userId = c.get("userId");
    const userName = c.get("userName");

    logger.info("Writing embedding", { ...context });

    const result = await VectorService.writeEmbedding(
      qaId,
      question,
      answer,
      userId,
      userName,
      source,
      category
    );
    const response: WriteEmbeddingRes = { qaId: result.qaId };
    return sendSuccess(c, 201, "Embedding created successfully", response);
  }),
);

embeddingRouter.get(
  "/read/:chunkId",
  authMiddleware,
  zValidator("param", chunkIdSchema),
  catchAsync(async (c, context) => {
    const chunkId = c.req.param("chunkId");

    logger.info("Reading embedding", { ...context, chunkId });

    const result = await VectorService.readEmbedding(chunkId);
    return sendSuccess(c, 200, "Embedding retrieved successfully", result as ReadEmbeddingRes);
  }),
);

export { embeddingRouter };
