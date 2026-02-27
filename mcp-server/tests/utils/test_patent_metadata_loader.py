"""
PatentMetadataLoader のユニットテスト
"""

import tempfile
from pathlib import Path

import pytest

from app.utils import PatentMetadataLoader


class TestPatentMetadataLoader:
    """PatentMetadataLoader クラスのテスト"""

    @pytest.fixture
    def sample_csv_content(self):
        """サンプルCSVコンテンツ"""
        return """文献番号,出願番号,出願日,公知日,発明の名称,出願人/権利者,FI,公開番号,公告番号,登録番号,審判番号,その他,ステージ,イベント詳細,文献URL
特開2025-036041,特願2024-048472,2024/03/25,2025/03/14,感光性樹脂積層体及びその適用,長春人造樹脂廠股▲分▼有限公司,G03F7/004,特開2025-036041,,特許7759425,,,特許 有効,登録公報の発行,https://www.j-platpat.inpit.go.jp/c1801/PU/JP-2025-036041/11/ja
特開2025-026431,特願2024-165848,2024/10/10,2025/02/21,樹脂組成物,住友化学株式会社,C08L67/00,特開2025-026431,,,,,出願 審査中,,https://www.j-platpat.inpit.go.jp/c1801/PU/JP-2025-026431/11/ja
特許7748603,特願2023-114320,2023/07/12,2024/10/30,ポリエステル樹脂組成物,旭化成株式会社,C08L67/02,,,,,,特許 有効,登録公報の発行,https://www.j-platpat.inpit.go.jp/c1801/PU/JP-7748603/11/ja
"""

    @pytest.fixture
    def temp_csv_file(self, sample_csv_content):
        """一時CSVファイルを作成"""
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8-sig",
            suffix=".csv",
            delete=False,
        ) as f:
            f.write(sample_csv_content)
            temp_path = f.name

        yield temp_path

        # クリーンアップ
        Path(temp_path).unlink(missing_ok=True)

    def test_load_metadata_success(self, temp_csv_file):
        """CSVファイルの読み込みテスト（正常系）"""
        loader = PatentMetadataLoader(temp_csv_file)

        # 統計情報の確認
        stats = loader.get_stats()
        assert stats["total_records"] == 3
        assert stats["cached_patent_codes"] >= 3  # 公開番号と登録番号の両方でキャッシュされる場合

    def test_get_metadata_by_koukai_patent(self, temp_csv_file):
        """公開特許番号によるメタデータ取得テスト"""
        loader = PatentMetadataLoader(temp_csv_file)

        # JP2025036041A で検索
        metadata = loader.get_metadata("JP2025036041A")

        assert metadata is not None
        assert metadata["文献番号"] == "特開2025-036041"
        assert metadata["出願人/権利者"] == "長春人造樹脂廠股▲分▼有限公司"
        assert metadata["出願日"] == "2024/03/25"
        assert metadata["公知日"] == "2025/03/14"
        assert metadata["発明の名称"] == "感光性樹脂積層体及びその適用"

    def test_get_metadata_by_touroku_patent(self, temp_csv_file):
        """登録特許番号によるメタデータ取得テスト"""
        loader = PatentMetadataLoader(temp_csv_file)

        # JP7748603B2 で検索
        metadata = loader.get_metadata("JP7748603B2")

        assert metadata is not None
        assert metadata["文献番号"] == "特許7748603"
        assert metadata["出願人/権利者"] == "旭化成株式会社"
        assert metadata["発明の名称"] == "ポリエステル樹脂組成物"

    def test_get_metadata_not_found(self, temp_csv_file):
        """メタデータが見つからない場合のテスト"""
        loader = PatentMetadataLoader(temp_csv_file)

        # 存在しない特許番号で検索
        metadata = loader.get_metadata("JP9999999999A")

        assert metadata is None

    def test_parse_date_success(self, temp_csv_file):
        """日付パーステスト（正常系）"""
        loader = PatentMetadataLoader(temp_csv_file)

        # YYYY/MM/DD 形式をパース
        date_str = "2024/03/25"
        result = loader.parse_date(date_str)

        assert result == "2024-03-25T00:00:00Z"

    def test_parse_date_empty_string(self, temp_csv_file):
        """日付パーステスト（空文字列）"""
        loader = PatentMetadataLoader(temp_csv_file)

        result = loader.parse_date("")

        assert result is None

    def test_parse_date_invalid_format(self, temp_csv_file):
        """日付パーステスト（無効な形式）"""
        loader = PatentMetadataLoader(temp_csv_file)

        result = loader.parse_date("invalid-date")

        assert result is None

    def test_parse_date_none_input(self, temp_csv_file):
        """日付パーステスト（None入力）"""
        loader = PatentMetadataLoader(temp_csv_file)

        result = loader.parse_date(None)

        assert result is None

    def test_file_not_found(self):
        """CSVファイルが存在しない場合のテスト"""
        with pytest.raises(FileNotFoundError):
            PatentMetadataLoader("/non/existent/path.csv")

    def test_convert_to_patent_code_koukai(self, temp_csv_file):
        """日本語特許番号変換テスト（公開）"""
        loader = PatentMetadataLoader(temp_csv_file)

        patent_code = loader._convert_to_patent_code("特開2025-036041")

        assert patent_code == "JP2025036041A"

    def test_convert_to_patent_code_touroku(self, temp_csv_file):
        """日本語特許番号変換テスト（登録）"""
        loader = PatentMetadataLoader(temp_csv_file)

        patent_code = loader._convert_to_patent_code("特許7748603号")

        assert patent_code == "JP7748603B2"

    def test_convert_to_patent_code_empty(self, temp_csv_file):
        """日本語特許番号変換テスト（空文字列）"""
        loader = PatentMetadataLoader(temp_csv_file)

        patent_code = loader._convert_to_patent_code("")

        assert patent_code == ""

    def test_get_stats(self, temp_csv_file):
        """統計情報取得テスト"""
        loader = PatentMetadataLoader(temp_csv_file)

        stats = loader.get_stats()

        assert "csv_path" in stats
        assert "total_records" in stats
        assert "cached_patent_codes" in stats
        assert stats["csv_path"] == temp_csv_file
        assert stats["total_records"] == 3
        assert stats["cached_patent_codes"] >= 3

    def test_multiple_patent_codes_for_same_patent(self, temp_csv_file):
        """同一特許が複数の特許番号を持つ場合のテスト"""
        loader = PatentMetadataLoader(temp_csv_file)

        # 特開2025-036041 と 特許7759425 は同一特許
        # どちらの番号でも同じメタデータを取得できる
        metadata_koukai = loader.get_metadata("JP2025036041A")
        metadata_touroku = loader.get_metadata("JP7759425B2")

        # どちらもメタデータを取得できる
        assert metadata_koukai is not None
        assert metadata_touroku is not None

        # 同じ出願人
        assert (
            metadata_koukai["出願人/権利者"]
            == metadata_touroku["出願人/権利者"]
        )
