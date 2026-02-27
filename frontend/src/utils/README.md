# Utils Directory

## 概要

このディレクトリには、アプリケーション全体で使用されるユーティリティ関数（ヘルパー関数）が配置されています。再利用可能な汎用的な関数を提供し、コードの重複を避けます。

## ユーティリティ関数とは

特定の機能やロジックを実行する純粋関数で、以下の特徴を持ちます:

- **純粋関数**: 同じ入力に対して常に同じ出力を返す
- **副作用なし**: 外部状態を変更しない
- **再利用可能**: 複数の場所で使用できる
- **テスト可能**: 単体テストが容易

## ディレクトリ構造

```bash
utils/
├── README.md              # このファイル
├── dateUtils.ts           # 日付操作関数
├── stringUtils.ts         # 文字列操作関数
├── validationUtils.ts     # バリデーション関数
├── formatUtils.ts         # フォーマット関数
├── fileUtils.ts           # ファイル操作関数
└── apiUtils.ts            # API 関連ユーティリティ
```

## 主要ユーティリティファイル

### 1. dateUtils.ts - 日付操作
日付のフォーマット、計算などを提供します。

**機能**:
- 日付フォーマット
- 日付の差分計算
- 相対時間表示（例: "2 hours ago"）
- タイムゾーン変換

**使用例**:
```typescript
import { formatDate, getRelativeTime } from '@/utils/dateUtils';

const formattedDate = formatDate(new Date(), 'YYYY-MM-DD');
// => "2025-10-24"

const relativeTime = getRelativeTime(new Date(Date.now() - 3600000));
// => "1 hour ago"
```

---

### 2. stringUtils.ts - 文字列操作
文字列の整形、変換などを提供します。

**機能**:
- 文字列の切り詰め
- ケース変換（camelCase, snake_case, kebab-case）
- テキストのサニタイズ
- URL エンコード/デコード

**使用例**:
```typescript
import { truncate, toCamelCase, sanitizeHtml } from '@/utils/stringUtils';

const truncated = truncate('Long text here', 10);
// => "Long text..."

const camelCase = toCamelCase('hello_world');
// => "helloWorld"

const sanitized = sanitizeHtml('<script>alert("XSS")</script>');
// => ""
```

---

### 3. validationUtils.ts - バリデーション
入力値の検証を行います。

**機能**:
- メールアドレス検証
- パスワード強度チェック
- URL 検証
- 数値範囲チェック

**使用例**:
```typescript
import {
  isValidEmail,
  isStrongPassword,
  isValidUrl,
} from '@/utils/validationUtils';

const isValid = isValidEmail('user@example.com');
// => true

const isStrong = isStrongPassword('P@ssw0rd123');
// => true

const isUrl = isValidUrl('https://example.com');
// => true
```

---

### 4. formatUtils.ts - フォーマット
データの表示形式を整えます。

**機能**:
- 数値フォーマット（カンマ区切り、通貨表示）
- ファイルサイズフォーマット
- パーセンテージ表示
- 電話番号フォーマット

**使用例**:
```typescript
import {
  formatNumber,
  formatFileSize,
  formatPercentage,
} from '@/utils/formatUtils';

const formatted = formatNumber(1234567);
// => "1,234,567"

const fileSize = formatFileSize(1024 * 1024 * 5);
// => "5 MB"

const percentage = formatPercentage(0.753);
// => "75.3%"
```

---

### 5. fileUtils.ts - ファイル操作
ファイルの読み込み、変換などを提供します。

**機能**:
- ファイルを Base64 に変換
- ファイルサイズの取得
- ファイル拡張子の取得
- 画像のリサイズ

**使用例**:
```typescript
import {
  fileToBase64,
  getFileExtension,
  resizeImage,
} from '@/utils/fileUtils';

const base64 = await fileToBase64(file);
// => "data:image/png;base64,iVBORw0KG..."

const extension = getFileExtension('document.pdf');
// => "pdf"

const resized = await resizeImage(imageFile, 800, 600);
// => Blob
```

---

### 6. apiUtils.ts - API 関連
API 呼び出しに関するヘルパー関数を提供します。

**機能**:
- JWT トークンのデコード
- Authorization ヘッダーの生成
- クエリパラメータの構築
- エラーレスポンスの処理

