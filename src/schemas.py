from typing import Literal

from pydantic import BaseModel, Field, model_validator


class PageSchema(BaseModel):

    page_number: int = Field(ge=1)

    original_route: Literal[
        "NATIVE_TEXT",
        "OCR",
        "HYBRID",
        "REVIEW"
    ]

    engine: Literal[
        "native",
        "ocr",
        "hybrid",
        "review"
    ]

    status: Literal[
        "extracted",
        "blank_candidate",
        "needs_review",
        "empty_extraction",
        "pending",
        "missing",
        "failed"
    ]

    width: float | None = Field(default=None, gt=0)
    height: float | None = Field(default=None, gt=0)

    text: str
    native_text: str
    ocr_text: str

    character_count: int = Field(ge=0)
    word_count: int = Field(ge=0)

    blocks: list[dict]
    ocr_words: list[dict]
    image_regions: list[dict]

    average_confidence: float | None = Field(
        default=None,
        ge=0,
        le=100
    )

    error: str | None = None

    @model_validator(mode="after")
    def validate_page(self):

        if self.character_count != len(self.text):
            raise ValueError("Character count mismatch")

        if self.word_count != len(self.text.split()):
            raise ValueError("Word count mismatch")

        if self.status == "extracted" and not self.text.strip():
            raise ValueError("Extracted page has no text")

        if self.status == "blank_candidate" and self.text.strip():
            raise ValueError("Blank candidate contains text")

        return self


class DocumentSchema(BaseModel):

    schema_version: Literal["1.0"]

    document_id: str = Field(
        pattern=r"^[a-f0-9]{64}$"
    )

    file_name: str
    relative_path: str

    page_count: int = Field(ge=1)
    pages_with_text: int = Field(ge=0)

    full_text: str

    total_characters: int = Field(ge=0)
    total_words: int = Field(ge=0)

    pages: list[PageSchema]

    @model_validator(mode="after")
    def validate_document(self):

        if len(self.pages) != self.page_count:
            raise ValueError("Page count mismatch")

        expected = list(range(1, self.page_count + 1))

        actual = [
            page.page_number for page in self.pages
        ]

        if expected != actual:
            raise ValueError("Invalid page sequence")

        pages_with_text = sum(
            bool(page.text) for page in self.pages
        )

        if pages_with_text != self.pages_with_text:
            raise ValueError("Pages with text mismatch")

        expected_text = "\n\n".join(
            page.text
            for page in self.pages
            if page.text
        )

        if self.full_text != expected_text:
            raise ValueError("Full text mismatch")

        if self.total_characters != len(self.full_text):
            raise ValueError("Total characters mismatch")

        if self.total_words != len(self.full_text.split()):
            raise ValueError("Total words mismatch")

        return self