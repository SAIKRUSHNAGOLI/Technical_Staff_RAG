from app.enums.base_enum import BaseEnum

__all__ = [
    "SourceType",
]


class SourceType(BaseEnum):
    """
    データソースタイプ
    """

    LOCAL_PDF = "local_pdf"  # ローカルファイルシステム上のPDF
    GCS_PDF = "gcs_pdf"  # Google Cloud Storage上のPDF
    AZURE_BLOB_XML = "azure_blob_xml"  # Azure Blob Storage上のXML

    @classmethod
    def sa_enum_name(cls) -> str:
        return "sourcetype"
