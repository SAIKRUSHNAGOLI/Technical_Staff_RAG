import type { Context, Next, Handler } from "hono";
import { logger, getRequestContext, type LogContext } from "./logger.js";
import { sendError } from "./apiResponse.js";
import { mapErrorToResponse } from "./errorMapper.js";

type AsyncHandler = (c: Context, context: LogContext) => Promise<Response>;

export function catchAsync(handler: AsyncHandler): Handler {
  return async (c: Context, _next: Next) => {
    const context = getRequestContext(c);
    if (handler.name) {
      context.function = handler.name;
    }
    try {
      return await handler(c, context);
    } catch (error) {
      logger.error("Request handler error", error, context);

      const { code, message, statusCode } = mapErrorToResponse(error);
      return sendError(c, message, code, statusCode as 400 | 404 | 500);
    }
  };
}
