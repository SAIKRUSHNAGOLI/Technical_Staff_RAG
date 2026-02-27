/**
 * 仮メッセージIDを生成する
 * 楽観的更新で使用し、サーバーから正式なIDが返ってくるまでの一時的なIDとして使用
 */
export const generateTempMessageId = (): string => {
  return `temp-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
};
