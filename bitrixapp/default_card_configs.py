CRM_COMPANY_DEFAULT_CARD = [
    {
        'name': 'main',
        'title': 'О компании',
        'type': 'section',
        'elements': [
            {'name': 'TITLE', 'optionFlags': '0'},
            {'name': 'LOGO', 'optionFlags': '0'},
            {'name': 'COMPANY_TYPE', 'optionFlags': '0'},
            {'name': 'INDUSTRY', 'optionFlags': '0'},
            {'name': 'REVENUE_WITH_CURRENCY', 'optionFlags': '0'},
            {'name': 'PHONE', 'optionFlags': '0', 'options': {'defaultCountry': 'RU'}},
            {'name': 'EMAIL', 'optionFlags': '0'},
            {'name': 'WEB', 'optionFlags': '0'},
            {'name': 'IM', 'optionFlags': '0'},
            {'name': 'CONTACT', 'optionFlags': '0', 'options': {'defaultCountry': 'RU'}},
            {'name': 'ADDRESS', 'optionFlags': '0'},
            {'name': 'REQUISITES', 'optionFlags': '0'},
        ]
    }, {
        'name': 'additional',
        'title': 'Дополнительно',
        'type': 'section',
        'elements': [
            {'name': 'EMPLOYEES', 'optionFlags': '0'},
            {'name': 'OPENED', 'optionFlags': '0'},
            {'name': 'ASSIGNED_BY_ID', 'optionFlags': '0'},
            {'name': 'COMMENTS', 'optionFlags': '0'},
            {'name': 'UTM', 'optionFlags': '0'},
        ]
    }
]

CRM_CONTACT_DEFAULT_CARD = [
    {
        'name': 'main',
        'title': 'О контакте',
        'type': 'section',
        'elements': [
            {'name': 'HONORIFIC', 'optionFlags': '0'},
            {'name': 'LAST_NAME', 'optionFlags': '0'},
            {'name': 'NAME', 'optionFlags': '0'},
            {'name': 'SECOND_NAME', 'optionFlags': '0'},
            {'name': 'PHOTO', 'optionFlags': '0'},
            {'name': 'BIRTHDATE', 'optionFlags': '0'},
            {'name': 'POST', 'optionFlags': '0'},
            {'name': 'PHONE', 'optionFlags': '0', 'options': {'defaultCountry': 'RU'}},
            {'name': 'EMAIL', 'optionFlags': '0'},
            {'name': 'WEB', 'optionFlags': '0'},
            {'name': 'IM', 'optionFlags': '0'},
            {'name': 'COMPANY', 'optionFlags': '0', 'options': {'defaultCountry': 'RU'}},
            {'name': 'ADDRESS', 'optionFlags': '0'},
            {'name': 'REQUISITES', 'optionFlags': '0'},
        ]
    }, {
        'name': 'additional',
        'title': 'Дополнительно',
        'type': 'section',
        'elements': [
            {'name': 'TYPE_ID', 'optionFlags': '0'},
            {'name': 'SOURCE_ID', 'optionFlags': '0'},
            {'name': 'SOURCE_DESCRIPTION', 'optionFlags': '0'},
            {'name': 'OPENED', 'optionFlags': '0'},
            {'name': 'EXPORT', 'optionFlags': '0'},
            {'name': 'ASSIGNED_BY_ID', 'optionFlags': '0'},
            {'name': 'COMMENTS', 'optionFlags': '0'},
            {'name': 'UTM', 'optionFlags': '0'},
        ]
    }
]

