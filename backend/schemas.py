from pydantic import BaseModel, Field

class SiteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    target_ip: str = Field(min_length=1, max_length=128)
    upstream_url: str | None = None

class IngestPayload(BaseModel):
    src_ip: str = "0.0.0.0"
    dst_ip: str = "0.0.0.0"
    method: str = "GET"
    uri: str = "/"
    user_agent: str = ""
    req_length: int = 0

class IngestResponse(BaseModel):
    action: str
    score: float
    rate_limited: bool = False
    location: dict | None = None

class IpBanCreate(BaseModel):
    ip: str = Field(min_length=7, max_length=45)
    list: str = Field(pattern=r"^(blacklist|whitelist)$")
    reason: str | None = None

class IpBanResponse(BaseModel):
    id: str
    ip: str
    list: str
    reason: str | None = None
    created_by: str | None = None
    created_at: str
