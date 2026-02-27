import { z } from "zod";

/**
 * QA Validation Schemas
 * Defines strict validation rules for QA CRUD operations
 */

export const createQASchema = z.object({
  question: z
    .string()
    .trim()
    .min(10, { message: "Question must be at least 10 characters long" })
    .max(2000, { message: "Question cannot exceed 2000 characters" }),
  answer: z
    .string()
    .trim()
    .min(20, { message: "Answer must be at least 20 characters long" })
    .max(6000, { message: "Answer cannot exceed 6000 characters" }),
  source: z.string().trim().max(50).default("MANUAL"),
  category: z.string().trim().max(100).nullable().optional(),
  assumption: z.string().trim().max(2000).nullable().optional(),
  targetMaterial: z.string().trim().max(2000).nullable().optional(),
  createdBy: z.string().trim().min(1).max(100).optional(),
  createdByName: z.string().trim().min(1).max(100).optional(),
});

export const createQAMasterSchema = createQASchema;

export const updateQASchema = z.object({
  question: z
    .string()
    .trim()
    .min(10, { message: "Question must be at least 10 characters long" })
    .max(2000, { message: "Question cannot exceed 2000 characters" })
    .optional(),
  answer: z
    .string()
    .trim()
    .min(20, { message: "Answer must be at least 20 characters long" })
    .max(6000, { message: "Answer cannot exceed 6000 characters" })
    .optional(),
  category: z.string().trim().max(100).nullable().optional(),
  assumption: z.string().trim().max(2000).nullable().optional(),
  targetMaterial: z.string().trim().max(2000).nullable().optional(),
  source: z.string().trim().max(50).optional(),
});
export const updateQAMasterSchema = updateQASchema;

export const listQAMasterSchema = z.object({
  page: z
    .string()
    .optional()
    .default("1")
    .transform((val) => Number(val))
    .refine((val) => Number.isInteger(val) && val > 0, {
      message: "Page must be a positive integer",
    }),
  pageSize: z
    .string()
    .optional()
    .default("10")
    .transform((val) => Number(val))
    .refine((val) => Number.isInteger(val) && val > 0 && val <= 100, {
      message: "Page size must be between 1 and 100",
    }),
  search: z.string().trim().min(1).max(200).optional(),
  userId: z.string().trim().min(1).max(100).optional(),
});

export const qaMasterIdSchema = z.object({
  id: z.string().uuid({ message: "Invalid QA Master ID format" }),
});

export type CreateQAMasterInput = z.infer<typeof createQASchema>;
export type UpdateQAMasterInput = z.infer<typeof updateQASchema>;
export type ListQAMasterInput = z.infer<typeof listQAMasterSchema>;