CRM_DEAL_DEFAULT_CARD = [
    {
        'name': 'main',
        'title': 'О сделке',
        'type': 'section',
        'elements': [
            {'name': 'TITLE', 'optionFlags': '0'},
            {'name': 'STAGE_ID', 'optionFlags': '0'},
            {'name': 'OPPORTUNITY_WITH_CURRENCY', 'optionFlags': '0'},
            {'name': 'CLOSEDATE', 'optionFlags': '0'},
            {'name': 'CLIENT', 'optionFlags': '1', 'options': {'defaultCountry': 'RU'}},
        ]
    }, {
        'name': 'additional',
        'title': 'Дополнительно',
        'type': 'section',
        'elements': [
            {'name': 'TYPE_ID', 'optionFlags': '0'},
            {'name': 'SOURCE_ID', 'optionFlags': '0'},
            {'name': 'SOURCE_DESCRIPTION', 'optionFlags': '0'},
            {'name': 'BEGINDATE', 'optionFlags': '0'},
            {'name': 'OPENED', 'optionFlags': '0'},
            {'name': 'ASSIGNED_BY_ID', 'optionFlags': '0'},
            {'name': 'OBSERVER', 'optionFlags': '0'},
            {'name': 'COMMENTS', 'optionFlags': '0'},
            {'name': 'UTM', 'optionFlags': '0'},
        ]
    }, {
        'name': 'products',
        'title': 'Товары',
        'type': 'section',
        'elements': [
            {'name': 'PRODUCT_ROW_SUMMARY', 'optionFlags': '0'},
        ]
    }, {
        'name': 'recurring',
        'title': 'Регулярная сделка',
        'type': 'section',
        'elements': [
            {'name': 'RECURRING', 'optionFlags': '0'},
        ]
    }
]

CRM_LEAD_DEFAULT_CARD = [
    {
        'name': 'main',
        'title': 'О лиде',
        'type': 'section',
        'elements': [
            {'name': 'TITLE', 'optionFlags': '0'},
            {'name': 'STATUS_ID', 'optionFlags': '0'},
            {'name': 'OPPORTUNITY_WITH_CURRENCY', 'optionFlags': '0'},
            {'name': 'CLIENT', 'optionFlags': '1', 'options': {'defaultCountry': 'RU'}},
            {'name': 'HONORIFIC', 'optionFlags': '0'},
            {'name': 'LAST_NAME', 'optionFlags': '0'},
            {'name': 'NAME', 'optionFlags': '0'},
            {'name': 'SECOND_NAME', 'optionFlags': '0'},
            {'name': 'BIRTHDATE', 'optionFlags': '0'},
            {'name': 'POST', 'optionFlags': '0'},
            {'name': 'COMPANY_TITLE', 'optionFlags': '0'},
            {'name': 'PHONE', 'optionFlags': '0', 'options': {'defaultCountry': 'RU'}},
            {'name': 'EMAIL', 'optionFlags': '0'},
            {'name': 'WEB', 'optionFlags': '0'},
            {'name': 'IM', 'optionFlags': '0'},
        ]
    }, {
        'name': 'additional',
        'title': 'Дополнительно',
        'type': 'section',
        'elements': [
            {'name': 'SOURCE_DESCRIPTION', 'optionFlags': '0'},
            {'name': 'OPENED', 'optionFlags': '0'},
            {'name': 'ASSIGNED_BY_ID', 'optionFlags': '0'},
            {'name': 'OBSERVER', 'optionFlags': '0'},
            {'name': 'COMMENTS', 'optionFlags': '0'},
            {'name': 'ADDRESS', 'optionFlags': '0'},
            {'name': 'UTM', 'optionFlags': '0'},
        ]
    }, {
        'name': 'products',
        'title': 'Товары',
        'type': 'section',
        'elements': [
            {'name': 'PRODUCT_ROW_SUMMARY', 'optionFlags': '0'}
        ]
    }
]

DEFAULT_CARD_CONFIGS = {
    'crm_company': CRM_COMPANY_DEFAULT_CARD,
    'crm_contact': CRM_CONTACT_DEFAULT_CARD,
    'crm_deal': CRM_DEAL_DEFAULT_CARD,
    'crm_lead': CRM_LEAD_DEFAULT_CARD,
}
