from typing import Annotated, Literal, Union
from pydantic import Field
from backend.agent.schemas import StrictModel, Column

class ExcludeOutliers(StrictModel):
    kind: Literal['exclude_outliers']
    column: Column

class DropMissing(StrictModel):
    kind: Literal['drop_missing']
    columns: Annotated[list[Column], Field(min_length=1, max_length=64)]

class Deduplicate(StrictModel):
    kind: Literal['deduplicate']
    columns: Annotated[list[Column], Field(min_length=1, max_length=64)] | None = None

Transformation = Annotated[Union[ExcludeOutliers, DropMissing, Deduplicate], Field(discriminator='kind')]

class TransformationSpec(StrictModel):
    steps: Annotated[list[Transformation], Field(min_length=1, max_length=8)]
