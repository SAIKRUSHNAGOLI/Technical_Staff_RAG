/**
 * フロントエンドPDF生成ユーティリティ
 * jsPDF + html2canvas + markedを使用してMarkdownからPDFを生成
 */

import jsPDF from "jspdf";
import html2canvas from "html2canvas";
import { marked } from "marked";

export interface PDFGenerationOptions {
  title?: string;
  userRequest?: string;
  researchType?: string;
  metadata?: unknown;
  webSources?: Array<{
    url: string;
    title: string;
    description?: string;
    relevanceScore?: number;
  }>;
  fontSize?: number;
  margin?: number;
  pageFormat?: "a4" | "letter";
}

export interface WebSource {
  url: string;
  title: string;
  description?: string;
  relevanceScore?: number;
  domain?: string;
  contentType?: string;
}

/**
 * MarkdownをPDFに変換する（フロントエンド実装）
 * @param markdownContent Markdownコンテンツ
 * @param options PDF生成オプション
 * @returns PDFのBlob
 */
export const generatePDFFromMarkdown = async (
  markdownContent: string,
  options: PDFGenerationOptions = {}
): Promise<Blob> => {
  try {
    console.log("PDF生成開始:", {
      contentLength: markdownContent.length,
      options,
    });

    // デフォルトオプション
    const {
      title = "Deep Research Report",
      userRequest = "",
      researchType = "",
      metadata = {},
      webSources = [],
      fontSize = 12,
      margin = 20,
      pageFormat = "a4",
    } = options;

    // MarkdownをHTMLに変換
    const htmlContent = await marked(markdownContent, {
      breaks: true,
      gfm: true,
    });

    // PDF用のHTMLテンプレートを作成
    const fullHtml = createPDFTemplate(htmlContent, {
      title,
      userRequest,
      researchType,
      metadata,
      webSources,
      fontSize,
      margin,
    });

    // 一時的なHTMLコンテナを作成
    const tempContainer = document.createElement("div");
    tempContainer.innerHTML = fullHtml;
    tempContainer.style.position = "absolute";
    tempContainer.style.left = "-9999px";
    tempContainer.style.top = "-9999px";
    tempContainer.style.width = "210mm"; // A4幅
    tempContainer.style.backgroundColor = "white";
    tempContainer.style.padding = `${margin}px`;
    tempContainer.style.fontFamily = "Arial, sans-serif";
    tempContainer.style.fontSize = `${fontSize}px`;
    tempContainer.style.lineHeight = "1.6";
    tempContainer.style.color = "#333";

    document.body.appendChild(tempContainer);

    // 包括的なOKLCH色関数の除去処理
    const tempStyleId = await comprehensiveOklchFix(tempContainer);

    // ブラウザがスタイルを完全に適用するまで待機（複数回のreflow/repaintを待つ）
    await new Promise((resolve) => setTimeout(resolve, 300));

    // 強制的にreflowを発生させる
    void tempContainer.offsetHeight;

    // デバッグ: OKLCH色が残っていないか最終チェック
    const remainingOklchElements = Array.from(
      tempContainer.querySelectorAll("*")
    ).filter((el) => {
      const computedStyle = window.getComputedStyle(el);
      const allProps = Array.from(computedStyle);
      return allProps.some((prop) => {
        const value = computedStyle.getPropertyValue(prop);
        return value && value.includes("oklch");
      });
    });

    if (remainingOklchElements.length > 0) {
      console.warn(
        `警告: ${remainingOklchElements.length}個の要素にまだOKLCH色が残っています:`,
        remainingOklchElements
      );

      // 最後の手段: 残っている要素を再度処理
      remainingOklchElements.forEach((el) => {
        const element = el as HTMLElement;
        element.style.setProperty("color", "#1e293b", "important");
        element.style.setProperty(
          "background-color",
          "transparent",
          "important"
        );
        element.style.setProperty("background", "transparent", "important");
        element.style.setProperty("border-color", "#e2e8f0", "important");
        element.style.setProperty("box-shadow", "none", "important");
      });

      // さらに待機
      await new Promise((resolve) => setTimeout(resolve, 200));
    } else {
      console.log("✓ すべての要素からOKLCH色が除去されました");
    }

    try {
      // HTML2Canvasでキャンバスに変換
      const canvas = await html2canvas(tempContainer, {
        scale: 2, // 高解像度
        useCORS: true,
        allowTaint: true,
        backgroundColor: "#ffffff",
        width: tempContainer.scrollWidth,
        height: tempContainer.scrollHeight,
        logging: true, // デバッグのためにロギングを有効化
        onclone: (clonedDoc) => {
          // クローンされたドキュメントに対してもOKLCH色関数を除去
          const clonedContainer = clonedDoc.querySelector(
            ".pdf-container"
          ) as HTMLElement;
          if (clonedContainer) {
            console.log("クローンされたドキュメントのOKLCH色関数を除去中...");

            // すべての要素を取得
            const allElements = [
              clonedContainer,
              ...clonedContainer.querySelectorAll("*"),
            ] as HTMLElement[];

            // 各要素に対して徹底的にOKLCH色を除去
            allElements.forEach((element) => {
              try {
                // computedStyleを取得
                const computedStyle =
                  clonedDoc.defaultView?.getComputedStyle(element);

                if (computedStyle) {
                  // すべてのスタイルプロパティをチェック
                  const allStyleProperties = Array.from(computedStyle);

                  allStyleProperties.forEach((property) => {
                    try {
                      const value = computedStyle.getPropertyValue(property);

                      // OKLCH色関数を含む、またはvar()を含むプロパティを上書き
                      if (
                        value &&
                        (value.includes("oklch") ||
                          (value.includes("var(") &&
                            property.includes("color")))
                      ) {
                        // 色関連プロパティの場合
                        if (property.includes("background")) {
                          if (element === clonedContainer) {
                            element.style.setProperty(
                              property,
                              "#ffffff",
                              "important"
                            );
                          } else {
                            element.style.setProperty(
                              property,
                              "transparent",
                              "important"
                            );
                          }
                        } else if (
                          property.includes("border") ||
                          property.includes("outline")
                        ) {
                          element.style.setProperty(
                            property,
                            "#e2e8f0",
                            "important"
                          );
                        } else if (property.includes("color")) {
                          element.style.setProperty(
                            property,
                            "#1e293b",
                            "important"
                          );
                        } else if (property.includes("shadow")) {
                          element.style.setProperty(
                            property,
                            "none",
                            "important"
                          );
                        } else {
                          // その他の色プロパティは透明に
                          element.style.setProperty(
                            property,
                            "transparent",
                            "important"
                          );
                        }
                      }
                    } catch {
                      // プロパティ処理エラーは無視
                    }
                  });
                }

                // 追加の安全策として主要な色プロパティを明示的に設定
                const safeColorProperties = [
                  "color",
                  "background-color",
                  "background",
                  "border-color",
                  "border-top-color",
                  "border-right-color",
                  "border-bottom-color",
                  "border-left-color",
                  "outline-color",
                  "box-shadow",
                  "text-shadow",
                ];

                safeColorProperties.forEach((property) => {
                  if (property.includes("background")) {
                    if (element === clonedContainer) {
                      element.style.setProperty(
                        property,
                        "#ffffff",
                        "important"
                      );
                    } else {
                      element.style.setProperty(
                        property,
                        "transparent",
                        "important"
                      );
                    }
                  } else if (
                    property.includes("border") ||
                    property.includes("outline")
                  ) {
                    element.style.setProperty(property, "#e2e8f0", "important");
                  } else if (property.includes("shadow")) {
                    element.style.setProperty(property, "none", "important");
                  } else if (property.includes("color")) {
                    element.style.setProperty(property, "#1e293b", "important");
                  }
                });
              } catch (e) {
                console.warn("要素のスタイル処理中にエラー:", e);
              }
            });

            console.log("クローンされたドキュメントのOKLCH色関数除去完了");
          }
        },
      });

      // jsPDFでPDFを作成
      const pdf = new jsPDF({
        orientation: "portrait",
        unit: "mm",
        format: pageFormat,
      });

      // ページサイズを取得
      const pageWidth = pdf.internal.pageSize.getWidth();
      const pageHeight = pdf.internal.pageSize.getHeight();
      const marginMM = margin * 0.264583; // pxをmmに変換

      // キャンバスサイズを計算
      const canvasWidth = canvas.width;
      const canvasHeight = canvas.height;

      // PDF内での画像サイズを計算
      const imgWidth = pageWidth - marginMM * 2;
      const imgHeight = (canvasHeight * imgWidth) / canvasWidth;

      // ページ分割が必要かチェック
      const availableHeight = pageHeight - marginMM * 2;
      const yPosition = marginMM;

      if (imgHeight <= availableHeight) {
        // 1ページに収まる場合
        pdf.addImage(
          canvas.toDataURL("image/png"),
          "PNG",
          marginMM,
          yPosition,
          imgWidth,
          imgHeight
        );
      } else {
        // 複数ページに分割
        let remainingHeight = imgHeight;
        let sourceY = 0;

        while (remainingHeight > 0) {
          const currentPageHeight = Math.min(remainingHeight, availableHeight);
          const sourceHeight = (currentPageHeight * canvasHeight) / imgHeight;

          // 現在のページ用のキャンバスを作成
          const pageCanvas = document.createElement("canvas");
          const pageCtx = pageCanvas.getContext("2d");
          pageCanvas.width = canvasWidth;
          pageCanvas.height = sourceHeight;

          if (pageCtx) {
            pageCtx.drawImage(
              canvas,
              0,
              sourceY,
              canvasWidth,
              sourceHeight,
              0,
              0,
              canvasWidth,
              sourceHeight
            );

            pdf.addImage(
              pageCanvas.toDataURL("image/png"),
              "PNG",
              marginMM,
              marginMM,
              imgWidth,
              currentPageHeight
            );
          }

          remainingHeight -= currentPageHeight;
          sourceY += sourceHeight;

          if (remainingHeight > 0) {
            pdf.addPage();
          }
        }
      }

      // Web検索ソース情報を追加（別ページ）
      if (webSources.length > 0) {
        pdf.addPage();
        addWebSourcesPage(pdf, webSources, { marginMM, fontSize });
      }

      console.log("PDF生成完了");
      return pdf.output("blob");
    } finally {
      // 一時的なコンテナとスタイルを削除
      cleanupPdfGeneration(tempStyleId);
      document.body.removeChild(tempContainer);
    }
  } catch (error) {
    console.error("PDF生成エラー:", error);
    throw new Error(
      `PDF生成に失敗しました: ${
        error instanceof Error ? error.message : "Unknown error"
      }`
    );
  }
};

