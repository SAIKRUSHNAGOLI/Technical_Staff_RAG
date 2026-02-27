-- CreateEnum
CREATE TYPE "PatentWhitespaceV2Status" AS ENUM ('STEP1_SEARCHING', 'STEP1_COMPLETED', 'STEP2_PROCESSING', 'STEP2_COMPLETED', 'ERROR');

-- AlterEnum
ALTER TYPE "AIAgentType" ADD VALUE 'PATENT_WHITESPACE_V2';

-- CreateTable
CREATE TABLE "patent_whitespace_v2_task" (
    "patentWhitespaceV2TaskId" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "taskId" TEXT NOT NULL,
    "provisionalClaims" TEXT[],
    "status" "PatentWhitespaceV2Status" NOT NULL DEFAULT 'STEP1_SEARCHING',
    "comparisonTable" JSONB,
    "totalCount" INTEGER,
    "detailedComparisonTable" JSONB,
    "totalPatents" INTEGER,
    "matchCount" INTEGER,
    "uncertainCount" INTEGER,
    "mismatchCount" INTEGER,
    "errorMessage" TEXT,
    "errorDetails" TEXT,
    "processingTimeMs" INTEGER,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "patent_whitespace_v2_task_pkey" PRIMARY KEY ("patentWhitespaceV2TaskId")
);

-- CreateIndex
CREATE UNIQUE INDEX "patent_whitespace_v2_task_taskId_key" ON "patent_whitespace_v2_task"("taskId");

-- CreateIndex
CREATE INDEX "patent_whitespace_v2_task_threadId_idx" ON "patent_whitespace_v2_task"("threadId");

-- CreateIndex
CREATE INDEX "patent_whitespace_v2_task_userId_idx" ON "patent_whitespace_v2_task"("userId");

-- CreateIndex
CREATE INDEX "patent_whitespace_v2_task_status_idx" ON "patent_whitespace_v2_task"("status");

-- AddForeignKey
ALTER TABLE "patent_whitespace_v2_task" ADD CONSTRAINT "patent_whitespace_v2_task_threadId_fkey" FOREIGN KEY ("threadId") REFERENCES "thread"("threadId") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "patent_whitespace_v2_task" ADD CONSTRAINT "patent_whitespace_v2_task_userId_fkey" FOREIGN KEY ("userId") REFERENCES "user"("user_id") ON DELETE CASCADE ON UPDATE CASCADE;
