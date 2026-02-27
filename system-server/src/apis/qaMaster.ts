import { Hono } from "hono";
import { zValidator } from "@hono/zod-validator";
import { authMiddleware } from "../middlewares/auth.js";
import * as QAMasterService from "../services/qaMaster.js";
import { createQAMasterSchema, listQAMasterSchema, updateQAMasterSchema, qaMasterIdSchema } from "../validations/qa.js";
import { catchAsync } from "../utils/catchAsync.js";
import { sendSuccess, sendNoContent } from "../utils/apiResponse.js";
import { logger } from "../utils/logger.js";

const qaMasterRouter = new Hono<{
    Variables: {
        userId: string;
        userName: string;
    };
}>();

qaMasterRouter.post(
    "/",
    authMiddleware,
    zValidator("json", createQAMasterSchema),
    catchAsync(async (c, context) => {
        const body = await c.req.json();
        const userId = c.get("userId");
        const userName = c.get("userName");

        logger.info("Creating QA Master", { ...context, category: body.category });

        const data = await QAMasterService.createQAMaster({ 
            ...body, 
            createdBy: userId,
            createdByName: userName
        });
        return sendSuccess(c, 201, "QA Master created successfully", data);
    })
);

qaMasterRouter.get(
    "/",
    authMiddleware,
    zValidator("query", listQAMasterSchema),
    catchAsync(async (c, context) => {
        const { page, pageSize, search, userId } = c.req.query();

        logger.info("Listing QA Masters", { ...context, page, pageSize, userId });

        const data = await QAMasterService.listQAMasters({ page: Number(page) || 1, pageSize: Number(pageSize) || 20, search, userId });
        return sendSuccess(c, 200, "QA Masters retrieved successfully", data);
    })
);

qaMasterRouter.get(
    "/:id",
    authMiddleware,
    zValidator("param", qaMasterIdSchema),
    catchAsync(async (c, context) => {
        const id = c.req.param("id");

        logger.info("Getting QA Master", { ...context, id });

        const data = await QAMasterService.getQAMaster({ qaId: id });
        return sendSuccess(c, 200, "QA Master retrieved successfully", data);
    })
);

qaMasterRouter.patch(
    "/:id",
    authMiddleware,
    zValidator("param", qaMasterIdSchema),
    zValidator("json", updateQAMasterSchema),
    catchAsync(async (c, context) => {
        const id = c.req.param("id");
        const body = await c.req.json();
        const userId = c.get("userId");
        const userName = c.get("userName");

        logger.info("Updating QA Master", { ...context, id });

        const data = await QAMasterService.updateQAMaster({ qaId: id, req: body, userId, userName });
        return sendSuccess(c, 200, "QA Master updated successfully", data);
    })
);

qaMasterRouter.delete(
    "/:id",
    authMiddleware,
    zValidator("param", qaMasterIdSchema),
    catchAsync(async (c, context) => {
        const id = c.req.param("id");
        const userId = c.get("userId");

        logger.info("Deleting QA Master", { ...context, id });

        await QAMasterService.deleteQAMaster({ qaId: id, userId });
        return sendNoContent(c);
    })
);
export { qaMasterRouter };