/**
 * PDF用のHTMLテンプレートを作成
 */
const createPDFTemplate = (
  htmlContent: string,
  options: PDFGenerationOptions & { fontSize: number; margin: number }
): string => {
  const { title, userRequest, researchType, metadata, fontSize } = options;

  const timestamp = new Date().toLocaleString("ja-JP", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });

  return `
    <div style="font-family: Arial, sans-serif; font-size: ${fontSize}px; line-height: 1.6; color: #333;">
      <!-- ヘッダー -->
      <div style="text-align: center; margin-bottom: 30px; padding-bottom: 20px; border-bottom: 2px solid #333;">
        <h1 style="font-size: ${
          fontSize + 8
        }px; margin: 0 0 10px 0; color: #2563eb;">
          ${title}
        </h1>
        <div style="font-size: ${fontSize - 2}px; color: #666;">
          生成日時: ${timestamp}
        </div>
        ${
          userRequest
            ? `
          <div style="font-size: ${
            fontSize - 1
          }px; margin-top: 10px; color: #444;">
            <strong>調査要求:</strong> ${userRequest}
          </div>
        `
            : ""
        }
        ${
          researchType
            ? `
          <div style="font-size: ${
            fontSize - 1
          }px; margin-top: 5px; color: #444;">
            <strong>調査種別:</strong> ${researchType}
          </div>
        `
            : ""
        }
      </div>

      <!-- メインコンテンツ -->
      <div style="font-size: ${fontSize}px;">
        ${htmlContent}
      </div>

      <!-- フッター情報 -->
      <div style="margin-top: 40px; padding-top: 20px; border-top: 1px solid #ccc; font-size: ${
        fontSize - 2
      }px; color: #666;">
        <div>
          <strong>調査深度:</strong> Deep Research（包括的調査）
        </div>
        ${
          (metadata as Record<string, unknown> | undefined)?.processing_time
            ? `
          <div>
            <strong>処理時間:</strong> ${(metadata as Record<string, unknown>).processing_time}
          </div>
        `
            : ""
        }
        ${
          (metadata as Record<string, unknown> | undefined)?.confidence_score
            ? `
          <div>
            <strong>信頼性スコア:</strong> ${(
              Number((metadata as Record<string, unknown>).confidence_score) * 100
            ).toFixed(1)}%
          </div>
        `
            : ""
        }
      </div>
    </div>
  `;
};

