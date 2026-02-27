/**
 * Web Sourcesサイドバーコンポーネント
 * Deep Researchで参照されたWeb Sourcesを表示する開閉可能なサイドバー
 */
import { useState } from "react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/shared/ui-elements/card";
import { Button } from "@/components/shared/ui-elements/button";
import { Badge } from "@/components/shared/ui-elements/badge";
import { ScrollArea } from "@/components/shared/ui-elements/scroll-area";
import {
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  Globe,
  FileText,
  Calendar,
  Star,
  Copy,
  Check,
} from "lucide-react";
import { toast } from "sonner";

export interface WebSource {
  url: string;
  title: string;
  description?: string;
  imageUrl?: string;
  relevanceScore?: number;
  accessedAt?: string;
  domain?: string;
  contentType?: string;
}

interface WebSourcesSidebarProps {
  webSources: WebSource[];
  isOpen: boolean;
  onToggle: () => void;
  className?: string;
}

export const WebSourcesSidebar = ({
  webSources,
  isOpen,
  onToggle,
  className = "",
}: WebSourcesSidebarProps) => {
  const [copiedUrl, setCopiedUrl] = useState<string | null>(null);

  // URLをクリップボードにコピー
  const copyToClipboard = async (url: string) => {
    try {
      await navigator.clipboard.writeText(url);
      setCopiedUrl(url);
      toast.success("URLをコピーしました");
      setTimeout(() => setCopiedUrl(null), 2000);
    } catch {
      toast.error("URLのコピーに失敗しました");
    }
  };

  // ドメインを抽出
  const extractDomain = (url: string): string => {
    try {
      return new URL(url).hostname;
    } catch {
      return url;
    }
  };

  // 関連度によるカラー
  const getRelevanceColor = (score?: number): string => {
    if (!score) return "bg-gray-100 text-gray-600";
    if (score >= 0.8) return "bg-green-100 text-green-800";
    if (score >= 0.6) return "bg-yellow-100 text-yellow-800";
    return "bg-red-100 text-red-800";
  };

  // 関連度によるスターの数
  const getRelevanceStars = (score?: number): number => {
    if (!score) return 0;
    return Math.round(score * 5);
  };

  // 重複を除去してソート
  const uniqueSources = webSources.filter(
    (source, index, self) =>
      index === self.findIndex((s) => s.url === source.url)
  );

  const sortedSources = uniqueSources.sort(
    (a, b) => (b.relevanceScore || 0) - (a.relevanceScore || 0)
  );

  return (
    <div
      className={`absolute top-0 right-0 h-full bg-white border-l border-gray-200 shadow-lg transition-all duration-300 ease-in-out z-40 ${
        isOpen ? "w-96" : "w-0"
      } ${className}`}
    >
      {/* トグルボタン */}
      <Button
        onClick={onToggle}
        variant="outline"
        size="sm"
        className={`absolute top-1/2 -left-10 transform -translate-y-1/2 rounded-l-md rounded-r-none border-r-0 bg-white hover:bg-gray-50 z-50`}
      >
        {isOpen ? (
          <ChevronRight className="h-4 w-4" />
        ) : (
          <ChevronLeft className="h-4 w-4" />
        )}
      </Button>

      {/* サイドバーコンテンツ */}
      <div
        className={`h-full flex flex-col transition-opacity duration-300 ${
          isOpen ? "opacity-100" : "opacity-0"
        }`}
      >
        {/* ヘッダー */}
        <div className="p-4 border-b border-gray-200 bg-gray-50">
          <div className="flex items-center gap-2">
            <Globe className="h-5 w-5 text-blue-600" />
            <h2 className="text-lg font-semibold text-gray-800">Web Sources</h2>
            <Badge variant="secondary" className="ml-auto">
              {sortedSources.length}
            </Badge>
          </div>
          <p className="text-sm text-gray-600 mt-1">
            Deep Researchで参照されたソース
          </p>
        </div>

        {/* コンテンツ */}
        <ScrollArea className="flex-1 p-4">
          {sortedSources.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <Globe className="h-12 w-12 mx-auto mb-4 text-gray-300" />
              <p className="text-lg font-medium">Web Sourcesなし</p>
              <p className="text-sm mt-1">
                Deep Researchを実行すると、参照されたソースがここに表示されます
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {sortedSources.map((source, index) => (
                <Card
                  key={`${source.url}-${index}`}
                  className="hover:shadow-md transition-shadow"
                >
                  <CardHeader className="pb-2">
                    <div className="flex items-start justify-between gap-2">
                      <CardTitle className="text-sm font-medium line-clamp-2 flex-1">
                        {source.title}
                      </CardTitle>
                      {source.relevanceScore && (
                        <div className="flex items-center gap-1 flex-shrink-0">
                          {[...Array(5)].map((_, i) => (
                            <Star
                              key={i}
                              className={`h-3 w-3 ${
                                i < getRelevanceStars(source.relevanceScore)
                                  ? "text-yellow-400 fill-current"
                                  : "text-gray-300"
                              }`}
                            />
                          ))}
                        </div>
                      )}
                    </div>
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <span className="truncate">
                        {extractDomain(source.url)}
                      </span>
                      {source.relevanceScore && (
                        <Badge
                          variant="secondary"
                          className={`text-xs ${getRelevanceColor(
                            source.relevanceScore
                          )}`}
                        >
                          {Math.round(source.relevanceScore * 100)}%
                        </Badge>
                      )}
                    </div>
                  </CardHeader>
                  <CardContent className="pt-0">
                    {source.description && (
                      <p className="text-sm text-gray-600 mb-3 line-clamp-3">
                        {source.description}
                      </p>
                    )}

                    {/* 画像がある場合 */}
                    {source.imageUrl && (
                      <div className="mb-3">
                        <img
                          src={source.imageUrl}
                          alt={source.title}
                          className="w-full h-20 object-cover rounded border"
                          onError={(e) => {
                            (e.target as HTMLImageElement).style.display =
                              "none";
                          }}
                        />
                      </div>
                    )}

                    {/* メタデータ */}
                    <div className="flex items-center gap-2 text-xs text-gray-500 mb-3">
                      {source.contentType && (
                        <div className="flex items-center gap-1">
                          <FileText className="h-3 w-3" />
                          <span>{source.contentType}</span>
                        </div>
                      )}
                      {source.accessedAt && (
                        <div className="flex items-center gap-1">
                          <Calendar className="h-3 w-3" />
                          <span>
                            {new Date(source.accessedAt).toLocaleDateString(
                              "ja-JP",
                              {
                                month: "short",
                                day: "numeric",
                                hour: "2-digit",
                                minute: "2-digit",
                              }
                            )}
                          </span>
                        </div>
                      )}
                    </div>

                    {/* アクションボタン */}
                    <div className="flex gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => window.open(source.url, "_blank")}
                        className="flex-1 text-xs"
                      >
                        <ExternalLink className="h-3 w-3 mr-1" />
                        開く
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => copyToClipboard(source.url)}
                        className="px-2"
                      >
                        {copiedUrl === source.url ? (
                          <Check className="h-3 w-3 text-green-600" />
                        ) : (
                          <Copy className="h-3 w-3" />
                        )}
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </ScrollArea>

        {/* フッター */}
        {sortedSources.length > 0 && (
          <div className="p-4 border-t border-gray-200 bg-gray-50">
            <div className="text-xs text-gray-500 text-center">
              {sortedSources.length}個のソースが見つかりました
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