**使用例**:
```typescript
import {
  decodeJwt,
  buildQueryString,
  handleApiError,
} from '@/utils/apiUtils';

const payload = decodeJwt(token);
// => { userId: "123", exp: 1234567890 }

const queryString = buildQueryString({ page: 1, limit: 10 });
// => "?page=1&limit=10"

try {
  await apiCall();
} catch (error) {
  const message = handleApiError(error);
  // => "Network error occurred"
}
```

## ユーティリティ関数の作成ルール

### 1. 純粋関数にする
副作用を持たない純粋関数として実装:

```typescript
// ✅ Good: 純粋関数
export const add = (a: number, b: number): number => {
  return a + b;
};

// ❌ Bad: 副作用あり
let total = 0;
export const add = (a: number, b: number): number => {
  total += a + b; // 外部状態を変更
  return total;
};
```

### 2. 型定義を明示する
引数と戻り値の型を明示的に定義:

```typescript
export const formatDate = (
  date: Date,
  format: string = 'YYYY-MM-DD'
): string => {
  // ...
};
```

### 3. デフォルト引数を活用
オプショナルな引数にはデフォルト値を設定:

```typescript
export const truncate = (
  text: string,
  maxLength: number = 100,
  suffix: string = '...'
): string => {
  if (text.length <= maxLength) return text;
  return text.slice(0, maxLength) + suffix;
};
```

### 4. JSDoc コメントを追加
関数の用途、引数、戻り値を説明:

```typescript
/**
 * 日付を指定したフォーマットで文字列に変換します
 * @param date - 変換する日付
 * @param format - フォーマット文字列（例: "YYYY-MM-DD"）
 * @returns フォーマットされた日付文字列
 */
export const formatDate = (date: Date, format: string): string => {
  // ...
};
```

### 5. エラーハンドリング
エラーケースを適切にハンドリング:

```typescript
export const fileToBase64 = (file: File): Promise<string> => {
  return new Promise((resolve, reject) => {
    if (!file) {
      reject(new Error('File is required'));
      return;
    }

    const reader = new FileReader();
    reader.onload = () => resolve(reader.result as string);
    reader.onerror = () => reject(new Error('Failed to read file'));
    reader.readAsDataURL(file);
  });
};
```

## ベストプラクティス

### 1. 関数は小さく保つ
1 つの関数は 1 つの責務のみを持つ:

```typescript
// ✅ Good: 単一責務
export const formatDate = (date: Date): string => {
  return date.toISOString().split('T')[0];
};

export const formatTime = (date: Date): string => {
  return date.toTimeString().split(' ')[0];
};

// ❌ Bad: 複数の責務
export const formatDateTime = (date: Date, type: 'date' | 'time'): string => {
  if (type === 'date') {
    return date.toISOString().split('T')[0];
  } else {
    return date.toTimeString().split(' ')[0];
  }
};
```

### 2. 命名規則
関数名は動詞で始め、何をするかを明確にする:

- `formatDate` - 日付をフォーマット
- `validateEmail` - メールアドレスを検証
- `calculateTotal` - 合計を計算
- `isValidUrl` - URL が有効かどうかを判定

### 3. 再利用性を重視
汎用的な関数として設計し、特定のコンポーネントに依存しない:

```typescript
// ✅ Good: 汎用的
export const truncate = (text: string, maxLength: number): string => {
  // ...
};

// ❌ Bad: コンポーネントに依存
export const truncateThreadTitle = (thread: Thread): string => {
  // Thread エンティティに依存
};
```

### 4. テストの容易さ
純粋関数として実装することで、単体テストが容易になる:

```typescript
// utils/stringUtils.test.ts
import { truncate } from '@/utils/stringUtils';

describe('truncate', () => {
  it('should truncate long text', () => {
    const result = truncate('Long text here', 10);
    expect(result).toBe('Long text...');
  });

  it('should not truncate short text', () => {
    const result = truncate('Short', 10);
    expect(result).toBe('Short');
  });
});
```

## 新しいユーティリティ関数の追加手順

1. **ファイル選択**: 既存のファイルに追加するか、新しいファイルを作成
2. **関数定義**: 純粋関数として実装
3. **型定義**: 引数と戻り値の型を明示
4. **JSDoc コメント**: 関数の説明を追加
5. **エクスポート**: `export const xxx = () => { ... }`
6. **テスト**: 単体テストを追加（推奨）

## 関連ドキュメント

- [カスタム Hooks](../hooks/README.md) - ロジックの再利用（Hooks の場合）
- [型定義](../types/README.md)
- [バリデーションスキーマ](../form-schemas/README.md)