/**
 * Web検索ソース情報ページを追加
 */
const addWebSourcesPage = (
  pdf: jsPDF,
  webSources: WebSource[],
  options: { marginMM: number; fontSize: number }
): void => {
  const { marginMM, fontSize } = options;
  const pageWidth = pdf.internal.pageSize.getWidth();
  let yPosition = marginMM + 10;

  // タイトル
  pdf.setFontSize(fontSize + 4);
  pdf.setTextColor(37, 99, 235); // blue-600
  pdf.text("参考Web検索ソース", marginMM, yPosition);
  yPosition += 15;

  // ソース一覧
  pdf.setFontSize(fontSize - 1);
  pdf.setTextColor(51, 51, 51); // gray-800

  webSources.slice(0, 20).forEach((source, index) => {
    if (yPosition > 250) {
      // ページ下部に近づいたら新しいページ
      pdf.addPage();
      yPosition = marginMM + 10;
    }

    // ソース番号とタイトル
    pdf.setTextColor(37, 99, 235);
    const sourceNumber = `${index + 1}. `;
    pdf.text(sourceNumber, marginMM, yPosition);

    const titleX = marginMM + pdf.getTextWidth(sourceNumber);
    const maxTitleWidth = pageWidth - titleX - marginMM;
    const titleLines = pdf.splitTextToSize(source.title, maxTitleWidth);
    pdf.text(titleLines, titleX, yPosition);
    yPosition += titleLines.length * 5;

    // URL
    pdf.setTextColor(102, 102, 102);
    pdf.setFontSize(fontSize - 2);
    const urlLines = pdf.splitTextToSize(source.url, pageWidth - marginMM * 2);
    pdf.text(urlLines, marginMM + 5, yPosition);
    yPosition += urlLines.length * 4;

    // 説明
    if (source.description) {
      pdf.setTextColor(68, 68, 68);
      const descLines = pdf.splitTextToSize(
        source.description.slice(0, 200) +
          (source.description.length > 200 ? "..." : ""),
        pageWidth - marginMM * 2
      );
      pdf.text(descLines, marginMM + 5, yPosition);
      yPosition += descLines.length * 4;
    }

    // 関連性スコア
    if (source.relevanceScore !== undefined) {
      pdf.setTextColor(102, 102, 102);
      pdf.text(
        `関連性: ${(source.relevanceScore * 100).toFixed(0)}%`,
        marginMM + 5,
        yPosition
      );
      yPosition += 4;
    }

    yPosition += 8; // ソース間のスペース
    pdf.setFontSize(fontSize - 1);
  });
};

