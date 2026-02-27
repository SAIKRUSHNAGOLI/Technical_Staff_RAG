-- CreateEnum
CREATE TYPE "PatentWhitespaceStatus" AS ENUM ('PHASE1_SEARCHING', 'PHASE1_COMPLETED', 'PHASE2_PROCESSING', 'COMPLETED', 'ERROR');

-- AlterEnum
ALTER TYPE "AIAgentType" ADD VALUE 'PATENT_WHITESPACE';

-- CreateTable
CREATE TABLE "patent_whitespace_task" (
    "patentWhitespaceTaskId" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "taskId" TEXT NOT NULL,
    "provisionalClaims" TEXT[],
    "status" "PatentWhitespaceStatus" NOT NULL DEFAULT 'PHASE1_SEARCHING',
    "similarPatents" JSONB,
    "noveltyAnalysis" JSONB,
    "totalPatents" INTEGER,
    "highNoveltyCount" INTEGER,
    "lowNoveltyCount" INTEGER,
    "errorMessage" TEXT,
    "errorDetails" TEXT,
    "processingTimeMs" INTEGER,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "patent_whitespace_task_pkey" PRIMARY KEY ("patentWhitespaceTaskId")
);

-- CreateTable
CREATE TABLE "patent_whitespace_task_detail" (
    "patentWhitespaceTaskDetailId" TEXT NOT NULL,
    "patentWhitespaceTaskId" TEXT NOT NULL,
    "comparisonId" TEXT NOT NULL,
    "comparisonTable" JSONB NOT NULL,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "patent_whitespace_task_detail_pkey" PRIMARY KEY ("patentWhitespaceTaskDetailId")
);

-- CreateIndex
CREATE UNIQUE INDEX "patent_whitespace_task_taskId_key" ON "patent_whitespace_task"("taskId");

-- CreateIndex
CREATE INDEX "patent_whitespace_task_threadId_idx" ON "patent_whitespace_task"("threadId");

-- CreateIndex
CREATE INDEX "patent_whitespace_task_userId_idx" ON "patent_whitespace_task"("userId");

-- CreateIndex
CREATE INDEX "patent_whitespace_task_status_idx" ON "patent_whitespace_task"("status");

-- CreateIndex
CREATE UNIQUE INDEX "patent_whitespace_task_detail_comparisonId_key" ON "patent_whitespace_task_detail"("comparisonId");

-- CreateIndex
CREATE INDEX "patent_whitespace_task_detail_patentWhitespaceTaskId_idx" ON "patent_whitespace_task_detail"("patentWhitespaceTaskId");

-- CreateIndex
CREATE INDEX "patent_whitespace_task_detail_comparisonId_idx" ON "patent_whitespace_task_detail"("comparisonId");

-- AddForeignKey
ALTER TABLE "patent_whitespace_task" ADD CONSTRAINT "patent_whitespace_task_threadId_fkey" FOREIGN KEY ("threadId") REFERENCES "thread"("threadId") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "patent_whitespace_task" ADD CONSTRAINT "patent_whitespace_task_userId_fkey" FOREIGN KEY ("userId") REFERENCES "user"("user_id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "patent_whitespace_task_detail" ADD CONSTRAINT "patent_whitespace_task_detail_patentWhitespaceTaskId_fkey" FOREIGN KEY ("patentWhitespaceTaskId") REFERENCES "patent_whitespace_task"("patentWhitespaceTaskId") ON DELETE CASCADE ON UPDATE CASCADE;
