from pydantic import BaseModel


class FAQSearchResponse(BaseModel):
    answer: str
