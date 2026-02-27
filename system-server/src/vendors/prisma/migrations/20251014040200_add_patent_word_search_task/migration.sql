-- CreateEnum
CREATE TYPE "PatentWordSearchStatus" AS ENUM ('HEARING', 'SEARCHING', 'COMPLETED', 'ERROR');

-- AlterEnum
ALTER TYPE "AIAgentType" ADD VALUE 'PATENT_WORD_SEARCH';

-- CreateTable
CREATE TABLE "patent_word_search_task" (
    "patentWordSearchTaskId" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "taskId" TEXT NOT NULL,
    "keywords" TEXT[],
    "keywordMatchMode" TEXT NOT NULL DEFAULT 'AND',
    "targetColumns" TEXT[],
    "status" "PatentWordSearchStatus" NOT NULL DEFAULT 'HEARING',
    "resultCount" INTEGER,
    "results" JSONB,
    "errorMessage" TEXT,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "patent_word_search_task_pkey" PRIMARY KEY ("patentWordSearchTaskId")
);

-- CreateIndex
CREATE UNIQUE INDEX "patent_word_search_task_taskId_key" ON "patent_word_search_task"("taskId");

-- CreateIndex
CREATE INDEX "patent_word_search_task_threadId_idx" ON "patent_word_search_task"("threadId");

-- CreateIndex
CREATE INDEX "patent_word_search_task_userId_idx" ON "patent_word_search_task"("userId");

-- CreateIndex
CREATE INDEX "patent_word_search_task_status_idx" ON "patent_word_search_task"("status");

-- AddForeignKey
ALTER TABLE "patent_word_search_task" ADD CONSTRAINT "patent_word_search_task_threadId_fkey" FOREIGN KEY ("threadId") REFERENCES "thread"("threadId") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "patent_word_search_task" ADD CONSTRAINT "patent_word_search_task_userId_fkey" FOREIGN KEY ("userId") REFERENCES "user"("user_id") ON DELETE CASCADE ON UPDATE CASCADE;
