-- CreateTable
CREATE TABLE "keyword_clearance_task_detail" (
    "keywordClearanceTaskDetailId" TEXT NOT NULL,
    "keywordClearanceTaskId" TEXT NOT NULL,
    "comparisonId" TEXT NOT NULL,
    "patentNumber" TEXT NOT NULL,
    "patentTitle" TEXT NOT NULL,
    "overallJudgment" TEXT NOT NULL,
    "judgmentReason" TEXT NOT NULL,
    "importanceScore" DOUBLE PRECISION NOT NULL,
    "matchedKeywords" TEXT[],
    "matchedLocations" TEXT[],
    "googlePatentsUrl" TEXT,
    "claimDetails" JSONB NOT NULL,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "keyword_clearance_task_detail_pkey" PRIMARY KEY ("keywordClearanceTaskDetailId")
);

-- CreateIndex
CREATE UNIQUE INDEX "keyword_clearance_task_detail_comparisonId_key" ON "keyword_clearance_task_detail"("comparisonId");

-- CreateIndex
CREATE INDEX "keyword_clearance_task_detail_keywordClearanceTaskId_idx" ON "keyword_clearance_task_detail"("keywordClearanceTaskId");

-- CreateIndex
CREATE INDEX "keyword_clearance_task_detail_comparisonId_idx" ON "keyword_clearance_task_detail"("comparisonId");

-- CreateIndex
CREATE INDEX "keyword_clearance_task_detail_patentNumber_idx" ON "keyword_clearance_task_detail"("patentNumber");

-- AddForeignKey
ALTER TABLE "keyword_clearance_task_detail" ADD CONSTRAINT "keyword_clearance_task_detail_keywordClearanceTaskId_fkey" FOREIGN KEY ("keywordClearanceTaskId") REFERENCES "keyword_clearance_task"("keywordClearanceTaskId") ON DELETE CASCADE ON UPDATE CASCADE;
