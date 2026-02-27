-- CreateEnum
CREATE TYPE "PatentSearchType" AS ENUM ('J_PLATPAT', 'GOOGLE_PATENTS', 'PATENTSQUARE');

-- AlterEnum
ALTER TYPE "AiAgentMode" ADD VALUE 'PATENT_SEARCH';

-- CreateTable
CREATE TABLE "patent_search_task" (
    "patentSearchTaskId" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "taskId" TEXT NOT NULL,
    "patentSearchType" "PatentSearchType" NOT NULL,
    "patentSearchQuery" TEXT NOT NULL,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "patent_search_task_pkey" PRIMARY KEY ("patentSearchTaskId")
);

-- CreateIndex
CREATE UNIQUE INDEX "patent_search_task_taskId_key" ON "patent_search_task"("taskId");

-- AddForeignKey
ALTER TABLE "patent_search_task" ADD CONSTRAINT "patent_search_task_threadId_fkey" FOREIGN KEY ("threadId") REFERENCES "thread"("threadId") ON DELETE RESTRICT ON UPDATE CASCADE;