/**
 * HTML要素からPDFを生成する（デバッグ用）
 */
export const generatePDFFromElement = async (
  element: HTMLElement
): Promise<Blob> => {
  try {
    const canvas = await html2canvas(element, {
      scale: 2,
      useCORS: true,
      allowTaint: true,
      backgroundColor: "#ffffff",
    });

    const pdf = new jsPDF({
      orientation: "portrait",
      unit: "mm",
      format: "a4",
    });

    const pageWidth = pdf.internal.pageSize.getWidth();
    const pageHeight = pdf.internal.pageSize.getHeight();
    const margin = 10;

    const imgWidth = pageWidth - margin * 2;
    const imgHeight = (canvas.height * imgWidth) / canvas.width;

    pdf.addImage(
      canvas.toDataURL("image/png"),
      "PNG",
      margin,
      margin,
      imgWidth,
      Math.min(imgHeight, pageHeight - margin * 2)
    );

    return pdf.output("blob");
  } catch (error) {
    console.error("Element to PDF conversion failed:", error);
    throw error;
  }
};

/**
 * PDFファイルをダウンロードする
 */
export const downloadPDFBlob = (
  blob: Blob,
  filename: string = "document.pdf"
): void => {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.style.display = "none";

  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);

  // メモリリークを防ぐためにURLを解放
  setTimeout(() => URL.revokeObjectURL(url), 100);
};

