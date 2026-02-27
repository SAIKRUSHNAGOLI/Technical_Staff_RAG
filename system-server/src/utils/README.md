# Utils Directory

## 概要

このディレクトリには、アプリケーション全体で使用されるユーティリティ関数が配置されています。純粋関数として実装され、再利用可能な汎用的な関数を提供します。

## ユーティリティ関数の役割

- **純粋関数**: 同じ入力に対して常に同じ出力を返す
- **副作用なし**: 外部状態を変更しない
- **再利用可能**: 複数の場所で使用できる

## ディレクトリ構造

```bash
utils/
├── README.md         # このファイル
├── string.ts         # 文字列操作
├── date.ts           # 日付操作
├── validation.ts     # バリデーション
└── ...
```

## 主要ユーティリティファイル

### 1. string.ts - 文字列操作
```typescript
export const truncate = (text: string, maxLength: number): string => {
  if (text.length <= maxLength) return text;
  return text.slice(0, maxLength) + '...';
};

export const sanitize = (text: string): string => {
  return text.replace(/<[^>]*>/g, '');
};
```

### 2. date.ts - 日付操作
```typescript
export const formatDate = (date: Date): string => {
  return date.toISOString().split('T')[0];
};

export const addDays = (date: Date, days: number): Date => {
  const result = new Date(date);
  result.setDate(result.getDate() + days);
  return result;
};
```

### 3. validation.ts - バリデーション
```typescript
export const isValidEmail = (email: string): boolean => {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
};

export const isValidUuid = (uuid: string): boolean => {
  return /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(uuid);
};
```

## ベストプラクティス

### 1. 純粋関数
副作用を持たない純粋関数として実装:

```typescript
// ✅ Good: 純粋関数
export const add = (a: number, b: number): number => {
  return a + b;
};

// ❌ Bad: 副作用あり
let total = 0;
export const add = (a: number, b: number): number => {
  total += a + b;
  return total;
};
```

### 2. 型定義
引数と戻り値の型を明示的に定義:

```typescript
export const truncate = (
  text: string,
  maxLength: number = 100
): string => {
  // ...
};
```

### 3. テスト
ユーティリティ関数は単体テストを追加:

```typescript
import { describe, it, expect } from 'vitest';
import { truncate } from '@/utils/string';

describe('truncate', () => {
  it('should truncate long text', () => {
    const result = truncate('Long text here', 10);
    expect(result).toBe('Long text...');
  });
});
```

## 関連ドキュメント

- [ライブラリ](../libs/README.md)
- [サービス層](../services/README.md)
