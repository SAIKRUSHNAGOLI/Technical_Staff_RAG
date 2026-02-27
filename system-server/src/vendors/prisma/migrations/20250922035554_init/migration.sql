-- AlterEnum
ALTER TYPE "DeepResearchAgentType" ADD VALUE 'QUALITY_AGENT';

-- AlterEnum
-- This migration adds more than one value to an enum.
-- With PostgreSQL versions 11 and earlier, this is not possible
-- in a single migration. This can be worked around by creating
-- multiple migrations, each migration adding only one value to
-- the enum.


ALTER TYPE "DeepResearchPhase" ADD VALUE 'QUALITY_ASSESSMENT';
ALTER TYPE "DeepResearchPhase" ADD VALUE 'ADDITIONAL_RESEARCH';
