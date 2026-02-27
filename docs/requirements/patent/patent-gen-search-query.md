# 特許の検索式作成 AI Agent 要件

## 特許の検索式作成の種類

1. J-PlatPat の検索式作成

2. Google Patents の検索式作成

## 機能要件

1. User は、UI 上で特許検索スレッドを作成する。

2. User は、スレッド内で特許の検索式作成タイプを選択する。

   - 特許の検索式作成タイプ: J-PlatPat or Google Patents

3. 検索式作成タイプを選択すると、チャットができるようになるので、User は発明内容を入力する。

4. System Server は、スレッドと特許検索タスクを作成する。

5. AI Agent Server は、特許の検索式を作成する AI Agent を起動する。

6. AI Agent Server の特許の検索式を作成 AI Agent は、特許の検索式を作成する。

7. AI Agent Server は、特許の検索式を System Server に送信する。

8. System Server は、特許の検索式をデータベースに保存する。

9. User は、特許の検索式を UI 上で確認できる。

   - 特許の検索式作成タイプ (J-PlatPat or Google Patents)に応じて、該当 Web サイトの URL も併せて表示する。

## AI エージェントに関して

- AI エージェントは、Semantic Kernel & Azure OpenAI を利用して、ChatAI を呼び出す。
- 参考: `ai-agent-server/api/routes/deep_research.py` の `azure_ai_chat_test()`
