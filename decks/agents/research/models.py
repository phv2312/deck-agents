from pydantic import BaseModel, Field


class Benchmark(BaseModel):
    result: str = Field(description="The measured value, with its unit and what it measures.")
    conditions: str = Field(description="Dataset, hardware, baseline or settings.")
    quote: str = Field(description="The exact words of the source that give the number.")
    url: str


class Research(BaseModel):
    """What the researcher found about one topic."""

    title: str
    summary: str = Field(description="What the topic is, in at most 5 sentences.")
    background: str = Field(description="The problem and why it matters.")
    how_it_works: str
    highlights: list[str] = Field(description="Main points or contributions, each with a URL.")
    benchmarks: list[Benchmark] = Field(description="Empty when no source gives numbers.")
    limitations: list[str]
    uncertainties: list[str] = Field(description="Claims that you could not check.")
    sources: list[str] = Field(description="URL, publication date if known, and title.")
