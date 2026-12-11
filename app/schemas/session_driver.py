from pydantic import BaseModel, ConfigDict


class SessionDriverBase(BaseModel):
    session_key: int
    meeting_key: int | None = None
    driver_number: int
    name_acronym: str | None = None
    broadcast_name: str | None = None
    full_name: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    team_name: str | None = None
    team_colour: str | None = None
    headshot_url: str | None = None


class SessionDriverIngest(SessionDriverBase):
    """Schema for validating/normalizing incoming driver records from OpenF1."""

    model_config = ConfigDict(extra="ignore")


class SessionDriverRead(SessionDriverBase):
    """Schema for returning session driver metadata."""

    id: int

    model_config = ConfigDict(from_attributes=True)
