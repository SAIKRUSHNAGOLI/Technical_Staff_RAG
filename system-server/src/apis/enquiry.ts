import { Hono } from "hono";
import { zValidator } from "@hono/zod-validator";
import { authMiddleware } from "../middlewares/auth.js";
import * as EnquiryService from "../services/enquiry.js";
import { createEnquirySchema } from "../validations/enquiry.js";
import { catchAsync } from "../utils/catchAsync.js";
import { logger } from "../utils/logger.js";
import { stream } from "hono/streaming";

const enquiryRouter = new Hono<{
  Variables: {
    userId: string;
    userName: string;
  };
}>();

enquiryRouter.post(
  "/",
  authMiddleware,
  zValidator("json", createEnquirySchema),
  catchAsync(async (c, context) => {
    const body = await c.req.json();
    const userId = c.get("userId");
    const userName = c.get("userName");

    logger.info("Creating streaming enquiry", { ...context, question: body.question });

    const streamData = await EnquiryService.createEnquiryStream({
      ...body,
      userId,
      userName,
    });

    return stream(c, async (stream) => {
      for await (const chunk of streamData) {
        await stream.write(chunk);
      }
    });
  })
);

export { enquiryRouter };
