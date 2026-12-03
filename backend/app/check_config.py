"""Configuration de sondes sans URL, shell, DNS ni secret libre."""

import ipaddress
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Check(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    name: str = Field(pattern=r"^[a-z][a-z0-9-]{0,31}$")
    kind: Literal["http", "tcp", "service.status"]
    host: str = Field(default="", max_length=45)
    port: int = Field(default=80, ge=1, le=65535)
    path: str = Field(default="/", pattern=r"^/[A-Za-z0-9/_-]{0,127}$")
    expected_status: int = Field(default=200, ge=200, le=599)
    service: str = Field(default="", pattern=r"^[A-Za-z0-9-]{0,64}$")

    @model_validator(mode="after")
    def closed_target(self) -> "Check":
        if self.kind == "service.status":
            if self.host or not self.service:
                raise ValueError("Service seul requis")
        else:
            address = ipaddress.ip_address(self.host)
            networks = (
                "10.0.0.0/8",
                "172.16.0.0/12",
                "192.168.0.0/16",
                "127.0.0.0/8",
                "::1/128",
                "fc00::/7",
            )
            if self.service or not any(address in ipaddress.ip_network(n) for n in networks):
                raise ValueError("IP littérale LAN/loopback uniquement")
        return self
