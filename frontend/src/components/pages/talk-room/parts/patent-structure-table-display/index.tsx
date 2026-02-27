/**
 * 特許構成表表示コンポーネント
 * 抽出された特許請求項を構造化されたテーブル形式で表示
 */
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/shared/ui-elements/table";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/shared/ui-elements/card";
import { Badge } from "@/components/shared/ui-elements/badge";
import { ClaimImagesCard } from "./parts/ClaimImagesCard";
import { PatentClaim } from "@/types/entity/PatentStructureTableTask";

interface PatentStructureData {
  patentNumber: string;
  title: string;
  claims: PatentClaim[];
  summary: string;
}

interface PatentStructureTableDisplayProps {
  data: PatentStructureData;
}

export const PatentStructureTableDisplay = ({
  data,
}: PatentStructureTableDisplayProps) => {
  return (
    <div className="w-full space-y-4">
      {/* ヘッダー情報 */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <span className="text-blue-600">📋</span>
            {data.title}
          </CardTitle>
          <CardDescription className="flex flex-col gap-1">
            <span className="font-medium">特許番号: {data.patentNumber}</span>
            {data.summary && (
              <span className="text-sm text-gray-600 mt-2">{data.summary}</span>
            )}
          </CardDescription>
        </CardHeader>
      </Card>

      {/* 請求項一覧 */}
      <div className="space-y-4">
        {data.claims.map((claim) => (
          <div key={claim.claimNumber} className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg flex items-center gap-2">
                  <Badge variant="secondary">請求項{claim.claimNumber}</Badge>
                  <span className="text-sm font-normal text-gray-600">
                    {claim.summary}
                  </span>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead className="w-24">構成要素</TableHead>
                      <TableHead>説明</TableHead>
                      <TableHead className="w-32">符号</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {claim.claimItems.map((item) => (
                      <TableRow key={item.itemNumber}>
                        <TableCell className="font-medium">
                          {item.itemNumber}
                        </TableCell>
                        <TableCell className="whitespace-pre-wrap">
                          {item.description}
                        </TableCell>
                        <TableCell>
                          {item.referenceNumbers.length > 0 ? (
                            <div className="flex flex-wrap gap-1">
                              {item.referenceNumbers.map((ref, idx) => (
                                <Badge
                                  key={idx}
                                  variant="outline"
                                  className="text-xs"
                                >
                                  {ref}
                                </Badge>
                              ))}
                            </div>
                          ) : (
                            <span className="text-gray-400">-</span>
                          )}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>

            {/* 請求項関連画像カード */}
            <ClaimImagesCard
              claimNumber={claim.claimNumber}
              patentNumber={data.patentNumber}
              allImages={[
                ...(claim.images || []),
                ...claim.claimItems.flatMap((item) => item.images || []),
              ]}
            />
          </div>
        ))}
      </div>

      {/* フッター: 請求項数 */}
      <div className="text-sm text-gray-500 text-center">
        全{data.claims.length}件の請求項
      </div>
    </div>
  );
};
