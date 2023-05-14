from dataclasses import dataclass, field
from typing import TypedDict, List, Optional


@dataclass
class SyncConfig:
    # import path of subclass of bitrixapp.sync.base.BaseSync (or compatible)
    synchronizer: str
    # default installer will syncs all types of entities in this order
    order: int = 0
    # save raw json during sync
    save_raw: bool = False
    # save diff during sync
    save_diff: bool = False


@dataclass
class FieldTypeConfig:
    # {
    # 'USER_TYPE_ID': 'MY_TYPE',
    # 'HANDLER': 'url_name',
    # 'TITLE': settings.APPLICATION_NAME,
    # 'DESCRIPTION': settings.APPLICATION_NAME,
    # }
    field_type_info: dict


@dataclass
class FieldConfig:
    # bitrix entity like crm.deal
    entity: str
    # {
    # "FIELD_NAME": "MY_STRING",
    # "EDIT_FORM_LABEL": "Моя строка",
    # "LIST_COLUMN_LABEL": "Моя строка",
    # "USER_TYPE_ID": "string",
    # "XML_ID": "MY_STRING",
    # "SETTINGS": {"DEFAULT_VALUE": "Привет, мир!"}
    # }
    field_info: dict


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
    # import path of handler function (if empty, sync_entity will be used)
    handler: str = ''
    # bitrix entity like crm.deal (if empty, handler will be used)
    sync_entity: str = ''
    # webhook offline event type 
    offline: bool = False
    # для смарт-процессов
    entity_type_id: Optional[int] = None


@dataclass
class SignalConfig:
    name: str
    # import path of Signal
    signal: str
    # signal label to show in integration settings
    label: str


class SyncMapping(TypedDict, total=False):
    """
    Keys here are the names of bitrix entities (dots replaced with
    underscores) and must be lowercase
    """
    crm_requisite: SyncConfig
    crm_lead: SyncConfig
    crm_lead_userfield: SyncConfig
    crm_company: SyncConfig
    crm_company_userfield: SyncConfig
    crm_contact: SyncConfig
    crm_contact_userfield: SyncConfig
    crm_currency: SyncConfig
    crm_deal: SyncConfig
    crm_deal_userfield: SyncConfig
    crm_dealcategory: SyncConfig
    crm_measure: SyncConfig
    crm_product: SyncConfig
    crm_status: SyncConfig
    user: SyncConfig
    department: SyncConfig
    task: SyncConfig
    task_elapsed_item: SyncConfig
    crm_category: SyncConfig
    crm_quote: SyncConfig
    crm_quote_userfield: SyncConfig
    crm_type: SyncConfig
    crm_item: SyncConfig
    crm_item_field: SyncConfig
    crm_activity: SyncConfig
    crm_smart_invoice: SyncConfig
    crm_item_productrow: SyncConfig


@dataclass
class BitrixappConfig:
    installer: str = 'bitrixapp.installer.Installer'
    sync: SyncMapping = field(default_factory=SyncMapping)
    field_types: List[FieldTypeConfig] = field(default_factory=list)
    fields: List[FieldConfig] = field(default_factory=list)
    # TODO поддержка конфигураций карточек
    placements: List[PlacementConfig] = field(default_factory=list)
    webhooks: List[WebhookConfig] = field(default_factory=list)
    signals: List[SignalConfig] = field(default_factory=list)
    setup_integration_retry_attempts: int = 1
    setup_integration_retry_countdown: int = 60
