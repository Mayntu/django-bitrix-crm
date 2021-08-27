from dataclasses import dataclass, field
from typing import List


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


@dataclass
class BitrixappConfig:
    sync: List[SyncConfig] = field(default_factory=list)
    placements: List[PlacementConfig] = field(default_factory=list)
    webhooks: List[WebhookConfig] = field(default_factory=list)
