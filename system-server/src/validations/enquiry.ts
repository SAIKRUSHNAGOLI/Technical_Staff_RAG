import { z } from "zod";

export const createEnquirySchema = z.object({
  question: z
    .string()
    .trim()
    .min(10, { message: "Question must be at least 10 characters long" })
    .max(1000, { message: "Question cannot exceed 1000 characters" }),
});

export type CreateEnquiryInput = z.infer<typeof createEnquirySchema> & {
  userId: string;
  userName: string;
};