/**
 * 包括的なOKLCH色関数の除去処理
 * グローバルDOMへの影響を最小限にするため、コンテナスコープ内でのみ処理
 */
const comprehensiveOklchFix = async (
  container: HTMLElement
): Promise<string> => {
  try {
    console.log("包括的なOKLCH色関数の除去を開始");

    // 1. コンテナスコープのCSS変数の上書き（グローバルには影響しない）
    const styleId = await overrideContainerCssVariables(container);

    // 2. 個別要素の処理
    await processElements(container);

    // 3. 強制的な色の上書き（コンテナ内のみ）
    await forceColorOverride(container);

    console.log("包括的なOKLCH色関数の除去が完了");

    return styleId;
  } catch (error) {
    console.warn("OKLCH色関数の除去中にエラーが発生:", error);
    return "";
  }
};

/**
 * コンテナスコープのCSS変数の上書き（グローバルには影響しない）
 * 一時的なスタイルシートを作成してコンテナ内のすべての要素に適用
 */
const overrideContainerCssVariables = async (
  container: HTMLElement
): Promise<string> => {
  // ユニークなIDを生成
  const containerId = `pdf-container-${Date.now()}`;
  container.id = containerId;

  // 一時的なスタイル要素を作成
  const style = document.createElement("style");
  style.id = `pdf-style-${containerId}`;
  style.textContent = `
    #${containerId} {
      --background: #ffffff !important;
      --foreground: #1e293b !important;
      --card: #ffffff !important;
      --card-foreground: #1e293b !important;
      --popover: #ffffff !important;
      --popover-foreground: #1e293b !important;
      --primary: #334155 !important;
      --primary-foreground: #f8fafc !important;
      --secondary: #f1f5f9 !important;
      --secondary-foreground: #334155 !important;
      --muted: #f1f5f9 !important;
      --muted-foreground: #64748b !important;
      --accent: #f1f5f9 !important;
      --accent-foreground: #334155 !important;
      --destructive: #dc2626 !important;
      --border: #e2e8f0 !important;
      --input: #e2e8f0 !important;
      --ring: #94a3b8 !important;
      --chart-1: #f59e0b !important;
      --chart-2: #10b981 !important;
      --chart-3: #3b82f6 !important;
      --chart-4: #84cc16 !important;
      --chart-5: #eab308 !important;
      --sidebar: #f8fafc !important;
      --sidebar-foreground: #1e293b !important;
      --sidebar-primary: #334155 !important;
      --sidebar-primary-foreground: #f8fafc !important;
      --sidebar-accent: #f1f5f9 !important;
      --sidebar-accent-foreground: #334155 !important;
      --sidebar-border: #e2e8f0 !important;
      --sidebar-ring: #94a3b8 !important;
    }

    /* すべての要素に対して強制的に安全な色を適用 */
    #${containerId},
    #${containerId} * {
      color: #1e293b !important;
      border-color: #e2e8f0 !important;
      box-shadow: none !important;
      text-shadow: none !important;
      outline-color: #94a3b8 !important;
    }

    #${containerId} {
      background-color: #ffffff !important;
    }

    #${containerId} * {
      background-color: transparent !important;
    }

    #${containerId} h1,
    #${containerId} h2,
    #${containerId} h3,
    #${containerId} h4,
    #${containerId} h5,
    #${containerId} h6 {
      color: #334155 !important;
    }

    #${containerId} a {
      color: #3b82f6 !important;
    }

    #${containerId} code,
    #${containerId} pre {
      background-color: #f1f5f9 !important;
      color: #1e293b !important;
    }
  `;

  // スタイルをドキュメントヘッドに追加
  document.head.appendChild(style);

  // スタイルIDを返す（クリーンアップ用）
  return style.id;
};

/**
 * 個別要素の処理
 */
