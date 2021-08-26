from dataclasses import dataclass


@dataclass
class PlacementData:
    # placement codename like CRM_CONTACT_DETAIL_TAB
    placement: str
    # url name that will be reversed and attached to integration.app_url
    handler: str
    # placement link text
    title: str
