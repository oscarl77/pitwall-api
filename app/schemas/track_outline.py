from pydantic import BaseModel, ConfigDict


class TrackOutlineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    circuit_key: int
    year: int
    session_key: int
    points: list[list[int]]