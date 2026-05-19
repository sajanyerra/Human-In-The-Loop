from pydantic import BaseModel, Field


class ChannelProviderStatus(BaseModel):
    provider: str
    enabled: bool
    configured: bool


class ChannelsStatusResponse(BaseModel):
    providers: list[ChannelProviderStatus]


class TestNotificationRequest(BaseModel):
    provider: str = Field(..., pattern="^(slack|teams|email)$")
    message: str = "Test notification from HITL Approval Layer"


class TestNotificationResponse(BaseModel):
    status: str
    error: str | None = None
