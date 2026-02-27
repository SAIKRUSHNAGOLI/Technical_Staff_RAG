import type { Context } from "hono";
import type { StatusCode, ContentfulStatusCode } from "hono/utils/http-status";

export interface SuccessResponse<T> {
  success: true;
  statusCode: SuccessStatusCode;
  message?: string;
  data?: T;
}

interface ErrorResponse {
  status: "error";
  error: string;
  detail?: string;
}

interface PaginatedResponse<T> {
  status: "success";
  data: T[];
  total: number;
  page: number;
  pageSize: number;
}

export type SuccessStatusCode = StatusCode;

export type ErrorStatusCode = StatusCode;

export function sendSuccess<T>(
  c: Context,
  statusCode: SuccessStatusCode,
  message?: string,
  data?: T
) {
  const response: SuccessResponse<T> = {
    success: true,
    statusCode,
    ...(message !== undefined && { message }),
    ...(data !== undefined && { data }),
  };

  return c.json(response, statusCode as ContentfulStatusCode);
}
export function sendNoContent(c: Context) {
  return c.body(null, 204);
}

export function sendError(c: Context, error: string, detail?: string, statusCode: ErrorStatusCode = 500) {
  return c.json<ErrorResponse>({ status: "error", error, detail }, statusCode as ContentfulStatusCode);
}

export function sendPaginated<T>(
  c: Context,
  data: T[],
  total: number,
  page: number,
  pageSize: number,
  statusCode: 200 | 201 = 200
) {
  return c.json<PaginatedResponse<T>>(
    { status: "success", data, total, page, pageSize },
    statusCode
  );
}

export function sendNotFound(c: Context, message = "Resource not found") {
  return sendError(c, message, undefined, 404);
}

export function sendBadRequest(c: Context, message: string, detail?: string) {
  return sendError(c, message, detail, 400);
}

export function sendValidationError(c: Context, detail: string) {
  return sendError(c, "Validation Error", detail, 400);
}