const processElements = async (container: HTMLElement): Promise<void> => {
  const allElements = [
    container,
    ...container.querySelectorAll("*"),
  ] as HTMLElement[];

  allElements.forEach((element) => {
    try {
      // インラインスタイルの処理
      if (element.style.cssText) {
        let cssText = element.style.cssText;
        // OKLCH色関数を含む場合は該当プロパティを削除
        cssText = cssText.replace(/[^;]*oklch[^;]*;?/gi, "");
        // var()関数を含む色プロパティも削除（CSS変数がOKLCHを参照している可能性）
        cssText = cssText.replace(
          /(?:color|background|border)[^;]*var\([^)]*\)[^;]*;?/gi,
          ""
        );
        element.style.cssText = cssText;
      }

      // 計算されたスタイルの徹底チェック
      const computedStyle = window.getComputedStyle(element);

      // すべてのスタイルプロパティをチェック
      const allStyleProperties = Array.from(computedStyle);

      allStyleProperties.forEach((property) => {
        try {
          const value = computedStyle.getPropertyValue(property);

          // OKLCH色関数またはvar()関数を含むプロパティを上書き
          if (
            value &&
            (value.includes("oklch") ||
              (value.includes("var(") && property.includes("color")))
          ) {
            // 色関連プロパティの場合
            if (property.includes("background")) {
              if (element === container) {
                element.style.setProperty(property, "#ffffff", "important");
              } else {
                element.style.setProperty(property, "transparent", "important");
              }
            } else if (
              property.includes("border") ||
              property.includes("outline")
            ) {
              element.style.setProperty(property, "#e2e8f0", "important");
            } else if (property.includes("color")) {
              element.style.setProperty(property, "#1e293b", "important");
            } else if (property.includes("shadow")) {
              element.style.setProperty(property, "none", "important");
            }
          }
        } catch {
          // プロパティ処理エラーは無視
        }
      });
    } catch (e) {
      console.warn("要素の処理中にエラー:", e);
    }
  });
};

/**
 * 強制的な色の上書き（コンテナ内のみ、グローバルに影響しない）
 */
const forceColorOverride = async (container: HTMLElement): Promise<void> => {
  // コンテナにクラスを追加して識別しやすくする
  container.classList.add("pdf-container");

  // コンテナとその子要素すべてに直接スタイルを適用
  const allElements = [
    container,
    ...container.querySelectorAll("*"),
  ] as HTMLElement[];

  allElements.forEach((element) => {
    // すべての色関連プロパティを強制的に安全な色に設定
    const allColorProperties = [
      "color",
      "background-color",
      "border-color",
      "border-top-color",
      "border-right-color",
      "border-bottom-color",
      "border-left-color",
      "outline-color",
      "box-shadow",
      "text-shadow",
      "fill",
      "stroke",
    ];

    allColorProperties.forEach((property) => {
      if (property.includes("shadow")) {
        element.style.setProperty(property, "none", "important");
      } else if (property.includes("background")) {
        if (element === container) {
          element.style.setProperty(property, "#ffffff", "important");
        } else {
          element.style.setProperty(property, "transparent", "important");
        }
      } else if (property.includes("border") || property.includes("outline")) {
        element.style.setProperty(property, "#e2e8f0", "important");
      } else {
        element.style.setProperty(property, "#1e293b", "important");
      }
    });

    // 見出し要素
    if (element.tagName.match(/^H[1-6]$/)) {
      element.style.setProperty("color", "#334155", "important");
    }

    // リンク要素
    if (element.tagName === "A") {
      element.style.setProperty("color", "#3b82f6", "important");
    }

    // コード要素
    if (element.tagName === "CODE" || element.tagName === "PRE") {
      element.style.setProperty("background-color", "#f1f5f9", "important");
      element.style.setProperty("color", "#1e293b", "important");
    }
  });
};

/**
 * PDF生成後のクリーンアップ
 * 一時的なスタイル要素を削除
 */
const cleanupPdfGeneration = (styleId: string): void => {
  try {
    if (styleId) {
      const styleElement = document.getElementById(styleId);
      if (styleElement) {
        styleElement.remove();
        console.log(`一時的なスタイル要素 ${styleId} を削除しました`);
      }
    }
    console.log("PDF生成用のクリーンアップ完了");
  } catch (error) {
    console.warn("クリーンアップ中にエラーが発生しました:", error);
  }
};
