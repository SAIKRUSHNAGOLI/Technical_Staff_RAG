/**
 * AI Agent統合API クライアント
 */

import { SERVER_URL } from "@/constants/env";
import { AIAgentType } from "@/types/enum/AIAgentType";
import { AgentOptions } from "@/types/req/message/SendMessageWithAgentReq";
import { SendMessageWithAgentRes } from "@/types/res/message/SendMessageWithAgentRes";
import { BaseApiCaller } from "@/apis/common/baseApi";
import { toast } from "sonner";

export class AgentApi extends BaseApiCaller {
  private constructor() {
    super();
  }

  /**
   * メッセージを送信し、指定したAI Agentで処理
   * @param params パラメータ
   * @returns Agent処理結果
   */
  static async sendMessageWithAgent(params: {
    threadId: string;
    userId: string;
    content: string;
    agentType: AIAgentType;
    agentOptions?: AgentOptions;
  }): Promise<SendMessageWithAgentRes> {
    try {
      const headers = await this.buildHeaders({
        "X-User-Id": params.userId,
      });

      const response = await fetch(
        `${SERVER_URL}/threads/${params.threadId}/messages`,
        {
          method: "POST",
          headers,
          body: JSON.stringify({
            content: params.content,
            agentType: params.agentType,
            agentOptions: params.agentOptions,
          }),
          ...this.getFetchOptions(),
        }
      );

      const resJson = await this.handleApiResponse<SendMessageWithAgentRes>(
        response
      );

      return resJson;
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "AI Agentでのメッセージ送信に失敗しました";
      toast.error(errorMessage);
      throw error;
    }
  }
}
