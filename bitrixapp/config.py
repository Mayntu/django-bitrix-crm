from dataclasses import dataclass, field
from typing import TypedDict


@dataclass
class SyncConfig:
    # import path of subclass of bitrixapp.sync.base.BaseSync (or compatible)
    synchronizer: str


@dataclass
class PlacementConfig:
    # placement codename like CRM_CONTACT_DETAIL_TAB
    placement: str
    # url name that will be reversed and attached to integration.app_url
    handler: str
    # placement link text
    title: str


@dataclass
class WebhookConfig:
    # event name like onCrmDealAdd
    event: str
    # import path of handler function or of subclass of
    # bitrixapp.sync.base.BaseSync (or compatible)
    handler: str


class SyncMapping(TypedDict, total=False):
    """
    Attributes must be lowercase
    """
    company: SyncConfig
    contact: SyncConfig
    deal: SyncConfig


@dataclass
class BitrixappConfig:
    # str here is the name ob bitrix entity like deal
    sync: SyncMapping = field(default_factory=SyncMapping)
    placements: list[PlacementConfig] = field(default_factory=list)
    webhooks: list[WebhookConfig] = field(default_factory=list)
