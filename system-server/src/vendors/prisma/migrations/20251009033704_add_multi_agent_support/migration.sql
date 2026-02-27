-- CreateEnum
CREATE TYPE "AIAgentType" AS ENUM ('CHAT_AI', 'DEEP_RESEARCH', 'PATENT_SEARCH');

-- AlterTable
ALTER TABLE "message" ADD COLUMN     "agentType" "AIAgentType" NOT NULL DEFAULT 'CHAT_AI',
ADD COLUMN     "relatedTaskId" TEXT;

-- AlterTable
ALTER TABLE "thread" ADD COLUMN     "defaultAgentType" "AIAgentType" NOT NULL DEFAULT 'CHAT_AI';

-- データ移行: 既存ThreadのmodeをdefaultAgentTypeに移行
UPDATE "thread" SET "defaultAgentType" =
  CASE "mode"
    WHEN 'NORMAL' THEN 'CHAT_AI'::"AIAgentType"
    WHEN 'MARKET_DEEP_RESEARCH' THEN 'DEEP_RESEARCH'::"AIAgentType"
    WHEN 'PATENT_SEARCH' THEN 'PATENT_SEARCH'::"AIAgentType"
    ELSE 'CHAT_AI'::"AIAgentType"
  END;

-- データ移行: 既存MessageのagentTypeをThreadのmodeから推測して設定
UPDATE "message" m
SET "agentType" = (
  SELECT
    CASE t."mode"
      WHEN 'NORMAL' THEN 'CHAT_AI'::"AIAgentType"
      WHEN 'MARKET_DEEP_RESEARCH' THEN 'DEEP_RESEARCH'::"AIAgentType"
      WHEN 'PATENT_SEARCH' THEN 'PATENT_SEARCH'::"AIAgentType"
      ELSE 'CHAT_AI'::"AIAgentType"
    END
  FROM "thread" t
  WHERE t."threadId" = m."threadId"
);
